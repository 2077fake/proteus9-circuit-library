#!/usr/bin/env python3
"""Proteus 9.1 Circuit Library —— 全自动化链路统一入口。

把「电路规格 → 离线生成原理图 → 实机 Proteus 9.1 仿真取证 → 站点打包 → 质量门禁」
串成一条可重复执行的流水线：

    list       列出全部可重建规格（186 条）与每条电路的工件状态
    render     离线重建指定/全部原理图到临时目录，校验 0 斜线（不启动 Proteus，不改仓库文件）
    simulate   实机流水线：生成原理图 → 归一化 → 实机仿真 → 截图/LIVE 动画 → 日志/SDF/manifest
    evidence   不重建原理图，只对已有 .pdsprj 补录 simulation.log 与 .sdf 网表
    gate       离线质检（CI 同款门禁）：manifest / 工程容器 / 0 斜线 / 证据 / 截图 / 动画 / 站点同步
    catalog    重建站点数据、预览资源与 ZIP 下载包（等价 build_catalog.py）
    all        gate → catalog → gate --with-site

示例::

    python scripts/pipeline.py list
    python scripts/pipeline.py gate
    python scripts/pipeline.py gate --with-site
    python scripts/pipeline.py render --all
    python scripts/pipeline.py simulate pwr-08-7806-regulator
    python scripts/pipeline.py evidence dig-04-quiz-buzzer
    python scripts/pipeline.py catalog
    python scripts/pipeline.py all

依赖：Python 3.11+、pillow、numpy；DSN 解析与实机步骤另需
`ATELIER51_ROOT`（默认同级仓库 keil-proteus-8051-lab）与 Windows 上的 Proteus 9.1。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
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
ENGINE_ROOT = Path(
    os.environ.get("ATELIER51_ROOT", r"F:\相关项目\数字IC设计\keil-proteus-8051-lab")
)
for _entry in (str(SCRIPTS_DIR), str(ENGINE_ROOT)):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

import numpy as np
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

#: 文本工件在比较前统一换行（CRLF / CR → LF）：git 检出时 Windows 与 Linux 的换行不同，
#: 但 SDF、仿真日志、汇编/HEX 源码的语义必须一致。
TEXT_MEMBER_SUFFIXES = {".sdf", ".log", ".a51", ".asm", ".hex", ".inc", ".txt"}


def canonical_member_bytes(name: str, data: bytes) -> bytes:
    if Path(name).suffix.lower() in TEXT_MEMBER_SUFFIXES:
        return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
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
            from pds9_automatic_api.project import ProjectContainer, Schematic

            return ProjectContainer, Schematic
        except Exception as exc:  # pragma: no cover - depends on host
            message = f"cannot import pds9_automatic_api from {ENGINE_ROOT}: {exc}"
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
        self.check_images(folder, cid, meta)
        self.check_animation(folder, cid)
        return meta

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
        for cid in sorted(set(metas) - set(by_id)):
            self.error(cid, "site", "missing from site/data/circuits.json — run pipeline.py catalog")
        for cid in sorted(set(by_id) - set(metas)):
            self.error(cid, "site", "listed on the site but no longer in circuits/ — run pipeline.py catalog")
        for cid in sorted(set(metas) & set(by_id)):
            self._check_site_entry(cid, by_id[cid])

    @staticmethod
    def _site_asset(rel: str) -> Path:
        return SITE_DIR / str(rel).split("?", 1)[0]

    def _check_site_entry(self, cid: str, entry: dict) -> None:
        folder = CIRCUITS_DIR / cid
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
    engine_scripts = str(ENGINE_ROOT / "scripts")
    if engine_scripts not in sys.path:
        sys.path.insert(0, engine_scripts)
    import mc51_run
    from pds9_automatic_api import Session, win32

    cid = folder.name
    pdsprj_files = sorted(folder.glob("*.pdsprj"))
    if len(pdsprj_files) != 1:
        raise RuntimeError(f"expected exactly 1 .pdsprj, found {len(pdsprj_files)}")
    pdsprj = pdsprj_files[0]

    for attempt in (1, 2):
        session = None
        try:
            print(f"[evidence] {cid}: opening {pdsprj.name} in Proteus 9.1 ...", flush=True)
            session = Session(pdsprj)
            time.sleep(0.9)
            session.start()
            time.sleep(0.4)
            now = mc51_run.sim_now(session)
            mc51_run.wait_sim(session, now + sim_seconds, timeout=30.0)
            log_text = session.log()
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
    import circuit_runner as cr

    master = cr.ensure_master()
    specs = _select_specs(args.ids, args.all)
    skip_existing = (not args.force) and not args.ids
    failed: list[str] = []
    for spec in specs:
        try:
            cr.run_spec(spec, master=master, dry_run=False, skip_existing=skip_existing)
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
    p_sim.set_defaults(func=cmd_simulate)

    p_ev = sub.add_parser("evidence", help="对已有工程补录 simulation.log 与 .sdf（不重建原理图）")
    p_ev.add_argument("ids", nargs="*", help="电路 id（默认配合 --all）")
    p_ev.add_argument("--all", action="store_true", help="处理全部电路")
    p_ev.set_defaults(func=cmd_evidence)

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
