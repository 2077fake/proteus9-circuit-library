"""Batch 13: 7 Classic Missing Digital Logic ICs (dig-246 .. dig-252).

Covers high-demand TTL 74LS and CMOS 4000 ICs previously missing from the library:
  dig-246-74ls47-bcd-7seg   : 74LS47 BCD-to-7-segment decoder driving common-anode display
  dig-247-74ls93-mod16      : 74LS93 4-bit ripple binary counter (Mod-16 + 7SEG-BCD + probes)
  dig-248-74ls153-dual-mux  : 74LS153 dual 4-to-1 MUX implementing XOR + majority voter
  dig-249-74ls164-sipo      : 74LS164 8-bit serial-in parallel-out shift register (8 probes)
  dig-250-74ls165-piso      : 74LS165 8-bit parallel-in serial-out shift register
  dig-251-4017-decade-seq   : CMOS 4017 decade Johnson counter sequencer (10 probes)
  dig-252-4511-latch-7seg   : CMOS 4511 latched BCD-to-7-segment driving common-cathode display
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
from build_500_common import SafeBoard, clk, probe, sw, wire_ortho
from pds9_automatic_api.project.board import Board


def _tie_rail(sb: SafeBoard, ref: str, pin: str, is_vcc: bool, dy: float) -> None:
    pt = sb.tip(ref, pin)
    tx, ty = pt[0], pt[1] + dy
    term = sb.power((tx, ty), "VCC") if is_vcc else sb.ground((tx, ty))
    sb.link_to(ref, pin, term, points=[pt, (tx, ty)])


def build_74ls47(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS47 BCD-to-7-segment decoder driving common-anode display (active-low outputs)."""
    board, container = Board.on(project, blank=blank, template=master)
    sb = SafeBoard(board)
    sb.part("74LS47", "U1", "74LS47", at=(-200.0, 400.0), library="74LS",
            labels={"COMPONENT ID": (200.0, 220.0), "COMPONENT VALUE": (200.0, -1120.0)})
    _tie_rail(sb, "U1", "VCC", True, 200.0)
    _tie_rail(sb, "U1", "GND", False, -200.0)

    # Initial BCD = 0101 (5): A=1, B=0, C=1, D=0
    for idx, (pin, st) in enumerate((("A", "1"), ("B", "0"), ("C", "1"), ("D", "0"))):
        t = sb.tip("U1", pin)
        sw(sb, f"SW_{pin}", pin, st, (-1650.0, t[1]))
        sb.link((f"SW_{pin}", "Q0"), ("U1", pin))
    for pin, off_x in (("RBI", -300.0), ("LT", -180.0)):
        t = sb.tip("U1", pin)
        sb.link_to("U1", pin, sb.power((t[0] + off_x, t[1] - 180.0), "VCC"),
                   points=[t, (t[0] + off_x, t[1]), (t[0] + off_x, t[1] - 180.0)])

    # Common-anode 7-seg aligned with QA..QG
    sb.part("7SEG-COM-ANODE", "DS1", "BCD", at=(1800.0, 500.0), library="DISPLAY",
            labels={"COMPONENT ID": (200.0, 240.0)})
    com_t = sb.tip("DS1", "COM")
    sb.link_to("DS1", "COM", sb.power((com_t[0], com_t[1] + 220.0), "VCC"),
               points=[com_t, (com_t[0], com_t[1] + 220.0)])
    for seg in ("A", "B", "C", "D", "E", "F", "G"):
        sb.link(("U1", f"Q{seg}"), ("DS1", seg))

    sb.check()
    sb.sync()
    sb.save(container)
    return project


def build_74ls93(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS93 4-bit async binary ripple counter (QA->CKB, Mod-16 with probes + 7SEG-BCD)."""
    board, container = Board.on(project, blank=blank, template=master)
    sb = SafeBoard(board)
    sb.part("74LS93", "U1", "74LS93", at=(-400.0, 400.0), library="74LS",
            labels={"COMPONENT ID": (200.0, 220.0), "COMPONENT VALUE": (200.0, -1040.0)})
    _tie_rail(sb, "U1", "VCC", True, 200.0)
    _tie_rail(sb, "U1", "GND", False, -200.0)
    clk(sb, "CLK1", "3Hz", (-1500.0, 300.0))
    sb.link(("CLK1", "*"), ("U1", "CKA"))
    for pin, ox in (("R0(1)", -220.0), ("R0(2)", -340.0)):
        t = sb.tip("U1", pin)
        sb.link_to("U1", pin, sb.ground((t[0] + ox, t[1] - 180.0)),
                   points=[t, (t[0] + ox, t[1]), (t[0] + ox, t[1] - 180.0)])

    # Place 7SEG-BCD-GRN cleanly above probes; route QA->CKB over top of U1 (zero T-touches)
    ckb_t = sb.tip("U1", "CKB")
    sb.part("7SEG-BCD-GRN", "DS1", "HEX", at=(2150.0, 1200.0), library="DISPLAY",
            labels={"COMPONENT ID": (120.0, 220.0)})
    for idx, qname in enumerate(("QA", "QB", "QC", "QD")):
        qt = sb.tip("U1", qname)
        py = 300.0 - 100.0 * idx
        probe(sb, f"P_{qname}", qname, (1650.0, py))
        pt = sb.tip(f"P_{qname}", "D0")
        dt = sb.tip("DS1", f"D{idx}")
        col = 820.0 + 120.0 * idx
        top_y = 650.0 + 90.0 * idx
        if qname == "QA":
            sb.node((col, qt[1]),
                    [[qt, (col, qt[1])],
                     [ckb_t, (-1050.0, ckb_t[1]), (-1050.0, 1100.0), (740.0, 1100.0), (740.0, 300.0), (col, qt[1])],
                     [pt, (col, qt[1])],
                     [dt, (dt[0], top_y), (col, top_y), (col, qt[1])]],
                    [("U1", "QA"), ("U1", "CKB"), (f"P_{qname}", "D0"), ("DS1", f"D{idx}")])
        else:
            sb.node((col, qt[1]),
                    [[qt, (col, qt[1])],
                     [pt, (col, qt[1])],
                     [dt, (dt[0], top_y), (col, top_y), (col, qt[1])]],
                    [("U1", qname), (f"P_{qname}", "D0"), ("DS1", f"D{idx}")])

    sb.check()
    sb.sync()
    sb.save(container)
    return project


def build_74ls153(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS153 dual 4-to-1 MUX: 1Y = A XOR B (0,1,1,0), 2Y = A AND B (0,0,0,1)."""
    board, container = Board.on(project, blank=blank, template=master)
    sb = SafeBoard(board)
    sb.part("74LS153", "U1", "74LS153", at=(0.0, 900.0), library="74LS",
            labels={"COMPONENT ID": (120.0, 220.0), "COMPONENT VALUE": (120.0, -1820.0)})
    _tie_rail(sb, "U1", "VCC", True, 200.0)
    _tie_rail(sb, "U1", "GND", False, -200.0)

    # 1Y = XOR: 1X0=0, 1X1=1, 1X2=1, 1X3=0
    # 2Y = AND: 2X0=0, 2X1=0, 2X2=0, 2X3=1
    for pin, is_vcc in (("1X0", False), ("1X1", True), ("1X2", True), ("1X3", False),
                        ("2X0", False), ("2X1", False), ("2X2", False), ("2X3", True),
                        ("1E", False), ("2E", False)):
        t = sb.tip("U1", pin)
        if is_vcc:
            sb.link_to("U1", pin, sb.power((t[0] - 250.0, t[1]), "VCC"), points=[t, (t[0] - 250.0, t[1])])
        else:
            sb.link_to("U1", pin, sb.ground((t[0] - 250.0, t[1] - 60.0)), points=[t, (t[0] - 250.0, t[1]), (t[0] - 250.0, t[1] - 60.0)])

    sw(sb, "SW_A", "A", "1", (-1500.0, -200.0))
    sw(sb, "SW_B", "B", "0", (-1500.0, -500.0))
    wire_ortho(sb, ("SW_A", "Q0"), ("U1", "A"), -850.0)
    wire_ortho(sb, ("SW_B", "Q0"), ("U1", "B"), -700.0)

    probe(sb, "P_XOR", "XOR", (1450.0, 800.0))
    probe(sb, "P_AND", "AND", (1450.0, 300.0))
    sb.link(("U1", "1Y"), ("P_XOR", "D0"))
    sb.link(("U1", "2Y"), ("P_AND", "D0"))

    sb.check()
    sb.sync()
    sb.save(container)
    return project


def build_74ls164(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS164 8-bit serial-in parallel-out shift register (8 logic probes)."""
    board, container = Board.on(project, blank=blank, template=master)
    sb = SafeBoard(board)
    sb.part("74LS164", "U1", "74LS164", at=(-300.0, 600.0), library="74LS",
            labels={"COMPONENT ID": (120.0, 220.0), "COMPONENT VALUE": (120.0, -1220.0)})
    _tie_rail(sb, "U1", "VCC", True, 200.0)
    _tie_rail(sb, "U1", "GND", False, -200.0)

    sw(sb, "SW_D", "DATA", "1", (-1650.0, 500.0))
    clk(sb, "CLK1", "2Hz", (-1650.0, 0.0))
    mr_t = sb.tip("U1", "MR")
    sb.link_to("U1", "MR", sb.power((mr_t[0] - 250.0, mr_t[1] - 120.0), "VCC"),
               points=[mr_t, (mr_t[0] - 250.0, mr_t[1]), (mr_t[0] - 250.0, mr_t[1] - 120.0)])
    # A and B tied together to SW_D
    sb.node((-900.0, 500.0),
            [[sb.tip("SW_D", "Q0"), (-900.0, 500.0)],
             [sb.tip("U1", "A"), (-900.0, 500.0)],
             [sb.tip("U1", "B"), (-900.0, 400.0), (-900.0, 500.0)]],
            [("SW_D", "Q0"), ("U1", "A"), ("U1", "B")])
    sb.link(("CLK1", "*"), ("U1", "CLK"))

    for idx in range(8):
        qt = sb.tip("U1", f"Q{idx}")
        px = 1350.0 + (idx % 2) * 550.0
        probe(sb, f"P_Q{idx}", f"Q{idx}", (px, qt[1]))
        sb.link(("U1", f"Q{idx}"), (f"P_Q{idx}", "D0"))

    sb.check()
    sb.sync()
    sb.save(container)
    return project


def build_74ls165(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS165 8-bit parallel-in serial-out shift register (preset 10101100)."""
    board, container = Board.on(project, blank=blank, template=master)
    sb = SafeBoard(board)
    sb.part("74LS165", "U1", "74LS165", at=(-200.0, 900.0), library="74LS",
            labels={"COMPONENT ID": (120.0, 220.0), "COMPONENT VALUE": (120.0, -1720.0)})
    _tie_rail(sb, "U1", "VCC", True, 200.0)
    _tie_rail(sb, "U1", "GND", False, -200.0)

    # Preset D7..D0 = 10101100
    preset = {"D0": 0, "D1": 0, "D2": 1, "D3": 1, "D4": 0, "D5": 1, "D6": 0, "D7": 1}
    for pin, val in preset.items():
        t = sb.tip("U1", pin)
        if val:
            sb.link_to("U1", pin, sb.power((t[0] - 260.0, t[1]), "VCC"), points=[t, (t[0] - 260.0, t[1])])
        else:
            sb.link_to("U1", pin, sb.ground((t[0] - 260.0, t[1] - 40.0)), points=[t, (t[0] - 260.0, t[1]), (t[0] - 260.0, t[1] - 40.0)])

    si_t = sb.tip("U1", "SI")
    sb.link_to("U1", "SI", sb.ground((si_t[0] - 260.0, si_t[1] + 60.0)), points=[si_t, (si_t[0] - 260.0, si_t[1]), (si_t[0] - 260.0, si_t[1] + 60.0)])
    inh_t = sb.tip("U1", "INH")
    sb.link_to("U1", "INH", sb.ground((inh_t[0] - 260.0, inh_t[1] - 40.0)), points=[inh_t, (inh_t[0] - 260.0, inh_t[1]), (inh_t[0] - 260.0, inh_t[1] - 40.0)])

    clk(sb, "CLK1", "2Hz", (-1500.0, -200.0))
    sw(sb, "SW_LD", "SH/LD", "0", (-1500.0, -500.0))
    sb.link(("CLK1", "*"), ("U1", "CLK"))
    wire_ortho(sb, ("SW_LD", "Q0"), ("U1", "SH/$LD$"), -750.0)

    probe(sb, "P_SO", "SO", (1450.0, 0.0))
    probe(sb, "P_QHN", "QH'", (1450.0, -300.0))
    sb.link(("U1", "SO"), ("P_SO", "D0"))
    sb.link(("U1", "$QH$"), ("P_QHN", "D0"))

    sb.check()
    sb.sync()
    sb.save(container)
    return project


def build_4017(project: Path, *, blank: Path, master: Path) -> Path:
    """CMOS 4017 decade Johnson counter sequencer (Q0..Q9 logic probes)."""
    board, container = Board.on(project, blank=blank, template=master)
    sb = SafeBoard(board)
    sb.part("4017", "U1", "4017", at=(-300.0, 900.0), library="CMOS",
            labels={"COMPONENT ID": (120.0, 220.0), "COMPONENT VALUE": (120.0, -1620.0)})
    _tie_rail(sb, "U1", "VDD", True, 200.0)
    _tie_rail(sb, "U1", "VSS", False, -200.0)

    clk(sb, "CLK1", "3Hz", (-1600.0, 800.0))
    sb.link(("CLK1", "*"), ("U1", "CLK"))
    e_t = sb.tip("U1", "E")
    sb.link_to("U1", "E", sb.ground((e_t[0] - 250.0, e_t[1] - 120.0)), points=[e_t, (e_t[0] - 250.0, e_t[1]), (e_t[0] - 250.0, e_t[1] - 120.0)])
    sw(sb, "SW_MR", "MR", "0", (-1600.0, -300.0))
    sb.link(("SW_MR", "Q0"), ("U1", "MR"))

    for idx in range(10):
        qt = sb.tip("U1", f"Q{idx}")
        px = 1350.0 + (idx % 2) * 550.0
        probe(sb, f"P_Q{idx}", f"Q{idx}", (px, qt[1]))
        sb.link(("U1", f"Q{idx}"), (f"P_Q{idx}", "D0"))

    sb.check()
    sb.sync()
    sb.save(container)
    return project


def build_4511(project: Path, *, blank: Path, master: Path) -> Path:
    """CMOS 4511 latched BCD-to-7-segment decoder driving common-cathode display."""
    board, container = Board.on(project, blank=blank, template=master)
    sb = SafeBoard(board)
    sb.part("4511", "U1", "4511", at=(-200.0, 400.0), library="CMOS",
            labels={"COMPONENT ID": (200.0, 220.0), "COMPONENT VALUE": (200.0, -1220.0)})
    _tie_rail(sb, "U1", "VDD", True, 200.0)
    _tie_rail(sb, "U1", "VSS", False, -200.0)

    # Initial BCD = 0111 (7)
    for pin, st in (("A", "1"), ("B", "1"), ("C", "1"), ("D", "0")):
        t = sb.tip("U1", pin)
        sw(sb, f"SW_{pin}", pin, st, (-1650.0, t[1]))
        sb.link((f"SW_{pin}", "Q0"), ("U1", pin))
    for pin, ox in (("LT", -220.0), ("BI", -360.0)):
        t = sb.tip("U1", pin)
        sb.link_to("U1", pin, sb.power((t[0] + ox, t[1] + 100.0), "VCC"),
                   points=[t, (t[0] + ox, t[1]), (t[0] + ox, t[1] + 100.0)])
    le_t = sb.tip("U1", "LE/$STB$")
    sw(sb, "SW_LE", "LE", "0", (-1650.0, le_t[1]))
    sb.link(("SW_LE", "Q0"), ("U1", "LE/$STB$"))

    # Common-cathode 7-seg aligned with QA..QG
    sb.part("7SEG-COM-CATHODE", "DS1", "LATCH", at=(1800.0, 400.0), library="DISPLAY",
            labels={"COMPONENT ID": (200.0, 240.0)})
    com_t = sb.tip("DS1", "COM")
    sb.link_to("DS1", "COM", sb.ground((com_t[0], com_t[1] - 200.0)),
               points=[com_t, (com_t[0], com_t[1] - 200.0)])
    for seg in ("A", "B", "C", "D", "E", "F", "G"):
        sb.link(("U1", f"Q{seg}"), ("DS1", seg))

    sb.check()
    sb.sync()
    sb.save(container)
    return project


def _mk(cid, filename, builder, title, subtitle, diff, summary, comps, tags, usage, shot, anim):
    return {
        "id": cid,
        "filename": filename,
        "builder": builder,
        "sim_shots": [(shot, 0.35)],
        "anim": anim,
        "manifest": {
            "id": cid,
            "title": title,
            "subtitle": subtitle,
            "category": "digital-logic",
            "difficulty": diff,
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2027-01-03",
            "summary": summary,
            "highlights": [
                "补齐数电高频缺失芯片（74LS47/93/153/164/165、CMOS 4017/4511）",
                "SafeBoard 电气防短路检验 + 严格 90° 正交布线（0 斜线）",
            ],
            "components": comps,
            "tags": tags,
            "usageNote": usage,
            "images": [{"file": shot, "label": "实机仿真效果"}],
            "coverIndex": 0,
        },
    }


SPECS = [
    _mk(
        "dig-246-74ls47-bcd-7seg", "74ls47_bcd_7seg.pdsprj", build_74ls47,
        "74LS47 BCD-七段译码驱动共阳数码管", "低有效段输出 · 4 位拨码开关直驱", "入门",
        "74LS47 将 4 位 8421 BCD 码（D~A）译码为低有效的 a~g 七段信号，直接驱动共阳极数码管 7SEG-COM-ANODE，初始输入 0101 显示数字 5。",
        ["74LS47", "7SEG-COM-ANODE", "LOGICSTATE ×4"],
        ["74LS47", "译码器", "共阳数码管", "BCD"],
        "点击左侧 A/B/C/D 开关组合 0000~1001，右侧共阳数码管实时显示 0~9。",
        "01-74LS47共阳译码.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-1650.0, 200.0), 0.2, 650), ((-1650.0, 300.0), 0.2, 650), ((-1650.0, 0.0), 0.2, 650)]},
    ),
    _mk(
        "dig-247-74ls93-mod16", "74ls93_mod16.pdsprj", build_74ls93,
        "74LS93 四位异步二进制计数器（Mod-16）", "QA→CKB 外接级联 · 探针与十六进制数码管双显", "入门",
        "74LS93 内部包含 ÷2 与 ÷8 两级异步计数器，将 QA 外接 CKB 后构成完整 16 进制（0~F）纹波计数器，由 4 个探针与 BCD 数码管同步显示。",
        ["74LS93", "7SEG-BCD-GRN", "LOGICPROBE ×4", "DCLOCK"],
        ["74LS93", "计数器", "异步计数", "Mod-16"],
        "运行后自动按 0→1→…→F→0 循环计数。",
        "01-74LS93十六进制.png",
        {"mode": "series", "steps": [0.0, 0.35, 0.35, 0.35, 0.35, 0.35], "frame_ms": 380},
    ),
    _mk(
        "dig-248-74ls153-dual-mux", "74ls153_dual_mux.pdsprj", build_74ls153,
        "74LS153 双 4 选 1 数据选择器", "单片并行实现异或门 (1Y) 与与门 (2Y)", "入门",
        "利用 74LS153 的两路独立 4 选 1 选择器共享地址 A/B，1X 配置为 0110 实现异或（1Y = A⊕B），2X 配置为 0001 实现与运算（2Y = A·B）。",
        ["74LS153", "LOGICSTATE ×2", "LOGICPROBE ×2"],
        ["74LS153", "数据选择器", "MUX", "组合逻辑"],
        "拨动 A、B 开关遍历 00/01/10/11，同步核对 XOR 与 AND 两路输出。",
        "01-74LS153双选择器.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-1500.0, -500.0), 0.2, 650), ((-1500.0, -200.0), 0.2, 650), ((-1500.0, -500.0), 0.2, 650)]},
    ),
    _mk(
        "dig-249-74ls164-sipo", "74ls164_sipo.pdsprj", build_74ls164,
        "74LS164 8 位串入并出移位寄存器", "单线串行输入 · 8 路并行流水探针", "中级",
        "74LS164 的 A/B 数据端并接输入开关 DATA，每个时钟上升沿将串行位压入 Q0 并依次向 Q7 移位，直观展示串行转并行与移位延迟。",
        ["74LS164", "LOGICSTATE", "LOGICPROBE ×8", "DCLOCK"],
        ["74LS164", "移位寄存器", "SIPO", "串转并"],
        "运行后切换 DATA 开关的 0/1，观察比特序列沿 Q0→Q7 依次流动。",
        "01-74LS164串入并出.png",
        {"mode": "series", "steps": [0.0, 0.45, 0.45, 0.45, 0.45], "frame_ms": 400},
    ),
    _mk(
        "dig-250-74ls165-piso", "74ls165_piso.pdsprj", build_74ls165,
        "74LS165 8 位并入串出移位寄存器", "预设并行字节 10101100 · SH/LD 切换移位输出", "中级",
        "74LS165 并行输入端预置 10101100₂：SH/LD=0 时异步装入并行数据，拨至 1 后每个时钟沿从 SO（QH）与反相端 QH' 逐位串行移出。",
        ["74LS165", "LOGICSTATE", "LOGICPROBE ×2", "DCLOCK"],
        ["74LS165", "移位寄存器", "PISO", "并转串"],
        "先保持 SH/LD=0 完成置数，再点击切换为 1 观察串行位依次移出。",
        "01-74LS165并入串出.png",
        {"mode": "interactive", "actions": [(None, 0.25, 650), ((-1500.0, -500.0), 0.5, 650), ((-1500.0, -500.0), 0.5, 650), ((-1500.0, -500.0), 0.5, 650)]},
    ),
    _mk(
        "dig-251-4017-decade-seq", "cd4017_decade_seq.pdsprj", build_4017,
        "CMOS 4017 十进制约翰逊计数流水灯", "Q0~Q9 独热顺序译码 · 经典节拍分配器", "入门",
        "CMOS 4017 内含 5 级扭环计数器与十进制译码器，每个时钟上升沿仅有一路输出（Q0→Q1→…→Q9）为高电平，循环实现 10 拍流水分配。",
        ["4017", "LOGICPROBE ×10", "LOGICSTATE", "DCLOCK"],
        ["4017", "CD4017", "CMOS", "流水灯", "计数器"],
        "运行后可见 Q0~Q9 依次轮流变高；把 MR 拨至 1 可立即异步复位到 Q0。",
        "01-4017十进制流水.png",
        {"mode": "series", "steps": [0.0, 0.35, 0.35, 0.35, 0.35, 0.35], "frame_ms": 380},
    ),
    _mk(
        "dig-252-4511-latch-7seg", "cd4511_latch_7seg.pdsprj", build_4511,
        "CMOS 4511 锁存 BCD-七段共阴译码", "LE 锁存保持演示 · 驱动共阴数码管", "中级",
        "CMOS 4511 集成了 4 位锁存器与高有效 BCD-七段译码驱动器，直接驱动共阴数码管 7SEG-COM-CATHODE；当 LE=0 时随输入更新，LE=1 时锁存当前显示值。",
        ["4511", "7SEG-COM-CATHODE", "LOGICSTATE ×5"],
        ["4511", "CD4511", "CMOS", "锁存", "共阴数码管"],
        "先将 LE 置 1 锁存当前数字 7，再随意改 A/B/C/D 开关可见数码管保持不变。",
        "01-4511锁存译码.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-1650.0, -400.0), 0.2, 650), ((-1650.0, 300.0), 0.2, 650), ((-1650.0, -400.0), 0.2, 650)]},
    ),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build batch13 digital IC circuits")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()
    master = cr.ensure_master()
    chosen = [s for s in SPECS if not args.ids or s["id"] in args.ids]
    for spec in chosen:
        cr.run_spec(spec, master=master, dry_run=args.dry_run, skip_existing=not args.force)


if __name__ == "__main__":
    main()
