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

import json
import shutil
import zipfile
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"
SITE_DIR = REPO_ROOT / "site"
ASSETS_DIR = SITE_DIR / "assets" / "circuits"
DOWNLOADS_DIR = SITE_DIR / "downloads"
DATA_PATH = SITE_DIR / "data" / "circuits.json"

CATEGORIES = [
    {"id": "all", "name": "全部电路", "icon": "grid", "desc": "浏览全部已验证的 Proteus 9.1 仿真电路"},
    {"id": "mcu-8051", "name": "51 单片机应用", "icon": "cpu", "desc": "AT89C51 汇编固件与外设联合仿真"},
    {"id": "digital-logic", "name": "数字逻辑 IC", "icon": "gate", "desc": "74LS 系列门电路、译码器、计数器与时序系统"},
    {"id": "analog-555", "name": "模拟与定时电路", "icon": "wave", "desc": "NE555 振荡器、运放放大器与经典模拟电路"},
    {"id": "power-supply", "name": "电源与稳压", "icon": "bolt", "desc": "三端线性稳压、滤波与电源指示电路"},
    {"id": "motor-interface", "name": "电机与驱动接口", "icon": "motor", "desc": "L293D H 桥与大电流机电驱动电路"},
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
        "## 核心器件清单 (BOM)",
        *(f"- {part}" for part in meta.get("components", [])),
        "",
        "## 说明",
        "本工程来源于 Proteus 9.1 Circuit Library (https://2077fake.github.io/proteus9-circuit-library/)，仅供学习与教学仿真参考。",
        "",
    ])
    return "\n".join(lines)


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

        # Copy preview images
        img_out_dir = ASSETS_DIR / cid
        img_out_dir.mkdir(parents=True, exist_ok=True)
        images_meta: list[dict] = []
        for img_item in meta.get("images", []):
            src_img = folder / "images" / img_item["file"]
            if not src_img.is_file():
                raise FileNotFoundError(f"{cid}: missing image {src_img}")
            dst_img = img_out_dir / img_item["file"]
            shutil.copy2(src_img, dst_img)
            images_meta.append({
                "src": f"assets/circuits/{cid}/{img_item['file']}",
                "label": img_item["label"],
            })
        if not images_meta:
            raise ValueError(f"{cid}: at least one preview image is required")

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
            zf.writestr(f"{cid}/README.txt", _package_readme(meta, pdsprj.name, hex_name))
            for item in sorted(folder.rglob("*")):
                if not item.is_file():
                    continue
                if item.name == "circuit.json" or item.suffix.lower() == ".workspace":
                    continue
                if "Project Backups" in item.parts:
                    continue
                rel = item.relative_to(folder).as_posix()
                zf.write(item, f"{cid}/{rel}")

        entries.append({
            "id": cid,
            "title": meta["title"],
            "subtitle": meta.get("subtitle", ""),
            "category": meta["category"],
            "difficulty": meta.get("difficulty", "入门"),
            "hasFirmware": bool(hex_name or source_filename),
            "proteusVersion": meta.get("proteusVersion", "Proteus 9.1 SP2"),
            "updated": meta.get("updated", date.today().isoformat()),
            "summary": meta["summary"],
            "highlights": meta.get("highlights", []),
            "components": meta.get("components", []),
            "tags": meta.get("tags", []),
            "usageNote": meta.get("usageNote", ""),
            "images": images_meta,
            "cover": images_meta[-1]["src"],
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
    DATA_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Built catalog: {len(entries)} circuits -> {DATA_PATH}")
    return catalog


if __name__ == "__main__":
    build_catalog()
