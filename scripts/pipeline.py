#!/usr/bin/env python3
"""Proteus 9.1 Circuit Library —— 全自动化链路统一入口。

把「体检配置 → 打开 Proteus 9.1 运行 → 实战改参数/按按键 → 原理图构建 → 实机仿真取证 → 打包发布 → 质量门禁」
串成一条可重复执行的流水线：

    doctor     环境体检（Proteus 路径/版本、ProPilot MCP 开关与端口、模板、引擎）；--fix 自动补齐
    play       打开 Proteus 9.1 运行指定电路（支持 ID / .pdsprj / 网站 ZIP）并留在桌面给你实操
    adjust     实战参数调整：基准 + 新值在实机各跑一遍，读出真实电压并输出对比截图与报告
    list       列出全部可重建规格（186 条）与每条电路的工件状态
    render     离线重建指定/全部原理图到临时目录，校验 0 斜线（不启动 Proteus，不改仓库文件）
    simulate   实机流水线：生成原理图 → 归一化 → 实机仿真 → 截图/LIVE 动画 → 日志/SDF/manifest
    evidence   不重建原理图，只对已有 .pdsprj 补录 simulation.log 与 .sdf 网表
    gate       离线质检（CI 同款门禁）：manifest / 工程容器 / 0 斜线 / 证据 / 截图 / 动画 / 隐私扫描 / 站点同步
    sanitize   隐私脱敏：把仿真日志里的本机用户目录替换为 %TEMP% / %USERPROFILE%（幂等）
    catalog    重建站点数据、预览资源与 ZIP 下载包（等价 build_catalog.py）
    all        gate → catalog → gate --with-site

新手推荐顺序（拉下仓库后）::

    pip install pillow numpy
    python scripts/pipeline.py doctor --fix
    python scripts/pipeline.py play pwr-08-7806-regulator
    python scripts/pipeline.py adjust pwr-08-7806-regulator --sweep BAT1=12V,8V,6V
    python scripts/pipeline.py simulate pwr-08-7806-regulator --out-dir out/try --force
    python scripts/pipeline.py gate

依赖：Windows 10/11、Python 3.10+、pillow、numpy、Proteus 9.1 SP2（PDS build 9.1.42460）。
`atelier-51` 引擎与空白母版会自动下载/随仓库附带，无需手动配置。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import platform
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover - exotic streams
        pass

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"
SITE_DIR = REPO_ROOT / "site"
OUT_DIR = REPO_ROOT / "out"
for _entry in (str(SCRIPTS_DIR),):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

import numpy as np
import catalog_contract
import privacy
import repo_env
from PIL import Image

#: 批量构建脚本（每个模块导出 ``SPECS``: id / filename / builder / sim_shots / anim? / manifest）。
BATCH_MODULES = (
    "build_exp_digital",
    "build_exp_analog",
    "build_exp_power",
    "build_exp_interface",
    "build_exp_mcu",
    "build_batch3_digital",
    "build_batch4_analog",
    "build_batch5_power_ifc",
    "build_batch6_mcu",
    "build_exam_batch2",
    "build_batch7_digital",
    "build_batch8_analog",
    "build_batch9_power",
    "build_batch10_interface",
    "build_batch11_mcu",
    "build_batch12_analog",
    "build_batch13_digital",
)

CATEGORY_IDS = {"mcu-8051", "digital-logic", "analog-555", "power-supply", "motor-interface"}
DIFFICULTIES = {"入门", "中级", "进阶", "综合"}
REQUIRED_META = (
    "id",
    "title",
    "subtitle",
    "category",
    "difficulty",
    "summary",
    "highlights",
    "components",
    "tags",
    "usageNote",
    "logicAnalysis",
    "formulas",
    "triggerFeedback",
    "images",
    "updated",
)

ANIM_SIZE = (960, 600)
MAX_ANIM_SAMPLES = 8
MIN_ANIM_MOTION_PX = 20
MIN_IMAGE_SIZE = (400, 120)
MIN_IMAGE_BYTES = 1500
MIN_IMAGE_STD = 3.0

_SHA_CACHE: dict[Path, str] = {}

#: 文本工件在比较前统一去掉全部 CR 字节：CRLF、LF、孤立的 CR，以及 Proteus 日志里的
#: "\r\r\n" 混写，在 Windows / Linux 检出后都能落到同一份 LF 形态再比对。
TEXT_MEMBER_SUFFIXES = {".sdf", ".log", ".a51", ".asm", ".hex", ".inc", ".txt"}


def canonical_member_bytes(name: str, data: bytes) -> bytes:
    if Path(name).suffix.lower() in TEXT_MEMBER_SUFFIXES:
        return data.replace(b"\r", b"")
    return data


def member_sha256(name: str, data: bytes) -> str:
    return hashlib.sha256(canonical_member_bytes(name, data)).hexdigest()


def _sha256(path: Path) -> str:
    cached = _SHA_CACHE.get(path)
    if cached is None:
        cached = hashlib.sha256(path.read_bytes()).hexdigest()
        _SHA_CACHE[path] = cached
    return cached


# ---------------------------------------------------------------------------
# 规格注册表
# ---------------------------------------------------------------------------


_REGISTRY: dict[str, dict] | None = None


def registry() -> dict[str, dict]:
    """Load every builder spec declared by the batch scripts, keyed by circuit id."""
    global _REGISTRY
    if _REGISTRY is None:
        repo_env.ensure_engine(fetch=True)
        reg: dict[str, dict] = {}
        for name in BATCH_MODULES:
            module = importlib.import_module(name)
            for raw in getattr(module, "SPECS", ()):
                spec = dict(raw)
                spec["_batch"] = name
                if spec["id"] in reg:
                    raise RuntimeError(f"duplicate builder spec id: {spec['id']}")
                reg[spec["id"]] = spec
        _REGISTRY = reg
    return _REGISTRY


def circuit_dirs() -> list[Path]:
    return sorted(p for p in CIRCUITS_DIR.iterdir() if p.is_dir() and (p / "circuit.json").is_file())


def _select_specs(targets: list[str], use_all: bool) -> list[dict]:
    reg = registry()
    if use_all or not targets:
        return list(reg.values())
    missing = [t for t in targets if t not in reg]
    if missing:
        raise SystemExit(
            "unknown circuit id(s) without builder spec: " + ", ".join(missing)
        )
    return [reg[t] for t in targets]


def _select_folders(targets: list[str], use_all: bool) -> list[Path]:
    folders = {p.name: p for p in circuit_dirs()}
    if use_all or not targets:
        return list(folders.values())
    missing = [t for t in targets if t not in folders]
    if missing:
        raise SystemExit("unknown circuit id(s): " + ", ".join(missing))
    return [folders[t] for t in targets]


# ---------------------------------------------------------------------------
# 离线质检门禁
# ---------------------------------------------------------------------------


class Gate:
    def __init__(self, *, with_site: bool = False, require_engine: bool = True):
        self.with_site = with_site
        self.require_engine = require_engine
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.stats: dict[str, int] = {
            "circuits": 0,
            "components": 0,
            "wires": 0,
            "images": 0,
            "animated": 0,
            "static": 0,
            "sdf_nets": 0,
        }

    # -- reporting ---------------------------------------------------------
    def error(self, cid: str, check: str, message: str) -> None:
        self.errors.append(f"{cid}: [{check}] {message}")

    def warn(self, cid: str, check: str, message: str) -> None:
        self.warnings.append(f"{cid}: [{check}] {message}")

    # -- engine ------------------------------------------------------------
    def load_engine(self):
        try:
            root = repo_env.ensure_engine(fetch=False)
            sys.path.insert(0, str(root))
            from pds9_automatic_api.project import ProjectContainer, Schematic

            return ProjectContainer, Schematic
        except Exception as exc:  # pragma: no cover - depends on host
            message = f"cannot import pds9_automatic_api: {exc}"
            if self.require_engine:
                self.error("(engine)", "engine", message + " (set ATELIER51_ROOT or pass --no-engine)")
            else:
                self.warn("(engine)", "engine", "DSN checks skipped: " + message)
            return None, None

    # -- per-circuit checks ------------------------------------------------
    def check_circuit(self, folder: Path, ProjectContainer, Schematic) -> dict | None:
        cid = folder.name
        self.stats["circuits"] += 1
        meta = self.check_manifest(folder, cid)
        self.check_project(folder, cid, ProjectContainer, Schematic)
        self.check_evidence(folder, cid)
        self.check_consistency(folder, cid, meta)
        self.check_images(folder, cid, meta)
        self.check_animation(folder, cid)
        self.check_privacy(folder, cid)
        return meta

    def check_consistency(self, folder: Path, cid: str, meta: dict | None) -> None:
        """器件清单一致性：circuit.json 里列出的芯片型号必须出现在 SDF 网表里。"""
        if not meta:
            return
        sdfs = sorted(folder.glob("*.sdf"))
        if len(sdfs) != 1:
            return
        text = sdfs[0].read_text(encoding="utf-8", errors="replace")
        mismatches = catalog_contract.component_mismatches(meta, text)
        for comp, token in mismatches[:4]:
            self.error(
                cid,
                "consistency",
                f"components 里的 {comp!r}（型号 {token}）未出现在 {sdfs[0].name} 的 *PARTLIST",
            )
        if len(mismatches) > 4:
            self.error(cid, "consistency", f"and {len(mismatches) - 4} more component mismatches")

    def check_privacy(self, folder: Path, cid: str) -> None:
        """隐私门禁：电路文本工件里不得出现本机用户名路径、个人邮箱或令牌。"""
        for path in privacy.iter_text_files(folder):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for kind, snippet in privacy.find_issues(text):
                self.error(
                    cid,
                    "privacy",
                    f"{path.relative_to(folder).as_posix()}: {kind} ({snippet}) — 运行 python scripts/pipeline.py sanitize",
                )

    def check_manifest(self, folder: Path, cid: str) -> dict | None:
        path = folder / "circuit.json"
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            self.error(cid, "manifest", f"circuit.json unreadable: {exc}")
            return None
        if not isinstance(meta, dict):
            self.error(cid, "manifest", "circuit.json is not a JSON object")
            return None
        for key in REQUIRED_META:
            if key not in meta or meta[key] in ("", None, [], {}):
                self.error(cid, "manifest", f"missing or empty field: {key}")
        if meta.get("id") != cid:
            self.error(cid, "manifest", f"id {meta.get('id')!r} does not match folder name")
        if meta.get("category") not in CATEGORY_IDS:
            self.error(cid, "manifest", f"unknown category {meta.get('category')!r}")
        if meta.get("difficulty") not in DIFFICULTIES:
            self.error(cid, "manifest", f"unknown difficulty {meta.get('difficulty')!r}")
        updated = str(meta.get("updated", ""))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", updated):
            self.error(cid, "manifest", f"updated is not YYYY-MM-DD: {updated!r}")
        for key in ("highlights", "components", "tags"):
            value = meta.get(key)
            if not isinstance(value, list) or not value or not all(
                isinstance(x, str) and x.strip() for x in value
            ):
                self.error(cid, "manifest", f"{key} must be a non-empty list of strings")
        if not isinstance(meta.get("logicAnalysis"), str) or not meta.get("logicAnalysis", "").strip():
            self.error(cid, "manifest", "logicAnalysis must be a non-empty string")
        formulas = meta.get("formulas")
        if not isinstance(formulas, list) or not formulas or not all(
            isinstance(x, dict)
            and isinstance(x.get("name"), str) and x.get("name", "").strip()
            and isinstance(x.get("expression"), str) and x.get("expression", "").strip()
            and isinstance(x.get("note", ""), str)
            for x in formulas
        ):
            self.error(cid, "manifest", "formulas must be a non-empty list of {name, expression, note}")
        triggers = meta.get("triggerFeedback")
        if not isinstance(triggers, list) or not triggers or not all(
            isinstance(x, dict)
            and isinstance(x.get("trigger"), str) and x.get("trigger", "").strip()
            and isinstance(x.get("feedback"), str) and x.get("feedback", "").strip()
            for x in triggers
        ):
            self.error(cid, "manifest", "triggerFeedback must be a non-empty list of {trigger, feedback}")
        images = meta.get("images")
        if not isinstance(images, list) or not images:
            self.error(cid, "manifest", "images must be a non-empty list")
        else:
            for idx, item in enumerate(images):
                if not isinstance(item, dict) or not item.get("file") or not item.get("label"):
                    self.error(cid, "manifest", f"images[{idx}] needs non-empty file and label")
        return meta

    def check_project(self, folder: Path, cid: str, ProjectContainer, Schematic) -> None:
        pdsprj_files = sorted(folder.glob("*.pdsprj"))
        if len(pdsprj_files) != 1:
            self.error(cid, "project", f"expected exactly 1 .pdsprj, found {len(pdsprj_files)}")
            return
        pdsprj = pdsprj_files[0]
        size = pdsprj.stat().st_size
        if size < 5000:
            self.error(cid, "project", f"{pdsprj.name} suspiciously small ({size} bytes)")
        if ProjectContainer is None:
            return
        try:
            members = ProjectContainer(pdsprj).members
        except Exception as exc:
            self.error(cid, "project", f"cannot open container {pdsprj.name}: {exc}")
            return
        for member in ("ROOT.DSN", "ROOT.CDB"):
            if member not in members:
                self.error(cid, "project", f"container {pdsprj.name} missing {member}")
        if "ROOT.DSN" not in members:
            return
        try:
            schematic = Schematic(members["ROOT.DSN"])
            wires = schematic.wires()
            records = schematic.records()
        except Exception as exc:
            self.error(cid, "dsn", f"cannot parse ROOT.DSN: {exc}")
            return
        if not records:
            self.error(cid, "dsn", "ROOT.DSN has no component records")
        if not wires:
            self.error(cid, "dsn", "ROOT.DSN has no wires")
        diagonals = 0
        for wire in wires:
            for (x1, y1), (x2, y2) in zip(wire.points, wire.points[1:]):
                if abs(x2 - x1) > 1.0 and abs(y2 - y1) > 1.0:
                    diagonals += 1
        if diagonals:
            self.error(cid, "dsn", f"{diagonals} diagonal wire segment(s) found")
        self.stats["components"] += len(records)
        self.stats["wires"] += len(wires)

    def check_evidence(self, folder: Path, cid: str) -> None:
        log_path = folder / "simulation.log"
        if not log_path.is_file():
            self.error(cid, "evidence", "missing simulation.log")
        else:
            text = log_path.read_text(encoding="utf-8", errors="replace")
            if not text.strip():
                self.error(cid, "evidence", "simulation.log is empty")
            elif "Error " in text or "Error:" in text or "FATAL" in text:
                self.error(cid, "evidence", "simulation.log contains a PROSPICE error")
            if text.strip() and "PROSPICE" not in text:
                self.warn(cid, "evidence", "simulation.log has no PROSPICE banner")
        sdfs = sorted(folder.glob("*.sdf"))
        if len(sdfs) != 1:
            self.error(cid, "evidence", f"expected exactly 1 .sdf, found {len(sdfs)}")
            return
        sdf = sdfs[0]
        text = sdf.read_text(encoding="utf-8", errors="replace")
        if "ISIS SCHEMATIC DESCRIPTION FORMAT" not in text:
            self.error(cid, "evidence", f"{sdf.name}: not an ISIS SDF netlist")
        counts = {k: int(v) for k, v in re.findall(r"^\*(PARTLIST|NETLIST),(\d+)", text, re.M)}
        if counts.get("PARTLIST", 0) < 1:
            self.error(cid, "evidence", f"{sdf.name}: PARTLIST section is empty")
        if counts.get("NETLIST", 0) < 1:
            self.error(cid, "evidence", f"{sdf.name}: NETLIST section is empty")
        self.stats["sdf_nets"] += counts.get("NETLIST", 0)

    def check_images(self, folder: Path, cid: str, meta: dict | None) -> None:
        img_dir = folder / "images"
        if not img_dir.is_dir():
            self.error(cid, "images", "missing images/ directory")
            return
        if not meta or not isinstance(meta.get("images"), list):
            return
        for item in meta["images"]:
            fname = item.get("file") if isinstance(item, dict) else None
            if not fname:
                continue
            path = img_dir / fname
            if not path.is_file():
                self.error(cid, "images", f"missing image file images/{fname}")
                continue
            size = path.stat().st_size
            if size < MIN_IMAGE_BYTES:
                self.error(cid, "images", f"images/{fname} too small ({size} bytes)")
                continue
            try:
                with Image.open(path) as im:
                    im.load()
                    fmt, dims = im.format, im.size
                    arr = np.asarray(im.convert("L"), dtype=np.int16)
            except Exception as exc:
                self.error(cid, "images", f"images/{fname} unreadable: {exc}")
                continue
            if fmt != "PNG":
                self.error(cid, "images", f"images/{fname} is {fmt}, expected PNG")
            if dims[0] < MIN_IMAGE_SIZE[0] or dims[1] < MIN_IMAGE_SIZE[1]:
                self.error(cid, "images", f"images/{fname} is {dims[0]}x{dims[1]}, too small to read")
            spread = float(arr.std())
            if spread < MIN_IMAGE_STD:
                self.error(cid, "images", f"images/{fname} looks blank (std={spread:.2f})")
            self.stats["images"] += 1

    def check_animation(self, folder: Path, cid: str) -> None:
        demo = folder / "images" / "demo.webp"
        if not demo.is_file():
            self.stats["static"] += 1
            return
        size = demo.stat().st_size
        if size < 4000:
            self.error(cid, "animation", f"demo.webp too small ({size} bytes)")
        try:
            with Image.open(demo) as im:
                fmt, dims = im.format, im.size
                frames = int(getattr(im, "n_frames", 1))
                loop = im.info.get("loop")
                if fmt != "WEBP":
                    self.error(cid, "animation", f"demo.webp format is {fmt}, expected WEBP")
                if dims != ANIM_SIZE:
                    self.error(
                        cid,
                        "animation",
                        f"demo.webp is {dims[0]}x{dims[1]}, expected {ANIM_SIZE[0]}x{ANIM_SIZE[1]}",
                    )
                if frames < 2:
                    self.error(cid, "animation", "demo.webp has a single frame (not animated)")
                if loop != 0:
                    self.error(cid, "animation", f"demo.webp loop={loop!r}, expected 0 (infinite)")
                if frames >= 2 and dims == ANIM_SIZE:
                    if frames <= MAX_ANIM_SAMPLES:
                        indexes = list(range(frames))
                    else:
                        indexes = sorted(
                            {
                                int(round(i * (frames - 1) / (MAX_ANIM_SAMPLES - 1)))
                                for i in range(MAX_ANIM_SAMPLES)
                            }
                        )
                    im.seek(0)
                    base = np.asarray(im.convert("RGB"), dtype=np.int16)
                    max_changed = 0
                    for idx in indexes[1:]:
                        im.seek(idx)
                        cur = np.asarray(im.convert("RGB"), dtype=np.int16)
                        changed = int((np.abs(cur - base).max(axis=2) > 24).sum())
                        if changed > max_changed:
                            max_changed = changed
                    if max_changed < MIN_ANIM_MOTION_PX:
                        self.error(
                            cid,
                            "animation",
                            f"demo.webp appears static (max changed pixels = {max_changed})",
                        )
        except Exception as exc:
            self.error(cid, "animation", f"demo.webp unreadable: {exc}")
            return
        self.stats["animated"] += 1

    # -- site sync ---------------------------------------------------------
    def check_site(self, metas: dict[str, dict | None]) -> None:
        data_path = SITE_DIR / "data" / "circuits.json"
        if not data_path.is_file():
            self.error("(site)", "site", "missing site/data/circuits.json — run pipeline.py catalog")
            return
        try:
            catalog = json.loads(data_path.read_text(encoding="utf-8"))
        except Exception as exc:
            self.error("(site)", "site", f"site/data/circuits.json unreadable: {exc}")
            return
        entries = catalog.get("circuits", [])
        if catalog.get("totalCircuits") != len(entries):
            self.error(
                "(site)",
                "site",
                f"totalCircuits={catalog.get('totalCircuits')} but {len(entries)} entries present",
            )
        by_id = {e.get("id"): e for e in entries if isinstance(e, dict)}
        for rel in ("site/data/circuits.json", "site/index.html", "site/app.js", "site/styles.css"):
            asset = REPO_ROOT / rel
            if not asset.is_file():
                continue
            text = asset.read_text(encoding="utf-8", errors="replace")
            for kind, snippet in privacy.find_issues(text)[:3]:
                self.error("(site)", "privacy", f"{rel}: {kind} ({snippet})")
        self._check_site_versions()
        for cid in sorted(set(metas) - set(by_id)):
            self.error(cid, "site", "missing from site/data/circuits.json — run pipeline.py catalog")
        for cid in sorted(set(by_id) - set(metas)):
            self.error(cid, "site", "listed on the site but no longer in circuits/ — run pipeline.py catalog")
        for cid in sorted(set(metas) & set(by_id)):
            self._check_site_entry(cid, by_id[cid], metas[cid])

    def _check_site_versions(self) -> None:
        """站点完整性问题：assets 的 ?v= 哈希必须与磁盘文件内容一致。"""
        index_path = SITE_DIR / "index.html"
        app_path = SITE_DIR / "app.js"
        css_path = SITE_DIR / "styles.css"
        data_path = SITE_DIR / "data" / "circuits.json"
        if index_path.is_file() and css_path.is_file():
            css_hash = _sha256(css_path)[:8]
            index_text = index_path.read_text(encoding="utf-8", errors="replace")
            m = re.search(r'href="styles\.css\?v=([0-9a-f]+)"', index_text)
            if not m or m.group(1) != css_hash:
                self.error("(site)", "site", "index.html styles.css?v= hash is stale — run pipeline.py catalog")
        if index_path.is_file() and app_path.is_file():
            app_hash = _sha256(app_path)[:8]
            index_text = index_path.read_text(encoding="utf-8", errors="replace")
            m = re.search(r'src="app\.js\?v=([0-9a-f]+)"', index_text)
            if not m or m.group(1) != app_hash:
                self.error("(site)", "site", "index.html app.js?v= hash is stale — run pipeline.py catalog")
        if app_path.is_file() and data_path.is_file():
            data_hash = _sha256(data_path)[:8]
            app_text = app_path.read_text(encoding="utf-8", errors="replace")
            m = re.search(r'fetch\("data/circuits\.json\?v=([0-9a-f]+)"\)', app_text)
            if not m or m.group(1) != data_hash:
                self.error("(site)", "site", "app.js circuits.json?v= hash is stale — run pipeline.py catalog")

    @staticmethod
    def _site_asset(rel: str) -> Path:
        return SITE_DIR / str(rel).split("?", 1)[0]

    def _check_site_entry(self, cid: str, entry: dict, meta: dict | None) -> None:
        folder = CIRCUITS_DIR / cid
        if meta is not None:
            if entry.get("manifestFingerprint") != catalog_contract.manifest_fingerprint(meta):
                self.error(cid, "site", "manifestFingerprint is stale — run pipeline.py catalog")
            for field in (
                "title", "category", "difficulty", "components", "tags", "summary", "highlights",
                "logicAnalysis", "formulas", "triggerFeedback",
            ):
                if entry.get(field) != meta.get(field):
                    self.error(cid, "site", f"site entry field {field!r} differs from circuit.json — run catalog")
            has_fw_files = bool(
                list(folder.glob("*.hex"))
                or [p for p in folder.iterdir() if p.suffix.lower() in {".a51", ".asm", ".c", ".h"}]
            )
            if bool(entry.get("hasFirmware")) != has_fw_files:
                self.error(cid, "site", "site entry hasFirmware flag disagrees with firmware files — run catalog")
        images = entry.get("images") or []
        if not images:
            self.error(cid, "site", "catalog entry has no images — run pipeline.py catalog")
        for item in images:
            src = item.get("src") if isinstance(item, dict) else None
            if not src or not self._site_asset(src).is_file():
                self.error(cid, "site", f"missing site image asset: {src!r}")
        cover = entry.get("cover")
        if not cover or not self._site_asset(cover).is_file():
            self.error(cid, "site", f"missing site cover asset: {cover!r}")

        demo = folder / "images" / "demo.webp"
        if demo.is_file():
            if not entry.get("hasAnimation") or not entry.get("animation"):
                self.error(cid, "site", "circuit has demo.webp but site entry is not animated — run catalog")
            else:
                site_demo = self._site_asset(entry["animation"])
                if not site_demo.is_file() or _sha256(site_demo) != _sha256(demo):
                    self.error(cid, "site", "site demo.webp copy is stale — run catalog")
        elif entry.get("hasAnimation"):
            self.error(cid, "site", "site entry claims an animation but images/demo.webp is missing")

        pdsprjs = sorted(folder.glob("*.pdsprj"))
        pdsprj = pdsprjs[0] if len(pdsprjs) == 1 else None
        site_pdsprj = self._site_asset(entry.get("pdsprjUrl", ""))
        if pdsprj is not None and (
            not site_pdsprj.is_file() or _sha256(site_pdsprj) != _sha256(pdsprj)
        ):
            self.error(cid, "site", "site .pdsprj copy is stale — run catalog")

        zip_path = self._site_asset(entry.get("zipUrl", ""))
        if not zip_path.is_file():
            self.error(cid, "site", "missing site download zip — run catalog")
            return
        if pdsprj is None:
            return
        # The bundle must mirror the circuit folder exactly (same member set, same bytes).
        expected: dict[str, Path] = {}
        for item in sorted(folder.rglob("*")):
            if not item.is_file():
                continue
            if item.name == "circuit.json" or item.suffix.lower() == ".workspace":
                continue
            if "Project Backups" in item.parts:
                continue
            expected[f"{cid}/{item.relative_to(folder).as_posix()}"] = item
        try:
            with zipfile.ZipFile(zip_path) as zf:
                names = set(zf.namelist())
                allowed = set(expected) | {f"{cid}/README.txt"}
                for member in sorted(set(expected) - names):
                    self.error(cid, "site", f"site zip is missing {member} — run catalog")
                for member in sorted(names - allowed):
                    self.error(cid, "site", f"site zip has unexpected entry {member} — run catalog")
                stale: list[str] = []
                for member, path in expected.items():
                    if member not in names:
                        continue
                    if member_sha256(member, zf.read(member)) != member_sha256(member, path.read_bytes()):
                        stale.append(member)
                for member in stale[:3]:
                    self.error(cid, "site", f"site zip entry is stale: {member} — run catalog")
                if len(stale) > 3:
                    self.error(cid, "site", f"and {len(stale) - 3} more stale zip entries — run catalog")
        except zipfile.BadZipFile:
            self.error(cid, "site", f"site zip is corrupt: {zip_path.name}")


def run_gate(*, with_site: bool, require_engine: bool, as_json: bool = False) -> int:
    gate = Gate(with_site=with_site, require_engine=require_engine)
    ProjectContainer, Schematic = gate.load_engine()
    metas: dict[str, dict | None] = {}
    for folder in circuit_dirs():
        metas[folder.name] = gate.check_circuit(folder, ProjectContainer, Schematic)
    if with_site:
        gate.check_site(metas)

    if as_json:
        print(
            json.dumps(
                {
                    "stats": gate.stats,
                    "errors": gate.errors,
                    "warnings": gate.warnings,
                    "siteChecked": with_site,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        s = gate.stats
        print(
            "[gate] circuits={circuits} components={components} wires={wires} "
            "images={images} animated={animated} static={static} sdf_nets={sdf_nets}".format(**s)
        )
        for line in gate.errors:
            print("  ERROR " + line)
        for line in gate.warnings:
            print("  WARN  " + line)
        status = "PASS" if not gate.errors else "FAIL"
        print(
            f"[gate] {status}: {len(gate.errors)} error(s), {len(gate.warnings)} warning(s)"
            + (" (with site sync)" if with_site else "")
        )
    return 1 if gate.errors else 0


# ---------------------------------------------------------------------------
# 工件状态
# ---------------------------------------------------------------------------


def artifact_status(cid: str, spec: dict | None) -> dict:
    folder = CIRCUITS_DIR / cid
    pdsprjs = sorted(folder.glob("*.pdsprj"))
    try:
        meta = json.loads((folder / "circuit.json").read_text(encoding="utf-8"))
    except Exception:
        meta = {}
    shots = [img.get("file") for img in meta.get("images", []) if isinstance(img, dict) and img.get("file")]
    return {
        "id": cid,
        "builder": spec is not None,
        "batch": spec.get("_batch") if spec else None,
        "pdsprj": pdsprjs[0].name if len(pdsprjs) == 1 else None,
        "shots": len(shots),
        "shotsOk": bool(shots) and all((folder / "images" / f).is_file() for f in shots),
        "specAnim": bool(spec and spec.get("anim")),
        "demo": (folder / "images" / "demo.webp").is_file(),
        "log": (folder / "simulation.log").is_file(),
        "sdf": len(list(folder.glob("*.sdf"))) == 1,
    }


# ---------------------------------------------------------------------------
# 实机步骤
# ---------------------------------------------------------------------------


def _kill_proteus() -> None:
    for image in ("PDS.EXE", "PROSPICE.exe"):
        subprocess.run(
            ["taskkill", "/F", "/IM", image],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    time.sleep(2.5)


def _capture_evidence(folder: Path, *, sim_seconds: float = 1.0) -> None:
    """Open an existing .pdsprj in Proteus 9.1, run it briefly, archive log + SDF.

    The schematic is never rewritten (the session closes without saving).
    """
    repo_env.ensure_engine(fetch=False)
    import mc51_run
    from pds9_automatic_api import win32

    cid = folder.name
    pdsprj_files = sorted(folder.glob("*.pdsprj"))
    if len(pdsprj_files) != 1:
        raise RuntimeError(f"expected exactly 1 .pdsprj, found {len(pdsprj_files)}")
    pdsprj = pdsprj_files[0]

    for attempt in (1, 2):
        session = None
        try:
            print(f"[evidence] {cid}: opening {pdsprj.name} in Proteus 9.1 ...", flush=True)
            session = repo_env.open_session(pdsprj)
            time.sleep(0.9)
            session.start()
            time.sleep(0.4)
            now = mc51_run.sim_now(session)
            mc51_run.wait_sim(session, now + sim_seconds, timeout=30.0)
            log_text = privacy.redact_text(session.log())
            if log_text:
                (folder / "simulation.log").write_text(log_text, encoding="utf-8")
                if "Error " in log_text or "FATAL" in log_text:
                    raise RuntimeError(f"PROSPICE reported an error:\n{log_text}")
            destination = session.export_netlist(folder / f"{pdsprj.stem}.sdf")
            print(
                f"[evidence] {cid}: wrote simulation.log ({len(log_text or '')} chars) + {Path(destination).name}",
                flush=True,
            )
            return
        except win32.UiBlocked as exc:
            if session is not None:
                try:
                    session.close()
                except Exception:
                    pass
                session = None
            _kill_proteus()
            if attempt == 2:
                raise
            print(f"  transient UiBlocked ({exc}); retrying {cid} (attempt 2/2)...", flush=True)
        finally:
            if session is not None:
                session.close()


# ---------------------------------------------------------------------------
# 子命令
# ---------------------------------------------------------------------------


def cmd_list(args: argparse.Namespace) -> int:
    reg = registry()
    rows = []
    for folder in circuit_dirs():
        cid = folder.name
        rows.append(artifact_status(cid, reg.get(cid)))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    print(f"{'ID':38} {'BLD':3} {'SHOT':5} {'ANIM':4} {'DEMO':4} {'LOG':3} {'SDF':3}  BATCH")
    for r in rows:
        print(
            f"{r['id']:38} {'yes' if r['builder'] else '-':3} "
            f"{('ok' if r['shotsOk'] else 'MISSING') if r['shots'] else '-':5} "
            f"{'spec' if r['specAnim'] else '-':4} "
            f"{'ok' if r['demo'] else '-':4} "
            f"{'ok' if r['log'] else '-':3} "
            f"{'ok' if r['sdf'] else '-':3}  {r['batch'] or '(curated)'}"
        )
    builders = sum(1 for r in rows if r["builder"])
    print(
        f"[list] {len(rows)} circuit(s): {builders} with builder spec, "
        f"{len(reg)} registered spec(s), {sum(1 for r in rows if r['demo'])} animated"
    )
    return 0


def cmd_gate(args: argparse.Namespace) -> int:
    return run_gate(
        with_site=bool(args.with_site),
        require_engine=not args.no_engine,
        as_json=bool(args.json),
    )


def cmd_render(args: argparse.Namespace) -> int:
    import tempfile

    repo_env.ensure_engine(fetch=True)
    import circuit_runner as cr

    master = cr.ensure_master()
    specs = _select_specs(args.ids, args.all)
    failed: list[str] = []
    with tempfile.TemporaryDirectory(prefix="p9render_") as tmp:
        for spec in specs:
            out = Path(tmp) / spec["filename"]
            try:
                spec["builder"](out, blank=cr.BLANK, master=master)
                cr.assert_zero_diagonals(out)
                print(f"[render] OK   {spec['id']}")
            except Exception as exc:
                print(f"[render] FAIL {spec['id']}: {exc}")
                failed.append(spec["id"])
    print(f"[render] {len(specs) - len(failed)}/{len(specs)} schematic(s) rebuilt offline with 0 diagonal wires")
    return 1 if failed else 0


def cmd_simulate(args: argparse.Namespace) -> int:
    repo_env.ensure_engine(fetch=True)
    import circuit_runner as cr

    master = cr.ensure_master()
    specs = _select_specs(args.ids, args.all)
    skip_existing = not args.force
    out_dir = Path(args.out_dir).resolve() if args.out_dir else None
    if out_dir is not None:
        print(f"[simulate] isolated output directory: {out_dir} (repository circuits/ untouched)", flush=True)
    failed: list[str] = []
    for spec in specs:
        try:
            cr.run_spec(
                spec,
                master=master,
                dry_run=False,
                skip_existing=skip_existing,
                out_dir=out_dir,
                keep_open=bool(args.keep_open),
            )
        except Exception as exc:
            print(f"[simulate] FAILED {spec['id']}: {exc}", flush=True)
            failed.append(spec["id"])
    if failed:
        print(f"[simulate] {len(failed)} failed: {', '.join(failed)}")
        return 1
    print(f"[simulate] {len(specs)} circuit(s) processed")
    return 0


def cmd_evidence(args: argparse.Namespace) -> int:
    folders = _select_folders(args.ids, args.all)
    rc = 0
    for folder in folders:
        try:
            _capture_evidence(folder)
        except Exception as exc:
            print(f"[evidence] FAILED {folder.name}: {exc}", flush=True)
            rc = 1
    return rc


def cmd_sanitize(args: argparse.Namespace) -> int:
    """隐私脱敏：把 circuits/ 文本工件里的本机用户目录替换为 %TEMP% / %USERPROFILE%。"""
    changed = privacy.fix_paths([CIRCUITS_DIR])
    print(f"[sanitize] 已脱敏 {changed} 个文件")
    findings = privacy.scan_paths(privacy.default_scan_roots(REPO_ROOT))
    for path, kind, snippet in findings[:20]:
        print(f"  REMAINING {path.relative_to(REPO_ROOT).as_posix()}: [{kind}] {snippet}")
    print(f"[sanitize] 剩余敏感项: {len(findings)}")
    if changed:
        print("[sanitize] 提示：请运行 python scripts/pipeline.py catalog 重建站点 ZIP 与数据，再跑 gate --with-site")
    return 1 if findings else 0


def cmd_catalog(args: argparse.Namespace) -> int:
    import build_catalog

    build_catalog.build_catalog()
    return 0


def cmd_all(args: argparse.Namespace) -> int:
    rc = run_gate(with_site=False, require_engine=not args.no_engine)
    if rc:
        return rc
    import build_catalog

    build_catalog.build_catalog()
    return run_gate(with_site=True, require_engine=not args.no_engine)


# ---------------------------------------------------------------------------
# 新手体验：doctor / play / adjust
# ---------------------------------------------------------------------------


def cmd_doctor(args: argparse.Namespace) -> int:
    """Check (and optionally fix) every local prerequisite for Proteus 9.1 automation."""
    checks: list[tuple[str, str, str]] = []  # (status, label, detail)

    def ok(label: str, detail: str = "") -> None:
        checks.append(("OK", label, detail))

    def fixed(label: str, detail: str = "") -> None:
        checks.append(("FIXED", label, detail))

    def warn(label: str, detail: str) -> None:
        checks.append(("WARN", label, detail))

    def fail(label: str, detail: str) -> None:
        checks.append(("FAIL", label, detail))

    if sys.platform == "win32":
        ok("Windows 平台", platform.platform())
    else:
        fail("Windows 平台", f"Proteus 9.1 桌面自动化仅支持 Windows，当前为 {sys.platform}")

    if sys.version_info >= (3, 10):
        ok("Python 版本", f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    else:
        fail("Python 版本", "需要 Python 3.10+")

    missing_pkgs = []
    for pkg in ("PIL", "numpy"):
        try:
            __import__(pkg)
        except ImportError:
            missing_pkgs.append("pillow" if pkg == "PIL" else "numpy")
    if not missing_pkgs:
        ok("Python 依赖", "pillow、numpy 已就绪")
    else:
        fail("Python 依赖", f"缺少 {missing_pkgs} → 执行: pip install pillow numpy")

    blank, master = repo_env.templates()
    if blank.is_file() and master.is_file():
        ok("工程模板", f"随仓库附带：{blank.relative_to(REPO_ROOT)} / {master.name}")
    else:
        fail("工程模板", f"缺失 {blank} 或 {master}")

    pds = repo_env.find_proteus_pds()
    if pds is None:
        fail("Proteus 9.1 主程序", "未找到 PDS.exe；若装在其他目录请设置 PROTEUS_PDS=<PDS.exe 路径>")
    else:
        try:
            root = repo_env.ensure_engine(fetch=bool(args.fix))
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
            from pds9_automatic_api.version import product_version

            ver = product_version(pds)
            if tuple(ver[:3]) == (9, 1, 42460):
                ok("Proteus 版本", f"{pds} (build {ver[0]}.{ver[1]}.{ver[2]})")
            else:
                fail(
                    "Proteus 版本",
                    f"{pds} 为 {'.'.join(map(str, ver))}；引擎已验证版本为 9.1.42460（其他小版本可能被引擎拒绝）",
                )
        except Exception as exc:
            warn("Proteus 版本读取", f"{pds}（版本检测跳过: {exc}）")

    # Engine (pds9_automatic_api + mc51_run / mc51_board)
    try:
        root = repo_env.ensure_engine(fetch=bool(args.fix))
        import mc51_board  # noqa: F401
        import mc51_run  # noqa: F401
        ok("自动化引擎 atelier-51", str(root))
    except Exception as exc:
        hint = " → 重新执行: python scripts/pipeline.py doctor --fix"
        if not args.fix:
            hint = " → 执行: python scripts/pipeline.py doctor --fix 自动下载公开引擎"
        fail("自动化引擎 atelier-51", f"{exc}{hint}")

    # ProPilot MCP registry setting + port
    enabled, port = repo_env.mcp_settings()
    if not enabled and args.fix:
        try:
            repo_env.enable_mcp(port)
            enabled, port = repo_env.mcp_settings()
            if enabled:
                fixed("ProPilot MCP 开关", f"已在 HKCU 注册表启用（端口 {port}），下次启动 Proteus 生效")
            else:
                fail("ProPilot MCP 开关", "写入注册表后仍未生效")
        except Exception as exc:
            fail("ProPilot MCP 开关", f"开启失败: {exc}")
    elif enabled:
        ok("ProPilot MCP 开关", f"enabled=true，port={port}")
    else:
        warn(
            "ProPilot MCP 开关",
            "当前未开启 MCP（脚本与 Proteus 通信依赖它）→ 执行: python scripts/pipeline.py doctor --fix 一键开启",
        )

    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            warn(
                f"ProPilot MCP 端口 {port}",
                "已有进程占用该端口（通常是已经打开的 Proteus）→ 跑实机脚本前请先关闭多余的 Proteus 窗口",
            )
        else:
            ok(f"ProPilot MCP 端口 {port}", "空闲可用（脚本启动 Proteus 时会自动接管）")

    counts = {"OK": 0, "FIXED": 0, "WARN": 0, "FAIL": 0}
    for status, _label, _detail in checks:
        counts[status] += 1
    if getattr(args, "json", False):
        print(
            json.dumps(
                {
                    "ok": counts["FAIL"] == 0,
                    "counts": counts,
                    "checks": [
                        {"status": status, "label": label, "detail": detail}
                        for status, label, detail in checks
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1 if counts["FAIL"] else 0

    for status, label, detail in checks:
        suffix = f"  —  {detail}" if detail else ""
        print(f"  [{status:5}] {label}{suffix}")
    print(
        f"[doctor] {counts['OK']} ok, {counts['FIXED']} fixed, "
        f"{counts['WARN']} warning(s), {counts['FAIL']} error(s)"
    )
    if not enabled and not args.fix and counts["FAIL"] == 0:
        print("[doctor] 提示：加 --fix 可自动开启 ProPilot MCP 并拉取缺失的自动化引擎。")
    return 1 if counts["FAIL"] else 0


def _port_in_use(port: int) -> bool:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _resolve_pdsprj_target(target: str) -> tuple[Path, str, Path]:
    """Resolve a circuit id / .pdsprj path / downloaded site .zip into a project path.

    Returns ``(pdsprj_path, slug, companion_dir)``. ZIP files are extracted into
    ``out/play/`` so Proteus can access companion ``.hex`` files cleanly.
    """
    import difflib
    import shutil

    p = Path(target)
    if p.is_file() and p.suffix.lower() == ".pdsprj":
        rp = p.resolve()
        return rp, rp.stem, rp.parent
    if p.is_file() and p.suffix.lower() == ".zip":
        dest = OUT_DIR / "play" / f"zip_{p.stem}"
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(p.resolve()) as zf:
            zf.extractall(dest)
        matches = [q for q in dest.rglob("*.pdsprj") if "Project Backups" not in q.parts]
        if len(matches) != 1:
            raise SystemExit(f"ZIP {p} 中应有 1 个 .pdsprj，实际找到 {len(matches)} 个")
        return matches[0], p.stem, matches[0].parent
    folder = CIRCUITS_DIR / target
    if folder.is_dir():
        pds = [q for q in folder.glob("*.pdsprj") if "Project Backups" not in q.parts]
        if len(pds) == 1:
            return pds[0], target, folder
    all_ids = [q.name for q in circuit_dirs()]
    suggestions = difflib.get_close_matches(target, all_ids, n=3, cutoff=0.4)
    extra = f"；你是不是想找: {', '.join(suggestions)}" if suggestions else ""
    raise SystemExit(
        f"找不到电路目标: {target}（请传 circuit id，如 pwr-08-7806-regulator，或 .pdsprj / .zip 路径）{extra}"
    )


def _parse_assign(text: str) -> tuple[str, str]:
    if "=" not in text:
        raise argparse.ArgumentTypeError(f"参数格式应为 REF=VALUE，例如 BAT1=8V，收到: {text}")
    ref, val = text.split("=", 1)
    ref, val = ref.strip(), val.strip()
    if not ref or not val:
        raise argparse.ArgumentTypeError(f"REF 与 VALUE 均不能为空: {text}")
    return ref, val


def _summarize_columns(steps: list[dict]) -> list[tuple[str, str, str]]:
    """Pick readable ``(kind, key, header)`` columns for the adjust summary table."""
    import re

    top_ref = re.compile(r"^[A-Za-z]+\d+$")
    meters: list[str] = []
    ic_pins: dict[str, list[str]] = {}
    for s in steps:
        v = s["voltages"]
        for m in sorted(v.get("meters", {})):
            if m not in meters:
                meters.append(m)
        for ref, pins in v.get("parts", {}).items():
            if ref.startswith("U") and top_ref.match(ref):
                ic_pins.setdefault(ref, [])
                for pin in pins:
                    if pin.upper() == "GND" or pin in ic_pins[ref]:
                        continue
                    ic_pins[ref].append(pin)
    cols: list[tuple[str, str, str]] = [("m", m, m) for m in sorted(meters)]
    for ref in sorted(ic_pins):
        for pin in ic_pins[ref][:4]:
            cols.append(("p", f"{ref}|{pin}", f"{ref}.{pin}"))
    return cols[:8]


def _lookup_col(step: dict, kind: str, key: str) -> str:
    v = step["voltages"]
    if kind == "m":
        return v.get("meters", {}).get(key, "-")
    ref, pin = key.split("|", 1)
    return v.get("parts", {}).get(ref, {}).get(pin, "-")


def _print_adjust_table(steps: list[dict]) -> None:
    cols = _summarize_columns(steps)
    if not cols:
        print("[adjust] (no terminal voltage readings returned by Proteus)")
        return
    header = ["Step"] + [h for _, _, h in cols]
    rows: list[list[str]] = []
    for s in steps:
        rows.append([s["label"]] + [_lookup_col(s, k, key) for k, key, _ in cols])
    widths = [max(len(r[i]) for r in [header] + rows) for i in range(len(header))]
    line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(header))
    print("\n" + line)
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print("  ".join(r[i].ljust(widths[i]) for i in range(len(header))))
    print()


def cmd_play(args: argparse.Namespace) -> int:
    """Open a project in Proteus 9.1 on the user's desktop and leave it running (by default)."""
    repo_env.ensure_engine(fetch=True)
    from pds9_automatic_api import win32

    import mc51_run
    from project_edit import read_voltages

    pdsprj, slug, comp_dir = _resolve_pdsprj_target(args.target)
    out_dir = (Path(args.out_dir).resolve() if args.out_dir else OUT_DIR / "play" / slug)
    # For in-repo circuit ids, open an isolated copy so even Ctrl+S inside Proteus never dirties circuits/.
    try:
        pdsprj.resolve().relative_to(CIRCUITS_DIR.resolve())
        pdsprj = _copy_project_for_step(pdsprj, out_dir)
    except ValueError:
        out_dir.mkdir(parents=True, exist_ok=True)
    port = repo_env.mcp_port()
    if _port_in_use(port):
        raise SystemExit(
            f"ProPilot MCP 端口 {port} 正被另一个已打开的 Proteus 占用。请先关闭桌面上的旧 Proteus 窗口再运行 play。"
        )

    shot_path = out_dir / "live.png"

    print(f"[play] opening {pdsprj} in Proteus 9.1 ...", flush=True)
    session = repo_env.open_session(pdsprj)
    detach = False
    try:
        session.window.maximize()
        win32.focus(session.window.hwnd)
        session.start()
        mc51_run.fit_view(session)
        t0 = mc51_run.sim_now(session)
        mc51_run.wait_sim(session, t0 + max(args.sim_seconds, 0.5), timeout=30.0)

        actions_report: list[dict] = []
        if args.actions:
            spec = registry().get(slug)
            actions = (spec or {}).get("anim", {}).get("actions") or []
            if not actions:
                print(f"[play] {slug} 没有预设按键动作（不是动作交互类规格），改为纯运行观察", flush=True)
            else:
                page = mc51_run.page_map(session)
                for idx, item in enumerate(actions[: args.max_actions or len(actions)], start=1):
                    click_pt, settle_s = item[0], float(item[1])
                    session.run()
                    if click_pt is not None:
                        px, py = page.to_pixel(*click_pt)
                        session.window.click(px, py, hold=0.14)
                        time.sleep(0.12)
                    if settle_s > 0:
                        now = mc51_run.sim_now(session)
                        mc51_run.wait_sim(session, now + settle_s, timeout=30.0)
                    session.capture(shot_path, crop_top=win32.PROTEUS_TITLEBAR_PX)
                    fpath = out_dir / f"action_{idx:02d}.png"
                    session.capture(fpath, crop_top=win32.PROTEUS_TITLEBAR_PX)
                    actions_report.append({"step": idx, "click_page": click_pt, "screenshot": str(fpath)})
                    print(f"[play] action {idx}/{min(len(actions), args.max_actions or len(actions))} done -> {fpath.name}", flush=True)

        # Brief pause to read live voltages, then run again and grab screenshot.
        session.pause()
        try:
            volts = read_voltages(session)
        except Exception as exc:
            volts = {"meters": {}, "parts": {}, "error": str(exc)}
        session.run()
        time.sleep(0.4)
        session.capture(shot_path, crop_top=win32.PROTEUS_TITLEBAR_PX)
        win32.focus(session.window.hwnd)

        report = {
            "project": str(pdsprj),
            "pid": session.process.pid,
            "simTimeSeconds": round(mc51_run.sim_now(session), 4),
            "voltages": volts,
            "screenshot": str(shot_path),
            "actions": actions_report,
        }
        (out_dir / "play_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"[play] screenshot: {shot_path}")
        if volts.get("meters"):
            print(f"[play] live voltmeters: {volts['meters']}")

        if args.close_after > 0:
            now = mc51_run.sim_now(session)
            mc51_run.wait_sim(session, now + args.close_after, timeout=60.0)
            session.close()
            print(f"[play] closed Proteus after --close-after {args.close_after}s (project files unmodified)")
        else:
            session.run()
            detach = True
            print(
                f"\n[play] Proteus 9.1 已最大化并正在运行（PID {session.process.pid}），窗口留在桌面上交给你实操：\n"
                "  - 可以直接点击开关/电位器/探针，随便改随便保存——运行的是隔离副本，仓库 circuits/ 原文件绝不被改写。\n"
                "  - 玩完直接关闭该 Proteus 窗口（若提示保存可选择不保存）即可。"
            )
        return 0
    finally:
        if not detach:
            try:
                session.close()
            except Exception:
                pass


def _copy_project_for_step(src_pdsprj: Path, dst_dir: Path) -> Path:
    import shutil

    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_pdsprj, dst_dir / src_pdsprj.name)
    for pattern in ("*.hex", "*.bin", "*.elf", "*.lst"):
        for extra in src_pdsprj.parent.glob(pattern):
            if extra.is_file():
                shutil.copy2(extra, dst_dir / extra.name)
    return dst_dir / src_pdsprj.name


def cmd_adjust(args: argparse.Namespace) -> int:
    """Run baseline vs modified component values in real Proteus 9.1 and compare voltages."""
    repo_env.ensure_engine(fetch=True)
    from pds9_automatic_api import win32

    import mc51_run
    from project_edit import read_voltages, set_part_value

    if args.sweep and len(args.sweep) != 1:
        raise SystemExit("一次只支持一个 --sweep REF=v1,v2,...；如需改多个器件请用多个 --set REF=VAL")
    steps_plan: list[tuple[str, list[tuple[str, str]]]] = [("baseline", [])]
    if args.sweep:
        ref, raw_vals = args.sweep[0]
        values = [v.strip() for v in raw_vals.split(",") if v.strip()]
        if len(values) < 2:
            raise SystemExit("--sweep 至少需要 2 个逗号分隔的值，例如 --sweep BAT1=12V,8V,6V")
        for v in values:
            steps_plan.append((f"{ref}={v}", [(ref, v)]))
    else:
        merged: list[tuple[str, str]] = []
        for pair in args.set_values:
            merged.append(pair)
        label = ", ".join(f"{r}={v}" for r, v in merged)
        steps_plan.append((label, merged))

    pdsprj, slug, _comp = _resolve_pdsprj_target(args.target)
    port = repo_env.mcp_port()
    if _port_in_use(port):
        raise SystemExit(
            f"ProPilot MCP 端口 {port} 正被另一个已打开的 Proteus 占用。请先关闭桌面上的旧 Proteus 窗口再运行 adjust。"
        )

    work_root = (Path(args.out_dir).resolve() if args.out_dir else OUT_DIR / "adjust" / slug)
    work_root.mkdir(parents=True, exist_ok=True)
    print(f"[adjust] target = {pdsprj}\n[adjust] isolated work folder = {work_root}", flush=True)

    results: list[dict] = []
    for idx, (label, changes) in enumerate(steps_plan):
        safe_label = "".join(ch if ch.isalnum() or ch in "-_=." else "_" for ch in label)
        step_dir = work_root / f"{idx:02d}_{safe_label}"
        step_pds = _copy_project_for_step(pdsprj, step_dir)
        applied = []
        for ref, val in changes:
            info = set_part_value(step_pds, ref, val)
            applied.append(info)
            print(f"[adjust] {label}: set {ref}: {info['old']} -> {info['new']}", flush=True)

        session = None
        try:
            session = repo_env.open_session(step_pds)
            session.window.maximize()
            win32.focus(session.window.hwnd)
            session.start()
            mc51_run.fit_view(session)
            now = mc51_run.sim_now(session)
            mc51_run.wait_sim(session, now + max(args.sim_seconds, 0.3), timeout=30.0)
            session.pause()
            volts = read_voltages(session)
            session.run()
            time.sleep(0.35)
            shot = step_dir / "live.png"
            session.capture(shot, crop_top=win32.PROTEUS_TITLEBAR_PX)
        finally:
            if session is not None:
                session.close()

        results.append(
            {
                "label": label,
                "changes": applied,
                "voltages": volts,
                "screenshot": str(shot),
                "project": str(step_pds),
            }
        )
        print(f"[adjust] {label}: meters={volts.get('meters', {})} screenshot={shot.name}", flush=True)

    report_path = work_root / "adjust_report.json"
    report_path.write_text(
        json.dumps({"target": str(pdsprj), "steps": results}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _print_adjust_table(results)
    print(f"[adjust] report: {report_path}")
    print("[adjust] 每一步的可独立打开的 .pdsprj 与全屏运行截图都在上述目录中，仓库原文件未被改动。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pipeline.py",
        description="Proteus 9.1 Circuit Library 全自动化流水线统一入口",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="列出全部电路规格与工件状态")
    p_list.add_argument("--json", action="store_true", help="输出 JSON")
    p_list.set_defaults(func=cmd_list)

    p_doc = sub.add_parser("doctor", help="环境体检：Proteus 路径/版本、ProPilot MCP、引擎、模板")
    p_doc.add_argument("--fix", action="store_true", help="自动拉取缺失引擎到 .cache/ 并开启注册表 ProPilot MCP")
    p_doc.add_argument("--json", action="store_true", help="输出 JSON 报告")
    p_doc.set_defaults(func=cmd_doctor)

    p_play = sub.add_parser("play", help="在 Proteus 9.1 中打开并运行电路（默认保持窗口打开交给你玩）")
    p_play.add_argument("target", help="电路 id、.pdsprj 路径或网站下载的 .zip 路径")
    p_play.add_argument("--sim-seconds", type=float, default=2.0, help="截图前仿真运行的秒数（默认 2.0）")
    p_play.add_argument("--actions", action="store_true", help="若该规格带交互动作，自动按顺序点击画布按键并截图")
    p_play.add_argument("--max-actions", type=int, default=0, help="配合 --actions 限制最多演示多少步（0=全部）")
    p_play.add_argument("--close-after", type=float, default=0.0, help=">0 时仿真再运行指定秒数后自动关闭 Proteus（默认 0=留在桌面）")
    p_play.add_argument("--out-dir", type=str, default=None, help="截图与报告输出目录（默认 out/play/<id>）")
    p_play.set_defaults(func=cmd_play)

    p_adj = sub.add_parser("adjust", help="实战改参：在隔离副本上改器件值并在实机读取电压对比")
    p_adj.add_argument("target", help="电路 id、.pdsprj 路径或 .zip 路径（如 pwr-08-7806-regulator）")
    group = p_adj.add_mutually_exclusive_group(required=True)
    group.add_argument("--set", dest="set_values", action="append", type=_parse_assign, metavar="REF=VAL", help="修改器件值（可重复传入多个 REF=VAL 一起改）")
    group.add_argument("--sweep", action="append", type=_parse_assign, metavar="REF=v1,v2,v3", help="对单个器件连续扫多个值")
    p_adj.add_argument("--sim-seconds", type=float, default=1.5, help="每档参数仿真稳定时间（默认 1.5s）")
    p_adj.add_argument("--out-dir", type=str, default=None, help="输出目录（默认 out/adjust/<id>）")
    p_adj.set_defaults(func=cmd_adjust)

    p_gate = sub.add_parser("gate", help="离线质检（CI 同款门禁）")
    p_gate.add_argument("--with-site", action="store_true", help="同时校验 site/ 站点数据与 circuits/ 同步")
    p_gate.add_argument("--no-engine", action="store_true", help="跳过依赖 pds9_automatic_api 的 DSN 解析检查")
    p_gate.add_argument("--json", action="store_true", help="输出 JSON 报告")
    p_gate.set_defaults(func=cmd_gate)

    p_render = sub.add_parser("render", help="离线重建原理图到临时目录并校验 0 斜线")
    p_render.add_argument("ids", nargs="*", help="电路 id（默认配合 --all）")
    p_render.add_argument("--all", action="store_true", help="处理全部注册规格")
    p_render.set_defaults(func=cmd_render)

    p_sim = sub.add_parser("simulate", help="实机 Proteus 9.1 流水线（生成→仿真→截图/动画→日志/SDF/manifest）")
    p_sim.add_argument("ids", nargs="*", help="电路 id（省略则配合 --all 批量处理）")
    p_sim.add_argument("--all", action="store_true", help="处理全部注册规格（默认跳过已完整工件）")
    p_sim.add_argument("--force", action="store_true", help="忽略已有工件，强制重跑")
    p_sim.add_argument("--out-dir", type=str, default=None, help="输出到指定隔离目录（不污染 circuits/ 仓库目录）")
    p_sim.add_argument("--keep-open", action="store_true", help="仿真结束后保持 Proteus 窗口打开（留给用户调整）")
    p_sim.set_defaults(func=cmd_simulate)

    p_ev = sub.add_parser("evidence", help="对已有工程补录 simulation.log 与 .sdf（不重建原理图）")
    p_ev.add_argument("ids", nargs="*", help="电路 id（默认配合 --all）")
    p_ev.add_argument("--all", action="store_true", help="处理全部电路")
    p_ev.set_defaults(func=cmd_evidence)

    p_san = sub.add_parser("sanitize", help="隐私脱敏：把 circuits/ 文本工件里的本机用户目录替换为 %TEMP% / %USERPROFILE%")
    p_san.set_defaults(func=cmd_sanitize)

    p_cat = sub.add_parser("catalog", help="重建站点数据、预览资源与 ZIP 下载包")
    p_cat.set_defaults(func=cmd_catalog)

    p_all = sub.add_parser("all", help="gate → catalog → gate --with-site")
    p_all.add_argument("--no-engine", action="store_true", help="跳过依赖 pds9_automatic_api 的 DSN 解析检查")
    p_all.set_defaults(func=cmd_all)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
