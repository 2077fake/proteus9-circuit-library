"""Batch 10 motor-interface expansion: ifc-21..ifc-45 (25 new interface circuits).

12 NPN/Darlington low-side switch variants, 4 relay driver variants, 5 optocoupler
isolation variants and 4 L293D H-bridge direction/enable sequences — all built with
the real-machine verified factories and interactive LOGICSTATE animations.
"""
from __future__ import annotations

import argparse

from pathlib import Path

from pds9_automatic_api.project.board import Board

from build_exp_digital import _sw
from build_exp_interface import _bjt_lowside, _bjt_relay, _opto_iso, _vm_to_gnd
from build_500_common import mk_spec


def _make_l293d_init(en0: str, in1_0: str, in2_0: str):
    """L293D H-bridge topology (ifc-20 geometry) with distinct initial logic states."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("L293D", "U1", "L293D", at=(-600.0, 200.0), library="ANALOG",
                   labels={"COMPONENT ID": (500.0, 220.0), "COMPONENT VALUE": (500.0, -960.0)})
        vss, vs, gnd = board.tip("U1", "VSS"), board.tip("U1", "VS"), board.tip("U1", "GND")
        board.link_to("U1", "VSS", board.power((vss[0], vss[1] + 250.0), "VCC"), points=[vss, (vss[0], vss[1] + 250.0)])
        board.link_to("U1", "GND", board.ground((gnd[0], gnd[1] - 250.0)), points=[gnd, (gnd[0], gnd[1] - 250.0)])
        board.part("CELL", "B1", "12V", at=(1000.0, 900.0), library="DEVICE",
                   labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
        bp = board.tip("B1", "+")
        board.link(("B1", "+"), ("U1", "VS"), points=[bp, (bp[0], 1100.0), (vs[0], 1100.0), vs])
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 200.0)), points=[bm, (bm[0], bm[1] - 200.0)])
        _sw(board, "SW_EN", "EN1", en0, (-1750.0, -350.0))
        _sw(board, "SW_IN1", "IN1", in1_0, (-1750.0, 350.0))
        _sw(board, "SW_IN2", "IN2", in2_0, (-1750.0, 0.0))
        for sref, pin, col in (("SW_IN1", "IN1", -1150.0), ("SW_IN2", "IN2", -1000.0), ("SW_EN", "EN1", -1150.0)):
            p0, p1 = board.tip(sref, "Q0"), board.tip("U1", pin)
            board.link((sref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])
        board.part("MOTOR-DC", "M1", "12V DC MOTOR", at=(2100.0, 150.0), library="MOTORS",
                   labels={"COMPONENT ID": (-80.0, 320.0), "COMPONENT VALUE": (-220.0, -340.0)})
        o1, o2 = board.tip("U1", "OUT1"), board.tip("U1", "OUT2")
        mp, mm = board.tip("M1", "+"), board.tip("M1", "-")
        board.link(("U1", "OUT1"), ("M1", "+"), points=[o1, (1400.0, o1[1]), (1400.0, mp[1]), mp])
        board.link(("U1", "OUT2"), ("M1", "-"), points=[o2, (1400.0, o2[1]), (1400.0, -350.0), (2600.0, -350.0), (2600.0, mm[1]), mm])
        board.sync(); board.save(container); return project
    return builder


def _build_specs() -> list[dict]:
    cat = "motor-interface"
    specs: list[dict] = []
    n = 20

    def next_id(slug):
        nonlocal n
        n += 1
        return f"ifc-{n:02d}-{slug}", f"{slug}.pdsprj"

    anim_sw = {"mode": "interactive", "actions": [(None, 0.25, 950), ((-2100.0, -550.0), 0.30, 950), ((-2100.0, -550.0), 0.30, 950)]}
    anim_m_sw = {"mode": "interactive", "actions": [(None, 0.35, 380), (None, 0.35, 380), ((-2100.0, -550.0), 0.35, 420), (None, 0.4, 420), ((-2100.0, -550.0), 0.35, 420), (None, 0.4, 420)]}
    anim_rly = {"mode": "interactive", "actions": [(None, 0.25, 950), ((-2300.0, -500.0), 0.30, 950), ((-2300.0, -500.0), 0.30, 950)]}
    anim_opto = {"mode": "interactive", "actions": [(None, 0.25, 950), ((-2150.0, 150.0), 0.30, 950), ((-2150.0, 150.0), 0.30, 950)]}

    load_cn = {
        "lamp": ("灯泡负载", "LAMP 12V 指示灯", "开关灯"),
        "buzzer": ("蜂鸣器负载", "BUZZER 有源蜂鸣器", "启停蜂鸣器"),
        "dual-led": ("双路 LED 负载", "双路 LED + 限流电阻", "同时开关双路 LED"),
        "motor": ("直流电机负载（含续流二极管）", "MOTOR-DC + 1N4007 续流保护", "启停电机"),
    }
    lowside_items = [
        ("2N2222", None, "470", "motor", "小基极电阻强饱和驱动"),
        ("2N2222", None, "680", "motor", "中基极电流电机驱动"),
        ("2N3904", "BIPOLAR", "1k", "lamp", "小信号 NPN 灯控"),
        ("2N3904", "BIPOLAR", "1k", "buzzer", "2N3904 报警驱动"),
        ("2N3904", "BIPOLAR", "1k", "dual-led", "2N3904 双灯扩流"),
        ("2N3904", "BIPOLAR", "1k", "motor", "2N3904 小功率电机"),
        ("TIP122", None, "2.2k", "motor", "达林顿管低基流电机驱动"),
        ("TIP122", None, "2.2k", "buzzer", "达林顿管蜂鸣器驱动"),
        ("TIP122", None, "2.2k", "dual-led", "达林顿管双路指示灯"),
        ("TIP122", None, "6.8k", "lamp", "高基极电阻达林顿灯控"),
        ("2N2222", None, "2.2k", "lamp", "较大基极电阻压降对比"),
        ("2N2222", None, "3.3k", "dual-led", "限流基极电阻驱动双灯"),
    ]
    for tr, lib, rb, lk, sub_tag in lowside_items:
        lcn, lcomp, act = load_cn[lk]
        cid, fname = next_id(f"{tr.lower()}-rb{rb.replace('.','p')}-{lk}")
        summ = f"以 {tr} 作为低边开关，基极串联 R1={rb}Ω 限流电阻，驱动 {lcn}。{sub_tag}展示不同基极驱动能力与负载电流的匹配关系。"
        specs.append(mk_spec(
            cid, fname, _bjt_lowside(tr, lib, rb, lk, "12V"), cat,
            f"{tr} 低边驱动{act}电路（Rb={rb}Ω）",
            f"{sub_tag} · 5V 逻辑控 12V {lcn}", "入门", summ,
            [tr, lcomp, f"Rb={rb}Ω", "LOGICSTATE"],
            [tr, "低边开关", "功率接口"],
            f"点击 CTRL 开关（点击 LOGICSTATE）验证 {tr} 对{act}的控制。",
            f"01-{cid}.png", anim_m_sw if lk == "motor" else anim_sw, target_t=0.8 if lk == "motor" else 0.5,
        ))

    # 4 Relay drivers
    rly_items = [
        ("2N2222", None, "1k", "2N2222 继电器线圈驱动"),
        ("2N2222", None, "680", "强基流快速吸合继电器"),
        ("2N3904", "BIPOLAR", "2.2k", "2N3904 继电器驱动"),
        ("TIP122", None, "10k", "达林顿管微弱电流驱动继电器"),
    ]
    for tr, lib, rb, tag in rly_items:
        cid, fname = next_id(f"relay-{tr.lower()}-rb{rb.replace('.','p')}")
        specs.append(mk_spec(
            cid, fname, _bjt_relay(tr, lib, rb), cat,
            f"{tr} 继电器开关接口（Rb={rb}Ω，含续流保护）",
            f"{tag} · NC/NO 双触点红绿灯互锁指示", "入门",
            f"{tag}：5V 逻辑经 R1={rb}Ω 驱动 {tr} 吸放 12V 继电器线圈，线圈两端并联 1N4007 续流二极管吸收反向感生电压，COM 切换 NC 红灯与 NO 绿灯。",
            [tr, "RELAY 12V", "1N4007", f"R1={rb}Ω", "LED-RED", "LED-GREEN"],
            [tr, "继电器驱动", "续流保护"],
            "点击 CTRL 切换继电器吸合/释放，观察 NC 红灯与 NO 绿灯交替点亮。",
            f"01-{cid}.png", anim_rly,
        ))

    # 5 Optocoupler isolation
    opto_items = [
        ("4N25", "24V", "2.2k", "led", "4N25 隔离 24V 指示灯", False),
        ("4N25", "12V", "2.2k", "led", "4N25 隔离 12V 负载与 VCE 表", False),
        ("PC817", "12V", "1k", "led", "PC817 低限流电阻隔离灯控", False),
        ("4N25", "12V", "2.2k", "mosfet-motor", "4N25 光耦反相驱动 IRLZ44N 隔离电机", True),
        ("4N25", "12V", "2.2k", "npn-led", "4N25 光耦级联 2N2222 反相灯控", False),
    ]
    for opto, vl, rled, extra, title, is_motor in opto_items:
        cid, fname = next_id(f"opto-{opto.lower()}-{extra}-{vl[:-1]}v")
        extra_cn = {
            "led": f"负载侧串联 {rled}Ω 限流电阻驱动 LED 并实时测量光耦 VCE 电压。",
            "mosfet-motor": "光耦集电极开路上拉驱动 IRLZ44N 栅极，实现输入输出反相逻辑隔离控制电机。",
            "npn-led": "光耦输出上拉驱动 2N2222 基极，构成二级放大反相隔离（输入高电平时负载侧红灯熄灭）。",
        }[extra]
        specs.append(mk_spec(
            cid, fname, _opto_iso(opto, vl, rled, extra), cat,
            f"{title}（{vl} 侧）",
            f"电气隔离 · 负载侧电源 {vl} · {'光耦-MOS 电机' if is_motor else opto + ' 隔离'}", "中级" if extra != "led" else "入门",
            f"{title}：输入 5V 侧与 {vl} 功率侧仅通过 {opto} 光信号耦合无电气直连。{extra_cn}",
            [opto, f"电源 {vl}", "LED/电机负载", "LOGICSTATE"],
            [opto, "光电隔离", "强弱电隔离"],
            "点击 IN_5V 开关切换输入逻辑电平，观察隔离侧负载状态与电压表读数。",
            f"01-{cid}.png", anim_opto, target_t=0.8 if is_motor else 0.5,
        ))

    # 4 L293D H-bridge direction/enable sequences
    l293_items = [
        ("l293d-init-fwd-stop", "L293D 正转初始态与停机切换演示", "初始 EN1=1/IN1=1/IN2=0 正转，点击 EN1 停机",
         ("1", "1", "0"), {"mode": "interactive", "actions": [(None, 0.35, 380), ((-1750.0, -350.0), 0.35, 420), (None, 0.4, 420), ((-1750.0, -350.0), 0.35, 420), ((-1750.0, 350.0), 0.35, 420), ((-1750.0, 0.0), 0.35, 420)]}),
        ("l293d-init-rev-dir", "L293D 反转初始态与转向切换演示", "初始 EN1=1/IN1=0/IN2=1 反转，点击 IN1 正转",
         ("1", "0", "1"), {"mode": "interactive", "actions": [(None, 0.35, 380), ((-1750.0, 350.0), 0.35, 420), (None, 0.4, 420), ((-1750.0, 0.0), 0.35, 420), ((-1750.0, -350.0), 0.35, 420)]}),
        ("l293d-init-en-off", "L293D 使能关闭初始态门控演示", "初始 EN1=0 封锁输出，开启 EN1 后恢复正转",
         ("0", "1", "0"), {"mode": "interactive", "actions": [(None, 0.35, 380), ((-1750.0, -350.0), 0.35, 420), (None, 0.4, 420), ((-1750.0, 0.0), 0.35, 420), ((-1750.0, -350.0), 0.35, 420)]}),
        ("l293d-init-brake-in", "L293D 同向刹车输入初始态演示", "初始 EN1=1/IN1=1/IN2=1 刹车态，拨动方向验证",
         ("1", "1", "1"), {"mode": "interactive", "actions": [(None, 0.35, 380), ((-1750.0, 350.0), 0.35, 420), ((-1750.0, 0.0), 0.35, 420), ((-1750.0, -350.0), 0.35, 420), ((-1750.0, 350.0), 0.35, 420)]}),
    ]
    for slug, title, sub, (en0, i10, i20), anim in l293_items:
        cid, fname = next_id(slug)
        specs.append(mk_spec(
            cid, fname, _make_l293d_init(en0, i10, i20), cat,
            title, sub, "中级",
            f"{title}：基于 L293D H 桥电路（初始开关状态 EN1={en0}, IN1={i10}, IN2={i20}），驱动 12V 直流电机，LIVE 动画依次演示“{sub}”控制序列。",
            ["L293D", "MOTOR-DC 12V", "LOGICSTATE ×3", "12V 电源"],
            ["L293D", "H桥电机驱动", "正反转控制"],
            "运行中可点击 EN1（使能）、IN1、IN2（方向）开关切换电机转向、刹车与自由滑行状态。",
            f"01-{cid}.png", anim, target_t=0.8,
        ))

    assert len(specs) == 25, f"expected 25, got {len(specs)}"
    assert n == 45
    return specs


SPECS = _build_specs()


def main(argv: list[str] | None = None) -> int:
    import circuit_runner as cr
    parser = argparse.ArgumentParser()
    parser.add_argument("targets", nargs="*")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args(argv)
    master = cr.ensure_master()
    wanted = set(args.targets) if args.targets else None
    for spec in SPECS:
        if wanted and spec["id"] not in wanted:
            continue
        cr.run_spec(spec, master=master, dry_run=args.dry_run, skip_existing=args.skip_existing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
