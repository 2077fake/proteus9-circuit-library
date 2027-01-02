"""Shared Proteus 9.1 builder/simulator/animator runner for circuit batches.

Normalizes each .pdsprj, checks 0 diagonal wires, simulates live in Proteus 9.1,
captures static PNGs + locked-crop animated WebP (in a single Proteus session!),
saves simulation.log, SDF netlist, and circuit.json, and asserts clean simulation.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import privacy
import repo_env

ENGINE_ROOT = repo_env.ensure_engine(fetch=False)
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))
if str(ENGINE_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT / "scripts"))

import mc51_board
import mc51_run
from pds9_automatic_api import Session, win32
from pds9_automatic_api.canvas import detect_frame
from pds9_automatic_api.project import ProjectContainer, Schematic

REPO_ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"
BLANK, MASTER = repo_env.templates()
DONOR = MASTER

ANIM_SIZE = (960, 600)
TARGET_ASPECT = ANIM_SIZE[0] / ANIM_SIZE[1]


def ensure_master() -> Path:
    if MASTER.is_file():
        return MASTER
    blank, donor = repo_env.templates()
    master = Path(os.environ.get("MC51_MASTER_DIR", str(MASTER.parent))) / "母版.pdsprj"
    mc51_board.make_master(master, blank=blank, donor=donor)
    return master


def set_prop(props: str, key: str, value: str) -> str:
    return mc51_board.set_property(props, key, value)


def assert_zero_diagonals(project: Path) -> None:
    cont = ProjectContainer(project)
    sch = Schematic(cont.members["ROOT.DSN"])
    bad = []
    for w in sch.wires():
        for (x1, y1), (x2, y2) in zip(w.points, w.points[1:]):
            if abs(x2 - x1) > 1.0 and abs(y2 - y1) > 1.0:
                bad.append((x1, y1, x2, y2))
    if bad:
        raise RuntimeError(f"{project.name} has {len(bad)} diagonal wire(s): {bad[:5]}")


def _non_bg_count(frame: Image.Image, bg_rgb: tuple[int, int, int]) -> int:
    arr = np.asarray(frame.convert("RGB"), dtype=np.int16)
    bg = np.array(bg_rgb, dtype=np.int16)
    return int((np.abs(arr - bg).max(axis=2) > 16).sum())


def _compute_locked_crop(
    raw_frames: list[Image.Image],
) -> tuple[tuple[int, int, int, int], tuple[int, int, int]]:
    img0 = raw_frames[0].convert("RGB")
    left, top, right, bottom = detect_frame(img0)
    inset = 8
    sheet0 = img0.crop((left + inset, top + inset, right - inset, bottom - inset))
    arr0 = np.asarray(sheet0, dtype=np.int16)
    bg = np.median(arr0.reshape(-1, 3), axis=0)
    bg_rgb = tuple(int(round(c)) for c in bg)
    mask = np.abs(arr0 - bg).max(axis=2) > 16
    if len(raw_frames) >= 2:
        sheet_last = raw_frames[-1].convert("RGB").crop((left + inset, top + inset, right - inset, bottom - inset))
        arr_last = np.asarray(sheet_last, dtype=np.int16)
        mask_last = np.abs(arr_last - bg).max(axis=2) > 16
        inter = mask & mask_last
        if inter.sum() > 500:
            mask = inter
    ys, xs = np.where(mask)
    x0 = left + inset + int(xs.min())
    y0 = top + inset + int(ys.min())
    x1 = left + inset + int(xs.max()) + 1
    y1 = top + inset + int(ys.max()) + 1
    return (x0, y0, x1, y1), bg_rgb


def _crop_frame_locked(
    raw: Image.Image,
    bbox: tuple[int, int, int, int],
    bg_rgb: tuple[int, int, int],
    *,
    pad_ratio: float = 0.14,
) -> Image.Image:
    content = raw.convert("RGB").crop(bbox)
    w, h = content.size
    pad = max(20, int(round(max(w, h) * pad_ratio)))
    box_w = w + 2 * pad
    box_h = h + 2 * pad
    if box_w / box_h < TARGET_ASPECT:
        box_w = int(round(box_h * TARGET_ASPECT))
    else:
        box_h = int(round(box_w / TARGET_ASPECT))
    canvas = Image.new("RGB", (box_w, box_h), bg_rgb)
    canvas.paste(content, ((box_w - w) // 2, (box_h - h) // 2))
    out = canvas.resize(ANIM_SIZE, Image.Resampling.LANCZOS)
    return out.filter(ImageFilter.UnsharpMask(radius=0.7, percent=55, threshold=3))


def _snapshot_stable(
    session: Session,
    bbox: tuple[int, int, int, int] | None = None,
    bg_rgb: tuple[int, int, int] | None = None,
    ref_non_bg: int | None = None,
) -> Image.Image:
    last = session.window.snapshot()
    if bbox is None or bg_rgb is None or ref_non_bg is None:
        return last
    for _ in range(5):
        cnt = _non_bg_count(last.convert("RGB").crop(bbox), bg_rgb)
        if cnt >= int(ref_non_bg * 0.72):
            return last
        time.sleep(0.25)
        last = session.window.snapshot()
    return last


def _save_webp(
    frames: list[Image.Image],
    durations: list[int],
    dest: Path,
    *,
    bg_rgb: tuple[int, int, int],
) -> None:
    counts = [_non_bg_count(f, bg_rgb) for f in frames]
    ref = counts[0]
    for idx, cnt in enumerate(counts):
        if ref == 0 or cnt < int(ref * 0.70) or cnt > int(ref * 1.40):
            raise RuntimeError(
                f"{dest}: frame {idx} failed visual check (non_bg={cnt}, ref={ref})"
            )
    dest.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        dest,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        quality=84,
        method=4,
    )
    print(f"  saved {dest.name}: {len(frames)} frames, {dest.stat().st_size / 1024:.1f} KB", flush=True)


def run_spec(
    spec: dict,
    *,
    master: Path,
    dry_run: bool = False,
    skip_existing: bool = False,
    out_dir: Path | None = None,
    keep_open: bool = False,
) -> None:
    cid = spec["id"]
    folder = (Path(out_dir) if out_dir is not None else CIRCUITS_DIR) / cid
    img_dir = folder / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    pdsprj = folder / spec["filename"]
    cjson = folder / "circuit.json"

    if skip_existing and not dry_run and pdsprj.is_file() and cjson.is_file():
        need_anim = bool(spec.get("anim"))
        has_anim = (img_dir / "demo.webp").is_file()
        has_log = (folder / "simulation.log").is_file()
        has_shots = all((img_dir / fname).is_file() for fname, _ in spec["sim_shots"])
        if has_shots and has_log and (not need_anim or has_anim):
            print(f"[{cid}] SKIP (already verified)", flush=True)
            return

    spec["builder"](pdsprj, blank=BLANK, master=master)
    # Re-place reference/value labels outside wires and symbols before Proteus opens
    # the file, so rebuilt circuits keep clean silkscreen instead of legacy offsets.
    from arrange_labels import arrange_project
    arrange_project(pdsprj, apply=True)
    assert_zero_diagonals(pdsprj)
    if dry_run:
        print(f"[{cid}] dry-run OK (0 diagonals)", flush=True)
        return

    print(f"[{cid}] normalizing + live simulating...", flush=True)
    for attempt in (1, 2):
        session = None
        detach = False
        try:
            mc51_run.normalise(pdsprj)
            session = repo_env.open_session(pdsprj)
            time.sleep(0.9)
            session.start()
            time.sleep(0.5)
            mc51_run.fit_view(session)
            time.sleep(0.2)

            # Static preview screenshot(s)
            for fname, target_t in spec["sim_shots"]:
                now = mc51_run.sim_now(session)
                if target_t > now:
                    mc51_run.wait_sim(session, target_t, timeout=30.0)
                session.capture(img_dir / fname, crop_top=win32.PROTEUS_TITLEBAR_PX)
                print(f"  shot {fname} @ t={mc51_run.sim_now(session):.2f}s", flush=True)

            # Optional live WebP animation recorded in the SAME session!
            anim = spec.get("anim")
            if anim:
                raw_frames: list[Image.Image] = []
                durations: list[int] = []
                bbox = None
                bg_rgb = None
                ref_nb = None

                if anim["mode"] == "series":
                    for delta in anim["steps"]:
                        if delta > 0:
                            now = mc51_run.sim_now(session)
                            mc51_run.wait_sim(session, now + delta, timeout=30.0)
                        snap = _snapshot_stable(session, bbox, bg_rgb, ref_nb)
                        if bbox is None:
                            bbox, bg_rgb = _compute_locked_crop([snap])
                            ref_nb = _non_bg_count(snap.convert("RGB").crop(bbox), bg_rgb)
                        raw_frames.append(snap)
                    durations = [anim["frame_ms"]] * len(raw_frames)
                else:
                    page = mc51_run.page_map(session)
                    for click_pt, settle_s, hold_ms in anim["actions"]:
                        if click_pt is not None:
                            px, py = page.to_pixel(*click_pt)
                            session.window.click(px, py, hold=0.14)
                            time.sleep(0.12)
                        if settle_s > 0:
                            now = mc51_run.sim_now(session)
                            mc51_run.wait_sim(session, now + settle_s, timeout=30.0)
                        snap = _snapshot_stable(session, bbox, bg_rgb, ref_nb)
                        if bbox is None:
                            bbox, bg_rgb = _compute_locked_crop([snap])
                            ref_nb = _non_bg_count(snap.convert("RGB").crop(bbox), bg_rgb)
                        raw_frames.append(snap)
                        durations.append(hold_ms)

                bbox, bg_rgb = _compute_locked_crop(raw_frames)
                frames = [_crop_frame_locked(img, bbox, bg_rgb) for img in raw_frames]
                _save_webp(frames, durations, img_dir / "demo.webp", bg_rgb=bg_rgb)

            sim_log = privacy.redact_text(session.log())
            if sim_log:
                (folder / "simulation.log").write_text(sim_log, encoding="utf-8")
                if "Error " in sim_log or "FATAL" in sim_log:
                    raise RuntimeError(f"[{cid}] PROSPICE simulation error:\n{sim_log}")
            try:
                session.export_netlist(folder / f"{pdsprj.stem}.sdf")
            except Exception as exc:
                print(f"  note: netlist skipped ({exc})", flush=True)
            session.save()
            if keep_open:
                session.run()
                detach = True
                print(
                    f"[{cid}] Proteus 9.1 left open & running for hands-on tweaking "
                    f"(PID {session.process.pid})",
                    flush=True,
                )
            break
        except win32.UiBlocked as exc:
            if session is not None:
                try:
                    session.close()
                except Exception:
                    pass
                session = None
            subprocess.run(
                ["taskkill", "/F", "/IM", "PDS.EXE"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                ["taskkill", "/F", "/IM", "PROSPICE.exe"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(2.5)
            if attempt == 2:
                raise
            print(f"  transient UiBlocked ({exc}); retrying {cid} (attempt 2/2)...", flush=True)
        finally:
            if session is not None and not detach:
                session.close()

    (folder / "circuit.json").write_text(
        json.dumps(spec["manifest"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    assert_zero_diagonals(pdsprj)
    print(f"[{cid}] DONE", flush=True)
