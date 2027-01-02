"""Redraw dig-01, dig-02, dig-03 with strict 90-degree orthogonal wiring and live-simulate in Proteus 9.1."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import privacy

ENGINE_ROOT = Path(
    os.environ.get("ATELIER51_ROOT", r"F:\相关项目\数字IC设计\keil-proteus-8051-lab")
)
sys.path.insert(0, str(ENGINE_ROOT))
sys.path.insert(0, str(ENGINE_ROOT / "scripts"))

import mc51_board
import mc51_run
from pds9_automatic_api import Session, win32
from pds9_automatic_api.project import ProjectContainer, Schematic
from pds9_automatic_api.project.board import Board

REPO_ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"
MASTER_DIR = Path(
    os.environ.get("MC51_MASTER_DIR", r"F:\相关项目\数字IC设计\单片机实验作业\_母版")
)
BLANK = MASTER_DIR / "空白工程.pdsprj"
DONOR = MASTER_DIR / "模板.pdsprj"
MASTER = MASTER_DIR / "母版.pdsprj"


def _ensure_master() -> Path:
    if not MASTER.is_file():
        mc51_board.make_master(MASTER, blank=BLANK, donor=DONOR)
    return MASTER


def _set_prop(props: str, key: str, value: str) -> str:
    return mc51_board.set_property(props, key, value)


def build_dig01_nand_to_xor(project: Path, *, blank: Path, master: Path) -> Path:
    """Four 74LS00 NAND gates forming an XOR gate (100% orthogonal diamond layout)."""
    board, container = Board.on(project, blank=blank, template=master)

    ls_dev = board.device("LOGICSTATE", library="ACTIVE")
    board.part(
        "LOGICSTATE", "SW_A", "A", at=(-2300.0, 600.0), library="ACTIVE",
        properties=_set_prop(ls_dev.properties, "STATE", "1"),
        labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )
    board.part(
        "LOGICSTATE", "SW_B", "B", at=(-2300.0, -600.0), library="ACTIVE",
        properties=_set_prop(ls_dev.properties, "STATE", "0"),
        labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )

    board.part("74LS00", "U1", "74LS00", at=(-900.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
    board.part("74LS00", "U2", "74LS00", at=(500.0, 500.0), library="74LS",
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
    board.part("74LS00", "U3", "74LS00", at=(500.0, -500.0), library="74LS",
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
    board.part("74LS00", "U4", "74LS00", at=(1800.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
    board.part("LOGICPROBE", "Y", "Y=A^B", at=(2650.0, 0.0), library="ACTIVE",
               labels={"COMPONENT ID": (60.0, 150.0), "COMPONENT VALUE": (40.0, -180.0)})

    # U2.Y -> U4.A, U3.Y -> U4.B, U4.Y -> Y (all orthogonal!)
    u2_y, u4_a = board.tip("U2", "Y"), board.tip("U4", "A")
    board.link(("U2", "Y"), ("U4", "A"), points=[u2_y, (1150.0, u2_y[1]), (1150.0, u4_a[1]), u4_a])
    u3_y, u4_b = board.tip("U3", "Y"), board.tip("U4", "B")
    board.link(("U3", "Y"), ("U4", "B"), points=[u3_y, (1150.0, u3_y[1]), (1150.0, u4_b[1]), u4_b])
    board.link(("U4", "Y"), ("Y", "D0"))

    # Node A: SW_A.Q0 -> U1.A & U2.A
    node_a = (-1700.0, 600.0)
    u1_a = board.tip("U1", "A")
    board.node(
        node_a,
        [
            [board.tip("SW_A", "Q0"), node_a],
            [board.tip("U2", "A"), node_a],
            [u1_a, (-1700.0, u1_a[1]), node_a],
        ],
        [("SW_A", "Q0"), ("U2", "A"), ("U1", "A")],
    )

    # Node B: SW_B.Q0 -> U1.B & U3.B
    node_b = (-1700.0, -600.0)
    u1_b = board.tip("U1", "B")
    board.node(
        node_b,
        [
            [board.tip("SW_B", "Q0"), node_b],
            [board.tip("U3", "B"), node_b],
            [u1_b, (-1700.0, u1_b[1]), node_b],
        ],
        [("SW_B", "Q0"), ("U3", "B"), ("U1", "B")],
    )

    # Node N1: U1.Y -> U2.B & U3.A
    node_n1 = (-200.0, 0.0)
    u2_b, u3_a = board.tip("U2", "B"), board.tip("U3", "A")
    board.node(
        node_n1,
        [
            [board.tip("U1", "Y"), node_n1],
            [u2_b, (-200.0, u2_b[1]), node_n1],
            [u3_a, (-200.0, u3_a[1]), node_n1],
        ],
        [("U1", "Y"), ("U2", "B"), ("U3", "A")],
    )

    board.sync()
    board.save(container)
    return project


def build_dig02_decoder_74ls138(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS138 + 74LS20 implementing Z = sum(m1, m4, m6, m7) with strict 90-degree bus."""
    board, container = Board.on(project, blank=blank, template=master)

    ls_dev = board.device("LOGICSTATE", library="ACTIVE")
    # Input A=1, B=0, C=0 -> m1 active (Y1=0 -> Z=1)
    board.part(
        "LOGICSTATE", "SW_A", "A", at=(-2100.0, 500.0), library="ACTIVE",
        properties=_set_prop(ls_dev.properties, "STATE", "1"),
        labels={"COMPONENT ID": (-140.0, 130.0), "COMPONENT VALUE": (-140.0, -170.0)},
    )
    board.part(
        "LOGICSTATE", "SW_B", "B", at=(-2100.0, 200.0), library="ACTIVE",
        properties=_set_prop(ls_dev.properties, "STATE", "0"),
        labels={"COMPONENT ID": (-140.0, 130.0), "COMPONENT VALUE": (-140.0, -170.0)},
    )
    board.part(
        "LOGICSTATE", "SW_C", "C", at=(-2100.0, -100.0), library="ACTIVE",
        properties=_set_prop(ls_dev.properties, "STATE", "0"),
        labels={"COMPONENT ID": (-140.0, 130.0), "COMPONENT VALUE": (-140.0, -170.0)},
    )

    board.part("74LS138", "U1", "74LS138", at=(-500.0, 600.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1020.0)})
    board.part("74LS20", "U2", "74LS20", at=(1300.0, 300.0), library="74LS",
               labels={"COMPONENT ID": (140.0, 100.0), "COMPONENT VALUE": (120.0, -560.0)})
    board.part("LOGICPROBE", "Z", "Z=m(1,4,6,7)", at=(2400.0, 100.0), library="ACTIVE",
               labels={"COMPONENT ID": (60.0, 140.0), "COMPONENT VALUE": (20.0, -180.0)})

    # Address lines A, B, C -> strictly orthogonal, zero crossings
    board.link(("SW_A", "Q0"), ("U1", "A"))
    swb, u1b = board.tip("SW_B", "Q0"), board.tip("U1", "B")
    board.link(("SW_B", "Q0"), ("U1", "B"), points=[swb, (-1450.0, swb[1]), (-1450.0, u1b[1]), u1b])
    swc, u1c = board.tip("SW_C", "Q0"), board.tip("U1", "C")
    board.link(("SW_C", "Q0"), ("U1", "C"), points=[swc, (-1250.0, swc[1]), (-1250.0, u1c[1]), u1c])

    # Enable pins: E1->VCC (cleanly below C at x=-950, y=0 -> VCC arrow top at y=100, clear of C@300!)
    # E2->GND, E3->GND stepped cleanly below
    e1, e2, e3 = board.tip("U1", "E1"), board.tip("U1", "E2"), board.tip("U1", "E3")
    board.link_to("U1", "E1", board.power((-950.0, 0.0), "VCC"), points=[e1, (-950.0, 0.0)])
    board.link_to("U1", "E2", board.ground((-1050.0, -450.0)),
                  points=[e2, (-1050.0, e2[1]), (-1050.0, -450.0)])
    board.link_to("U1", "E3", board.ground((-850.0, -450.0)),
                  points=[e3, (-850.0, e3[1]), (-850.0, -450.0)])

    # Four minterm outputs Y1, Y4, Y6, Y7 -> 74LS20 A, B, C, D (parallel orthogonal lanes!)
    mapping = (
        ("Y1", "A", 700.0),
        ("Y4", "B", 600.0),
        ("Y6", "C", 600.0),
        ("Y7", "D", 700.0),
    )
    for src_pin, dst_pin, turn_x in mapping:
        p0, p1 = board.tip("U1", src_pin), board.tip("U2", dst_pin)
        board.link(("U1", src_pin), ("U2", dst_pin), points=[p0, (turn_x, p0[1]), (turn_x, p1[1]), p1])

    board.link(("U2", "Y"), ("Z", "D0"))

    board.sync()
    board.save(container)
    return project


def build_dig03_counter_mod60(project: Path, *, blank: Path, master: Path) -> Path:
    """Two cascaded 74LS90 ICs forming a mod-60 BCD counter (00..59) with dual 7SEG-BCD."""
    board, container = Board.on(project, blank=blank, template=master)

    # Tens digit (mod-6) on LEFT, Ones digit (mod-10) on RIGHT so display reads left-to-right!
    board.part("7SEG-BCD", "DS1", "TENS", at=(-1350.0, 1450.0), library="DISPLAY",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (120.0, -1100.0)})
    board.part("7SEG-BCD", "DS2", "ONES", at=(1050.0, 1450.0), library="DISPLAY",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (120.0, -1100.0)})

    board.part("74LS90", "U2", "74LS90", at=(-1500.0, -400.0), library="74LS",
               labels={"COMPONENT ID": (200.0, 100.0), "COMPONENT VALUE": (160.0, -1040.0)})
    board.part("74LS90", "U1", "74LS90", at=(900.0, -400.0), library="74LS",
               labels={"COMPONENT ID": (200.0, 100.0), "COMPONENT VALUE": (160.0, -1040.0)})

    clk_dev = board.device("CLOCK", library="ACTIVE")
    board.part("CLOCK", "CLK1", "5Hz", at=(0.0, -500.0), library="ACTIVE",
               properties=_set_prop(clk_dev.properties, "CLOCK", "5Hz"),
               labels={"COMPONENT ID": (-60.0, 160.0), "COMPONENT VALUE": (-60.0, -160.0)})

    # Clock -> U1 (Ones) CKA straight horizontal
    board.link(("CLK1", "*"), ("U1", "CKA"))

    # U1 (Ones, mod-10): R0(1), R0(2), R9(1), R9(2) all to GND cleanly
    for idx, pin in enumerate(("R0(1)", "R0(2)", "R9(1)", "R9(2)")):
        pt = board.tip("U1", pin)
        x_drop = 550.0 - 80.0 * idx
        board.link_to("U1", pin, board.ground((x_drop, -1450.0)),
                      points=[pt, (x_drop, pt[1]), (x_drop, -1450.0)])

    # U2 (Tens, mod-6): R9(1), R9(2) to GND cleanly
    for idx, pin in enumerate(("R9(1)", "R9(2)")):
        pt = board.tip("U2", pin)
        x_drop = -1900.0 - 120.0 * idx
        board.link_to("U2", pin, board.ground((x_drop, -1450.0)),
                      points=[pt, (x_drop, pt[1]), (x_drop, -1450.0)])

    # U1 Q1, Q2 -> DS2 D1, D2 directly (orthogonal fan, zero crossings!)
    for q_pin, d_pin, turn_x in (("Q1", "D1", 2150.0), ("Q2", "D2", 2250.0)):
        p0, p1 = board.tip("U1", q_pin), board.tip("DS2", d_pin)
        board.link(("U1", q_pin), ("DS2", d_pin),
                   points=[p0, (turn_x, p0[1]), (turn_x, 150.0), (p1[0], 150.0), p1])

    # U2 Q3 -> DS1 D3 directly
    p0, p1 = board.tip("U2", "Q3"), board.tip("DS1", "D3")
    board.link(("U2", "Q3"), ("DS1", "D3"),
               points=[p0, (-200.0, p0[1]), (-200.0, 200.0), (p1[0], 200.0), p1])

    # Nodes (placed after all parts & direct links):
    # 1. U1.Q0 -> U1.CKB (8421 BCD) + DS2.D0
    n_u1q0 = (2050.0, -500.0)
    u1_ckb = board.tip("U1", "CKB")
    ds2_d0 = board.tip("DS2", "D0")
    board.node(
        n_u1q0,
        [
            [board.tip("U1", "Q0"), n_u1q0],
            [ds2_d0, (ds2_d0[0], 50.0), (2050.0, 50.0), n_u1q0],
            [u1_ckb, (600.0, u1_ckb[1]), (600.0, -100.0), (2050.0, -100.0), n_u1q0],
        ],
        [("U1", "Q0"), ("DS2", "D0"), ("U1", "CKB")],
    )

    # 2. U1.Q3 -> DS2.D3 + Carry to U2.CKA (routed cleanly underneath at y=-1750)
    n_u1q3 = (2350.0, -800.0)
    ds2_d3 = board.tip("DS2", "D3")
    u2_cka = board.tip("U2", "CKA")
    board.node(
        n_u1q3,
        [
            [board.tip("U1", "Q3"), n_u1q3],
            [ds2_d3, (ds2_d3[0], 250.0), (2350.0, 250.0), n_u1q3],
            [u2_cka, (-2300.0, u2_cka[1]), (-2300.0, -1750.0), (2350.0, -1750.0), n_u1q3],
        ],
        [("U1", "Q3"), ("DS2", "D3"), ("U2", "CKA")],
    )

    # 3. U2.Q0 -> U2.CKB (8421) + DS1.D0
    n_u2q0 = (-450.0, -500.0)
    u2_ckb = board.tip("U2", "CKB")
    ds1_d0 = board.tip("DS1", "D0")
    board.node(
        n_u2q0,
        [
            [board.tip("U2", "Q0"), n_u2q0],
            [ds1_d0, (ds1_d0[0], 50.0), (-450.0, 50.0), n_u2q0],
            [u2_ckb, (-1850.0, u2_ckb[1]), (-1850.0, -100.0), (-450.0, -100.0), n_u2q0],
        ],
        [("U2", "Q0"), ("DS1", "D0"), ("U2", "CKB")],
    )

    # 4. U2.Q1 -> DS1.D1 + U2.R0(1) (mod-6 feedback bit 1)
    n_u2q1 = (-350.0, -600.0)
    ds1_d1 = board.tip("DS1", "D1")
    u2_r01 = board.tip("U2", "R0(1)")
    board.node(
        n_u2q1,
        [
            [board.tip("U2", "Q1"), n_u2q1],
            [ds1_d1, (ds1_d1[0], 100.0), (-350.0, 100.0), n_u2q1],
            [u2_r01, (-2100.0, u2_r01[1]), (-2100.0, -1550.0), (-350.0, -1550.0), n_u2q1],
        ],
        [("U2", "Q1"), ("DS1", "D1"), ("U2", "R0(1)")],
    )

    # 5. U2.Q2 -> DS1.D2 + U2.R0(2) (mod-6 feedback bit 2 -> resets at 0110 = 6!)
    n_u2q2 = (-250.0, -700.0)
    ds1_d2 = board.tip("DS1", "D2")
    u2_r02 = board.tip("U2", "R0(2)")
    board.node(
        n_u2q2,
        [
            [board.tip("U2", "Q2"), n_u2q2],
            [ds1_d2, (ds1_d2[0], 150.0), (-250.0, 150.0), n_u2q2],
            [u2_r02, (-2200.0, u2_r02[1]), (-2200.0, -1650.0), (-250.0, -1650.0), n_u2q2],
        ],
        [("U2", "Q2"), ("DS1", "D2"), ("U2", "R0(2)")],
    )

    board.sync()
    board.save(container)
    return project


SPECS = {
    "dig-01-nand-to-xor": {
        "pdsprj": "nand_to_xor_74ls00.pdsprj",
        "sdf": "nand_to_xor_74ls00.sdf",
        "builder": build_dig01_nand_to_xor,
        "shots": [(0.5, "02-异或门仿真(A=1,B=0→Y=1).png")],
    },
    "dig-02-decoder-74ls138": {
        "pdsprj": "decoder_74ls138_func_z.pdsprj",
        "sdf": "decoder_74ls138_func_z.sdf",
        "builder": build_dig02_decoder_74ls138,
        "shots": [(0.5, "02-译码函数Z仿真(m1→Z=1).png")],
    },
    "dig-03-counter-mod60": {
        "pdsprj": "counter_mod60_74ls90.pdsprj",
        "sdf": "counter_mod60_74ls90.sdf",
        "builder": build_dig03_counter_mod60,
        "shots": [
            (2.2, "02-六十进制计数中-阶段1.png"),
            (5.4, "03-六十进制计数中-阶段2.png"),
        ],
    },
}


def run_one(key: str) -> None:
    spec = SPECS[key]
    folder = CIRCUITS_DIR / key
    shots = folder / "images"
    if shots.exists():
        for old in shots.glob("*.png"):
            old.unlink()
    shots.mkdir(parents=True, exist_ok=True)
    project = folder / spec["pdsprj"]

    master = _ensure_master()
    spec["builder"](project, blank=BLANK, master=master)
    mc51_run.normalise(project)

    session = Session(project)
    try:
        time.sleep(2.0)
        mc51_run.fit_view(session)
        time.sleep(0.4)
        session.capture(shots / "01-原理图.png", crop_top=win32.PROTEUS_TITLEBAR_PX)

        session.start()
        time.sleep(0.8)
        mc51_run.fit_view(session)
        for target_t, filename in spec["shots"]:
            reached = mc51_run.wait_sim(session, target_t, timeout=45.0)
            session.capture(shots / filename, crop_top=win32.PROTEUS_TITLEBAR_PX)
            print(f"[{key}] shot {filename} at sim {reached:.2f}s", flush=True)

        (folder / "simulation.log").write_text(privacy.redact_text(session.log()), encoding="utf-8")
        session.export_netlist(folder / spec["sdf"])
        session.save()
    finally:
        code = session.close()

    # Assert zero diagonal wires after Proteus 9.1 save!
    c = ProjectContainer(project)
    s = Schematic(c.members["ROOT.DSN"])
    diags = [
        w.points
        for w in s.wires()
        if any(abs(a[0] - b[0]) > 1 and abs(a[1] - b[1]) > 1 for a, b in zip(w.points, w.points[1:]))
    ]
    assert not diags, f"{key} still has diagonal wires: {diags}"
    print(f"[{key}] OK wires={len(s.wires())}, diagonal=0, exit={code}", flush=True)


if __name__ == "__main__":
    targets = sys.argv[1:] or list(SPECS)
    for k in targets:
        run_one(k)
