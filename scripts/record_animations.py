"""Record jitter-free live Proteus 9.1 simulation animations as animated WebP.

For each dynamic circuit, opens its .pdsprj in Proteus 9.1, fits the view, starts
PROSPICE simulation, optionally clicks interactive switches/buttons mid-run, captures
a sequence of frames, strips Proteus UI chrome using ONE locked circuit bounding box
(zero frame-to-frame jitter!), and writes ``circuits/<id>/images/demo.webp``.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ENGINE_ROOT = Path(
    os.environ.get("ATELIER51_ROOT", r"F:\相关项目\数字IC设计\keil-proteus-8051-lab")
)
sys.path.insert(0, str(ENGINE_ROOT))
sys.path.insert(0, str(ENGINE_ROOT / "scripts"))

import mc51_run
from pds9_automatic_api import Session
from pds9_automatic_api.canvas import detect_frame

REPO_ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"

ANIM_SIZE = (960, 600)  # Exact 16:10, crisp and lightweight for GitHub Pages
TARGET_ASPECT = ANIM_SIZE[0] / ANIM_SIZE[1]


def _compute_locked_crop(
    raw_frames: list[Image.Image],
) -> tuple[tuple[int, int, int, int], tuple[int, int, int]]:
    """Compute a single stable sheet-interior tight bounding box + background RGB.

    Intersects the first and last frames' foreground masks (when multiple frames exist)
    so transient hover tooltips or cursor pixels can never stretch the crop box.
    """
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


def _non_bg_count(frame: Image.Image, bg_rgb: tuple[int, int, int]) -> int:
    arr = np.asarray(frame.convert("RGB"), dtype=np.int16)
    bg = np.array(bg_rgb, dtype=np.int16)
    return int((np.abs(arr - bg).max(axis=2) > 16).sum())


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
        if ref == 0 or cnt < int(ref * 0.75) or cnt > int(ref * 1.35):
            raise RuntimeError(
                f"Frame {idx} failed visual integrity check (non_bg={cnt}, ref={ref}); "
                "aborting to avoid saving a blank or panned frame."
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


def _snapshot_stable(
    session: Session,
    bbox: tuple[int, int, int, int] | None = None,
    bg_rgb: tuple[int, int, int] | None = None,
    ref_non_bg: int | None = None,
) -> Image.Image:
    """Capture a window snapshot, retrying briefly if Proteus is mid-repaint."""
    last = session.window.snapshot()
    if bbox is None or bg_rgb is None or ref_non_bg is None:
        return last
    for _ in range(5):
        cropped = last.convert("RGB").crop(bbox)
        cnt = _non_bg_count(cropped, bg_rgb)
        if cnt >= int(ref_non_bg * 0.75):
            return last
        time.sleep(0.25)
        last = session.window.snapshot()
    return last


def _record_time_series(
    session: Session,
    *,
    sim_steps: list[float],
    frame_ms: int,
) -> tuple[list[Image.Image], list[int], tuple[int, int, int]]:
    raw_frames: list[Image.Image] = []
    bbox: tuple[int, int, int, int] | None = None
    bg_rgb: tuple[int, int, int] | None = None
    ref_non_bg: int | None = None
    for delta in sim_steps:
        if delta > 0:
            now = mc51_run.sim_now(session)
            mc51_run.wait_sim(session, now + delta, timeout=30.0)
        snap = _snapshot_stable(session, bbox, bg_rgb, ref_non_bg)
        if bbox is None:
            bbox, bg_rgb = _compute_locked_crop([snap])
            ref_non_bg = _non_bg_count(snap.convert("RGB").crop(bbox), bg_rgb)
        raw_frames.append(snap)
    bbox, bg_rgb = _compute_locked_crop(raw_frames)
    frames = [_crop_frame_locked(img, bbox, bg_rgb) for img in raw_frames]
    return frames, [frame_ms] * len(frames), bg_rgb


def _record_interactive(
    session: Session,
    *,
    actions: list[tuple[tuple[float, float] | None, float, int]],
) -> tuple[list[Image.Image], list[int], tuple[int, int, int]]:
    """Execute a sequence of (design_click_or_None, settle_sim_s, display_ms)."""
    page = mc51_run.page_map(session)
    raw_frames: list[Image.Image] = []
    durations: list[int] = []
    bbox: tuple[int, int, int, int] | None = None
    bg_rgb: tuple[int, int, int] | None = None
    ref_non_bg: int | None = None
    for click_pt, settle_s, hold_ms in actions:
        if click_pt is not None:
            px, py = page.to_pixel(*click_pt)
            session.window.click(px, py, hold=0.18)
            time.sleep(0.15)
        if settle_s > 0:
            now = mc51_run.sim_now(session)
            mc51_run.wait_sim(session, now + settle_s, timeout=30.0)
        snap = _snapshot_stable(session, bbox, bg_rgb, ref_non_bg)
        if bbox is None:
            bbox, bg_rgb = _compute_locked_crop([snap])
            ref_non_bg = _non_bg_count(snap.convert("RGB").crop(bbox), bg_rgb)
        raw_frames.append(snap)
        durations.append(hold_ms)
    bbox, bg_rgb = _compute_locked_crop(raw_frames)
    frames = [_crop_frame_locked(img, bbox, bg_rgb) for img in raw_frames]
    return frames, durations, bg_rgb


# Per-circuit recording recipes
RECIPES: dict[str, dict] = {
    "ana-01-ne555-astable": {
        "mode": "series",
        # ~1.38 Hz -> period ~0.72s; capture 14 frames spaced by 0.14s (~2.7 full blinks!)
        "steps": [0.0] + [0.14] * 13,
        "frame_ms": 180,
    },
    "dig-01-nand-to-xor": {
        "mode": "interactive",
        # Traverse full truth table: (1,0)->1, click B -> (1,1)->0, click A -> (0,1)->1, click B -> (0,0)->0
        "actions": [
            (None, 0.25, 1100),
            ((-2300.0, -600.0), 0.35, 1100),
            ((-2300.0, 600.0), 0.35, 1100),
            ((-2300.0, -600.0), 0.35, 1100),
        ],
    },
    "dig-02-decoder-74ls138": {
        "mode": "interactive",
        # Sweep minterms: m1(001->Z=1), m0(000->Z=0), m4(100->Z=1), m6(110->Z=1), m7(111->Z=1), m3(011->Z=0)
        "actions": [
            (None, 0.25, 1000),
            ((-2100.0, 500.0), 0.30, 1000),   # A: 1->0 => 000 (m0, Z=0)
            ((-2100.0, -100.0), 0.30, 1000),  # C: 0->1 => 100 (m4, Z=1)
            ((-2100.0, 200.0), 0.30, 1000),   # B: 0->1 => 110 (m6, Z=1)
            ((-2100.0, 500.0), 0.30, 1000),   # A: 0->1 => 111 (m7, Z=1)
            ((-2100.0, -100.0), 0.30, 1000),  # C: 1->0 => 011 (m3, Z=0)
        ],
    },
    "dig-03-counter-mod60": {
        "mode": "series",
        # 5Hz clock -> 0.2s per count; 18 frames @ 0.20s shows smooth counting + tens carry!
        "steps": [0.0] + [0.20] * 17,
        "frame_ms": 220,
    },
    "ifc-01-l293d-dc-motor": {
        "mode": "interactive",
        # Forward spin (3 frames) -> flip SW1+SW2 to reverse (4 frames)
        "actions": [
            (None, 0.20, 320),
            (None, 0.25, 320),
            (None, 0.25, 320),
            ((-1500.0, 350.0), 0.25, 380),    # SW1 toggle -> brake/stop
            ((-1500.0, -350.0), 0.35, 380),   # SW2 toggle -> reverse spin!
            (None, 0.35, 380),
            (None, 0.35, 380),
            (None, 0.35, 380),
        ],
    },
    "mcu-01-traffic-light": {
        "mode": "series",
        # Full cycle ~14s: sample every 0.85s across 16 frames to show Green->Yellow->Red->Green!
        "steps": [0.0] + [0.85] * 15,
        "frame_ms": 420,
    },
    "mcu-02-lcd1602": {
        "mode": "interactive",
        # Show Page 1 -> click K1 -> Show Page 2 -> click K1 -> Back to Page 1
        "actions": [
            (None, 0.30, 1500),
            ((2400.0, -2100.0), 0.60, 1500),
            ((2400.0, -2100.0), 0.60, 1200),
        ],
    },
    "mcu-03-shift4094": {
        "mode": "series",
        # Pattern changes every ~0.2s; capture 16 frames @ 0.22s showing alternating + converge + chase
        "steps": [0.0] + [0.22] * 15,
        "frame_ms": 220,
    },
    "mcu-04-stepper-motor": {
        "mode": "series",
        # Half-step every ~0.15s; capture 16 frames @ 0.16s showing smooth continuous rotor rotation + LEDs
        "steps": [0.0] + [0.16] * 15,
        "frame_ms": 180,
    },
    # ---- Batch #2: University Exam Classics ----
    "dig-05-counter-74ls161-mod12": {
        "mode": "series",
        # 4Hz clock -> 0.25s per state; 14 frames @ 0.25s shows complete 0..b -> 0 synchronous Mod-12 loop!
        "steps": [0.0] + [0.25] * 13,
        "frame_ms": 260,
    },
    "dig-06-johnson-74ls194": {
        "mode": "series",
        # 3Hz clock -> 0.333s per state; 10 frames @ 0.34s shows full 8-state Johnson wave fill & empty!
        "steps": [0.0] + [0.34] * 9,
        "frame_ms": 280,
    },
    "dig-07-mux-74ls151-majority": {
        "mode": "interactive",
        # Toggle A, B, C across 6 vote combinations: 110(PASS) -> 100(FAIL) -> 000(FAIL) -> 001(FAIL) -> 011(PASS) -> 111(PASS)
        "actions": [
            (None, 0.25, 950),
            ((-1700.0, -900.0), 0.30, 950),    # B: 1->0 => 100 (FAIL)
            ((-1700.0, -600.0), 0.30, 950),    # A: 1->0 => 000 (FAIL)
            ((-1700.0, -1200.0), 0.30, 950),   # C: 0->1 => 001 (FAIL)
            ((-1700.0, -900.0), 0.30, 950),    # B: 0->1 => 011 (PASS!)
            ((-1700.0, -600.0), 0.30, 950),    # A: 0->1 => 111 (PASS!)
        ],
    },
    "ana-03-555-monostable": {
        "mode": "interactive",
        # Standby (0V, LED off) -> click TRIG K1(-1700,-750) -> LED ON (+5V) during 1.1s pulse -> auto-reset back to 0V!
        "actions": [
            (None, 0.25, 900),
            ((-1700.0, -750.0), 0.15, 450),
            (None, 0.35, 450),
            (None, 0.35, 450),
            (None, 0.45, 900),
        ],
    },
    "pwr-02-bridge-rectifier": {
        "mode": "interactive",
        # Filtered steady +15.2V -> click SW1(550,200) to disconnect 470uF cap -> unfiltered pulsing -> reconnect!
        "actions": [
            (None, 0.35, 900),
            ((550.0, 200.0), 0.30, 500),
            (None, 0.08, 450),
            (None, 0.08, 450),
            ((550.0, 200.0), 0.35, 900),
        ],
    },
    "mcu-07-pwm-motor": {
        "mode": "interactive",
        # Gear 1 (30% PWM, D1 green) -> click K1 -> Gear 2 (60% PWM, D2 yellow) -> click K1 -> Gear 3 (100%, D3 red)!
        "actions": [
            (None, 0.40, 420),
            (None, 0.35, 420),
            ((1850.0, -2400.0), 0.45, 420),    # Click K1 -> Gear 2
            (None, 0.40, 420),
            (None, 0.40, 420),
            ((1850.0, -2400.0), 0.45, 420),    # Click K1 -> Gear 3
            (None, 0.40, 420),
            (None, 0.40, 420),
        ],
    },
}


def record_one(cid: str) -> None:
    recipe = RECIPES[cid]
    folder = CIRCUITS_DIR / cid
    pdsprj = sorted(folder.glob("*.pdsprj"))[0]
    print(f"[{cid}] recording from {pdsprj.name}...", flush=True)

    session = Session(pdsprj)
    try:
        time.sleep(1.5)
        session.start()
        time.sleep(0.8)
        mc51_run.fit_view(session)
        time.sleep(0.3)

        if recipe["mode"] == "series":
            frames, durations, bg_rgb = _record_time_series(
                session, sim_steps=recipe["steps"], frame_ms=recipe["frame_ms"]
            )
        else:
            frames, durations, bg_rgb = _record_interactive(session, actions=recipe["actions"])

        _save_webp(frames, durations, folder / "images" / "demo.webp", bg_rgb=bg_rgb)
    finally:
        session.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record live Proteus 9.1 WebP animations.")
    parser.add_argument("targets", nargs="*", help="Circuit IDs to record (default: all)")
    args = parser.parse_args(argv)
    targets = args.targets or list(RECIPES)
    for cid in targets:
        record_one(cid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
