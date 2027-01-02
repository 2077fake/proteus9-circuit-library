"""Build the static catalog data, preview assets, and downloadable ZIPs for the Pages site.

Whenever a new circuit is added under ``circuits/<id>/`` with a ``circuit.json`` manifest,
run:

    python scripts/build_catalog.py

It automatically:
1. Validates every circuit's manifest, .pdsprj file, and preview PNGs;
2. Copies preview images into ``site/assets/circuits/<id>/``;
3. Copies the direct ``.pdsprj`` and builds a ready-to-use ``site/downloads/<id>.zip``
   bundle (including .pdsprj, firmware source, .hex, .sdf netlist, simulation log, and README);
4. Generates ``site/data/circuits.json`` consumed by the static GitHub Pages frontend.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import zipfile
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from catalog_contract import manifest_fingerprint
import repo_env

ENGINE_ROOT = repo_env.ensure_engine(fetch=False)

from pds9_automatic_api.canvas import detect_frame
from pds9_automatic_api.errors import UiBlocked
from pds9_automatic_api.project import ProjectContainer, Schematic

REPO_ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"
SITE_DIR = REPO_ROOT / "site"
ASSETS_DIR = SITE_DIR / "assets" / "circuits"
DOWNLOADS_DIR = SITE_DIR / "downloads"
DATA_PATH = SITE_DIR / "data" / "circuits.json"

TARGET_ASPECT = 16.0 / 10.0
MIN_OUT_WIDTH = 1280


def _frame_to_aspect(
    content: Image.Image,
    bg_rgb: tuple[int, int, int],
    *,
    pad_ratio: float = 0.14,
    aspect: float = TARGET_ASPECT,
    min_width: int = MIN_OUT_WIDTH,
) -> Image.Image:
    """Place *content* centered on a clean canvas of *bg_rgb* with balanced padding and exact aspect."""
    w, h = content.size
    pad = max(24, int(round(max(w, h) * pad_ratio)))
    box_w = w + 2 * pad
    box_h = h + 2 * pad
    if box_w / box_h < aspect:
        box_w = int(round(box_h * aspect))
    else:
        box_h = int(round(box_w / aspect))

    canvas = Image.new("RGB", (box_w, box_h), bg_rgb)
    canvas.paste(content, ((box_w - w) // 2, (box_h - h) // 2))

    if box_w < min_width:
        scale = min_width / box_w
        new_size = (min_width, int(round(box_h * scale)))
        canvas = canvas.resize(new_size, Image.Resampling.LANCZOS)
        canvas = canvas.filter(ImageFilter.UnsharpMask(radius=0.8, percent=70, threshold=3))
    return canvas


def frame_circuit_preview(src: Path, dst: Path) -> None:
    """Strip Proteus UI chrome and frame only the circuit schematic cleanly at 16:10."""
    with Image.open(src) as raw:
        img = raw.convert("RGB")

    # Only run page-frame stripping on full Proteus window captures; smaller
    # images are already cropped close-ups and must not have internal wire loops
    # mistaken for a page border.
    is_full_window = img.width >= 1600 and img.height >= 900
    try:
        if not is_full_window:
            raise UiBlocked("already cropped")
        left, top, right, bottom = detect_frame(img)
        inset = 8
        sheet = img.crop((left + inset, top + inset, right - inset, bottom - inset))
        arr = np.asarray(sheet, dtype=np.int16)
        bg = np.median(arr.reshape(-1, 3), axis=0)
        bg_rgb = tuple(int(round(c)) for c in bg)
        mask = np.abs(arr - bg).max(axis=2) > 16
        ys, xs = np.where(mask)
        if len(xs) > 0:
            tight = sheet.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
            framed = _frame_to_aspect(tight, bg_rgb, pad_ratio=0.14)
        else:
            framed = sheet
    except UiBlocked:
        # Already a close-up crop (e.g., Virtual Terminal, cropped digital gate, 7-seg strip):
        # keep every pixel intact and pad cleanly to 16:10 using the image's own corner background.
        arr = np.asarray(img, dtype=np.int16)
        corners = np.vstack([
            arr[:8, :8].reshape(-1, 3),
            arr[:8, -8:].reshape(-1, 3),
            arr[-8:, :8].reshape(-1, 3),
            arr[-8:, -8:].reshape(-1, 3),
        ])
        bg_rgb = tuple(int(round(c)) for c in np.median(corners, axis=0))
        framed = _frame_to_aspect(img, bg_rgb, pad_ratio=0.08)

    dst.parent.mkdir(parents=True, exist_ok=True)
    framed.save(dst, optimize=True)

CATEGORIES = [
    {
        "id": "all",
        "name": "全部电路",
        "icon": "grid",
        "desc": "全库实机仿真验证电路统一检索",
        "accent": "#38bdf8",
        "chips": ["74LS", "NE555", "LM741", "7805", "AT89C51"],
    },
    {
        "id": "digital-logic",
        "name": "数字逻辑 IC",
        "icon": "gate",
        "desc": "74LS 门电路、译码选择、计数分频、触发器、加法比较与码制变换，适合数电实验与组合/时序逻辑课设",
        "accent": "#10b981",
        "chips": ["74LS00", "74LS138", "74LS151", "74LS161", "74LS283"],
    },
    {
        "id": "analog-555",
        "name": "模拟与 555 定时",
        "icon": "wave",
        "desc": "NE555 振荡单稳态、LM741 比例放大/求和/比较器、三极管偏置与 RC 充放电，适合模电实验与波形调理",
        "accent": "#a78bfa",
        "chips": ["NE555", "LM741", "2N2222", "1N4148"],
    },
    {
        "id": "power-supply",
        "name": "电源与稳压",
        "icon": "bolt",
        "desc": "78xx 正压、79xx 负压、正负对称双电源、LM317 可调稳压与稳压管/整流滤波，含真实电压表读数验证",
        "accent": "#f59e0b",
        "chips": ["7805", "7905", "LM317T", "1N4733A"],
    },
    {
        "id": "motor-interface",
        "name": "电机与驱动接口",
        "icon": "motor",
        "desc": "L293D H 桥正反转、光耦隔离、MOSFET/三极管/达林顿管负载驱动与继电器控制，适合机电接口与功率驱动",
        "accent": "#fb7185",
        "chips": ["L293D", "4N25", "PC817", "TIP122", "IRLZ44N"],
    },
    {
        "id": "mcu-8051",
        "name": "51 单片机应用",
        "icon": "cpu",
        "desc": "AT89C51 汇编固件联合仿真，覆盖 LCD/数码管、串口、步进电机 PWM、矩阵键盘、ADC 采集与 LED 花样，均附源码与 HEX",
        "accent": "#38bdf8",
        "chips": ["AT89C51", "LCD1602", "ADC0808", "CD4094"],
    },
]


def _human_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _package_readme(meta: dict, pdsprj_name: str, hex_name: str | None) -> str:
    lines = [
        f"# {meta['title']} ({meta['id']})",
        "",
        meta["summary"],
        "",
        "## 使用方法",
        f"1. 使用 Proteus 9.1 SP2（推荐 Build 42460 及以上）直接打开 `{pdsprj_name}`。",
    ]
    if hex_name:
        lines.append(
            f"2. 双击电路中的单片机（U1 AT89C51），将 `Program File` 指向本压缩包内的 `{hex_name}`（若已放入 `C:\\51hex\\` 则可直接运行）。"
        )
        lines.append("3. 点击左下角运行按钮（Play / F12）即可观察实时仿真效果。")
    else:
        lines.append("2. 本电路为纯硬件仿真工程，无需固件，点击左下角运行按钮（Play / F12）即可观察实时仿真效果。")
    lines.extend([
        "",
        "## 逻辑分析",
        meta.get("logicAnalysis", ""),
        "",
        "## 计算公式",
    ])
    for item in meta.get("formulas", []):
        if isinstance(item, dict):
            lines.append(f"- **{item.get('name', '')}**：`{item.get('expression', '')}`" + (f" —— {item.get('note')}" if item.get("note") else ""))
    lines.extend([
        "",
        "## 行为触发与反馈",
    ])
    for item in meta.get("triggerFeedback", []):
        if isinstance(item, dict):
            lines.append(f"- {item.get('trigger', '')} → {item.get('feedback', '')}")
    lines.extend([
        "",
        "## 核心器件清单 (BOM)",
        *(f"- {part}" for part in meta.get("components", [])),
        "",
        "## 说明",
        "本工程来源于 Proteus 9.1 Circuit Library (https://2077fake.github.io/proteus9-circuit-library/)，仅供学习与教学仿真参考。",
        "",
    ])
    return "\n".join(lines)


ZIP_FIXED_TIME = (2026, 1, 1, 0, 0, 0)
#: Text artifacts are stored with LF endings so bundles are identical on Windows / Linux checkouts.
TEXT_MEMBER_SUFFIXES = {".sdf", ".log", ".a51", ".asm", ".hex", ".inc", ".txt"}


def _canonical_member_bytes(name: str, data: bytes) -> bytes:
    if Path(name).suffix.lower() in TEXT_MEMBER_SUFFIXES:
        return data.replace(b"\r", b"")
    return data


def _write_zip_member(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
    """Write a member with a fixed timestamp/attributes so rebuilt bundles are byte-identical."""
    info = zipfile.ZipInfo(name, date_time=ZIP_FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def build_catalog() -> dict:
    if ASSETS_DIR.exists():
        shutil.rmtree(ASSETS_DIR)
    if DOWNLOADS_DIR.exists():
        shutil.rmtree(DOWNLOADS_DIR)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

    entries: list[dict] = []
    for manifest_path in sorted(CIRCUITS_DIR.glob("*/circuit.json")):
        folder = manifest_path.parent
        meta = json.loads(manifest_path.read_text(encoding="utf-8"))
        cid = meta["id"]

        pdsprj_files = sorted(folder.glob("*.pdsprj"))
        if not pdsprj_files:
            raise FileNotFoundError(f"{cid}: no .pdsprj file found in {folder}")
        pdsprj = pdsprj_files[0]

        # Quality gate: refuse any circuit that still contains diagonal wires
        dsn_schematic = Schematic(ProjectContainer(pdsprj).members["ROOT.DSN"])
        diagonal_wires = [
            w.points
            for w in dsn_schematic.wires()
            if any(
                abs(a[0] - b[0]) > 1 and abs(a[1] - b[1]) > 1
                for a, b in zip(w.points, w.points[1:])
            )
        ]
        if diagonal_wires:
            raise ValueError(
                f"{cid}: found {len(diagonal_wires)} diagonal wire(s) in {pdsprj.name}; "
                "every schematic wire must be 90-degree orthogonal"
            )

        # Build cleanly framed circuit-only preview images (strips Proteus UI chrome)
        img_out_dir = ASSETS_DIR / cid
        img_out_dir.mkdir(parents=True, exist_ok=True)
        images_meta: list[dict] = []
        for img_item in meta.get("images", []):
            src_img = folder / "images" / img_item["file"]
            if not src_img.is_file():
                raise FileNotFoundError(f"{cid}: missing image {src_img}")
            dst_img = img_out_dir / img_item["file"]
            frame_circuit_preview(src_img, dst_img)
            img_hash = hashlib.sha256(dst_img.read_bytes()).hexdigest()[:8]
            images_meta.append({
                "src": f"assets/circuits/{cid}/{img_item['file']}?v={img_hash}",
                "label": img_item["label"],
            })
        if not images_meta:
            raise ValueError(f"{cid}: at least one preview image is required")

        # Detect optional live simulation animated WebP (recorded via record_animations.py)
        anim_src = folder / "images" / "demo.webp"
        animation_url = None
        if anim_src.is_file():
            anim_dst = img_out_dir / "demo.webp"
            shutil.copy2(anim_src, anim_dst)
            anim_hash = hashlib.sha256(anim_dst.read_bytes()).hexdigest()[:8]
            animation_url = f"assets/circuits/{cid}/demo.webp?v={anim_hash}"
            # Keep the static schematic first so the gallery opens on the clean
            # silkscreen layout; the live animation stays available as a thumb.
            images_meta.append({
                "src": animation_url,
                "label": "▶ 实机仿真动画 (LIVE)",
                "isAnimation": True,
            })

        # Direct .pdsprj download copy
        direct_pdsprj = DOWNLOADS_DIR / f"{cid}.pdsprj"
        shutil.copy2(pdsprj, direct_pdsprj)

        # Build complete .zip bundle
        hex_files = sorted(folder.glob("*.hex"))
        hex_name = hex_files[0].name if hex_files else None
        source_files = sorted(
            [p for p in folder.iterdir() if p.suffix.lower() in {".a51", ".asm", ".c", ".h"}]
        )
        source_preview = None
        source_filename = None
        if source_files:
            source_filename = source_files[0].name
            source_preview = source_files[0].read_text(encoding="utf-8", errors="replace")

        zip_path = DOWNLOADS_DIR / f"{cid}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            _write_zip_member(
                zf,
                f"{cid}/README.txt",
                _package_readme(meta, pdsprj.name, hex_name).encode("utf-8"),
            )
            for item in sorted(folder.rglob("*")):
                if not item.is_file():
                    continue
                if item.name == "circuit.json" or item.suffix.lower() == ".workspace":
                    continue
                if "Project Backups" in item.parts:
                    continue
                rel = item.relative_to(folder).as_posix()
                _write_zip_member(
                    zf,
                    f"{cid}/{rel}",
                    _canonical_member_bytes(rel, item.read_bytes()),
                )

        raw_cover_idx = meta.get("coverIndex", len(meta.get("images", [])) - 1)
        cover_offset = 0
        static_cover = images_meta[cover_offset + raw_cover_idx]["src"]
        entries.append({
            "id": cid,
            "manifestFingerprint": manifest_fingerprint(meta),
            "title": meta["title"],
            "subtitle": meta.get("subtitle", ""),
            "category": meta["category"],
            "difficulty": meta.get("difficulty", "入门"),
            "hasFirmware": bool(hex_name or source_filename),
            "hasAnimation": bool(animation_url),
            "animation": animation_url,
            "proteusVersion": meta.get("proteusVersion", "Proteus 9.1 SP2"),
            "updated": meta.get("updated", date.today().isoformat()),
            "summary": meta["summary"],
            "highlights": meta.get("highlights", []),
            "components": meta.get("components", []),
            "tags": meta.get("tags", []),
            "usageNote": meta.get("usageNote", ""),
            "logicAnalysis": meta.get("logicAnalysis", ""),
            "formulas": meta.get("formulas", []),
            "triggerFeedback": meta.get("triggerFeedback", []),
            "images": images_meta,
            "cover": static_cover,
            "pdsprjFile": pdsprj.name,
            "pdsprjUrl": f"downloads/{cid}.pdsprj",
            "pdsprjSize": _human_size(pdsprj.stat().st_size),
            "zipUrl": f"downloads/{cid}.zip",
            "zipSize": _human_size(zip_path.stat().st_size),
            "hexFile": hex_name,
            "sourceFile": source_filename,
            "sourceCode": source_preview,
        })

    catalog = {
        "siteTitle": "Proteus 9.1 Circuit Library",
        "siteSubtitle": "开箱即用的 Proteus 9.1 实机仿真电路库",
        "generatedAt": date.today().isoformat(),
        "totalCircuits": len(entries),
        "categories": CATEGORIES,
        "circuits": entries,
    }
    DATA_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    data_hash = stamp_site_hashes()
    print(f"Built catalog: {len(entries)} circuits -> {DATA_PATH} (v={data_hash})")
    return catalog


def _sync_index_stats(index_text: str, catalog: dict) -> str:
    """Keep static fallback KPI counts in index.html synchronized with circuits.json."""
    entries = catalog.get("circuits", [])
    total = len(entries)
    anim = sum(1 for c in entries if c.get("hasAnimation"))
    pure_hw = sum(1 for c in entries if not c.get("hasFirmware"))
    cats = sum(1 for c in catalog.get("categories", []) if c.get("id") != "all")
    updated = catalog.get("generatedAt", "")
    replacements = (
        (r'(id="statTotal">)\d+(</span>)', rf"\g<1>{total}\g<2>"),
        (r'(id="statAnim">)\d+(</span>)', rf"\g<1>{anim}\g<2>"),
        (r'(id="statPureHw">)\d+(</span>)', rf"\g<1>{pure_hw}\g<2>"),
        (r'(id="statCategories">)\d+(</span>)', rf"\g<1>{cats}\g<2>"),
        (r'(id="catSummaryTag">)[^<]*(</span>)', rf"\g<1>共 {total} 个电路 · {cats} 大门类\g<2>"),
    )
    for pattern, repl in replacements:
        index_text = re.sub(pattern, repl, index_text)
    if updated:
        index_text = re.sub(
            r'(id="statUpdated">)[^<]*(</span>)',
            rf"\g<1>数据更新：{updated}\g<2>",
            index_text,
        )
    return index_text


def stamp_site_hashes() -> str:
    """Stamp content hashes and live fallback counts onto site static files."""
    # GitHub Pages CDN and browsers always pick up the newest build immediately.
    data_hash = hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()[:8]
    css_hash = hashlib.sha256((SITE_DIR / "styles.css").read_bytes()).hexdigest()[:8]
    app_path = SITE_DIR / "app.js"
    app_text = app_path.read_text(encoding="utf-8")
    app_text = re.sub(
        r'fetch\("data/circuits\.json(?:\?v=[0-9a-f]+)?"\)',
        f'fetch("data/circuits.json?v={data_hash}")',
        app_text,
    )
    app_path.write_text(app_text, encoding="utf-8", newline="\n")
    js_hash = hashlib.sha256(app_path.read_bytes()).hexdigest()[:8]

    index_path = SITE_DIR / "index.html"
    index_text = index_path.read_text(encoding="utf-8")
    if DATA_PATH.is_file():
        index_text = _sync_index_stats(index_text, json.loads(DATA_PATH.read_text(encoding="utf-8")))
    index_text = re.sub(
        r'href="styles\.css(?:\?v=[0-9a-f]+)?"',
        f'href="styles.css?v={css_hash}"',
        index_text,
    )
    index_text = re.sub(
        r'src="app\.js(?:\?v=[0-9a-f]+)?"',
        f'src="app.js?v={js_hash}"',
        index_text,
    )
    index_path.write_text(index_text, encoding="utf-8", newline="\n")
    return data_hash


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build catalog data, previews, ZIPs, and cache hashes")
    parser.add_argument(
        "--stamp-only",
        action="store_true",
        help="Only refresh ?v= content hashes on app.js/index.html without rebuilding ZIPs or images",
    )
    args = parser.parse_args()
    if args.stamp_only:
        data_hash = stamp_site_hashes()
        print(f"Stamped site asset hashes (data v={data_hash})")
    else:
        build_catalog()
