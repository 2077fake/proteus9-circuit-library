"""Batch 9 power expansion: pwr-31..pwr-70 (40 new power-supply circuits).

28 pure DC regulator rails (78xx / 79xx / dual rails, verified by dual DC voltmeters)
plus 6 switchable-input Zener shunt regulators and 6 LM317 preset switchers with LIVE
interactive animations. No Keil / MCU dependency.
"""
from __future__ import annotations

import argparse

from build_exp_power import (
    _make_78xx,
    _make_79xx,
    _make_dual_rail,
    _make_lm317,
    _make_zener,
)
from build_500_common import mk_spec


def _ohm(s: str) -> float:
    s = s.strip().lower()
    return float(s[:-1]) * 1000.0 if s.endswith("k") else float(s)


def _build_specs() -> list[dict]:
    cat = "power-supply"
    specs: list[dict] = []
    n = 30

    def next_id(slug):
        nonlocal n
        n += 1
        return f"pwr-{n:02d}-{slug}", f"{slug}.pdsprj"

    # 16 Positive 78xx regulators (distinct from pwr-01/08..13)
    p78 = [
        ("7805", "9V", "+5.0V", "330", False),
        ("7805", "14V", "+5.0V", "330", False),
        ("7805", "15V", "+5.0V", "470", False),
        ("7805", "6V", "+5.0V", "330", True),
        ("7806", "9V", "+6.0V", "470", False),
        ("7806", "8V", "+6.0V", "470", True),
        ("7808", "10V", "+8.0V", "560", True),
        ("7808", "14V", "+8.0V", "560", False),
        ("7809", "11V", "+9.0V", "560", True),
        ("7809", "15V", "+9.0V", "1k", False),
        ("7812", "15V", "+12.0V", "680", False),
        ("7812", "18V", "+12.0V", "1k", False),
        ("7815", "18V", "+15.0V", "1k", False),
        ("7815", "24V", "+15.0V", "1.2k", False),
        ("7818", "21V", "+18.0V", "1.5k", False),
        ("7824", "28V", "+24.0V", "2.2k", False),
    ]
    for chip, vin, vout, rled, marginal in p78:
        tag = "欠压临界测试" if marginal else "线性稳压电源"
        cid, fname = next_id(f"{chip.lower()}-{vin[:-1]}v-in")
        note = (f"{chip} 需要约 2V 输入-输出压差裕量；在 {vin} 临界输入下观察右侧输出偏离标称 {vout} 的掉压现象（欠压裕量实验）"
                if marginal else f"运行后左侧电压表显示 {vin}，右侧稳定输出 {vout}。")
        summ = (f"{chip} 三端稳压器欠压裕量演示：在输入仅 {vin} 接近或低于最小压差要求时，实测输出无法维持 {vout}，直观理解 LDO 裕量概念。"
                if marginal else
                f"经典 {chip} 三端正稳压器配输入/输出 100µF 滤波电容与 {rled}Ω 限流电源指示灯，输入 {vin} 稳压输出 {vout}。")
        specs.append(mk_spec(
            cid, fname, _make_78xx(chip, vin, vout, rled), cat,
            f"{chip} 正稳压电路（{vin} → {vout}{' · 欠压演示' if marginal else ''}）",
            f"输入 {vin} · 标称输出 {vout} · {tag}", "入门", summ,
            [chip, "100µF ×2", "LED-GREEN", f"{rled}Ω", "DC VOLTMETER ×2"],
            [chip, "线性稳压", tag],
            note, f"01-{cid}.png", None, target_t=0.35,
        ))

    # 8 Negative 79xx regulators
    n79 = [
        ("7905", "11V", "-5.0V"),
        ("7905", "12V", "-5.0V"),
        ("7908", "10V", "-8.0V"),
        ("7908", "15V", "-8.0V"),
        ("7909", "11V", "-9.0V"),
        ("7909", "15V", "-9.0V"),
        ("7915", "18V", "-15.0V"),
        ("7915", "24V", "-15.0V"),
    ]
    for chip, vin, vout in n79:
        cid, fname = next_id(f"{chip.lower()}-{vin[:-1]}v-in")
        specs.append(mk_spec(
            cid, fname, _make_79xx(chip, vin, vout), cat,
            f"{chip} 负稳压电源（输入 -{vin} → 输出 {vout}）",
            f"负电源轨 · 输入幅值 {vin} · 输出 {vout}", "入门",
            f"经典 {chip} 三端线性负稳压电路，演示电池正极接地、负极供电的标准负压拓扑与双电容滤波，双电压表显示输入 -{vin} 与输出 {vout}。",
            [chip, "100µF ×2", "DC VOLTMETER ×2"],
            [chip, "负稳压", "双极性电源"],
            f"运行后读取左侧输入负压表与右侧 {vout} 输出表。", f"01-{cid}.png", None, target_t=0.35,
        ))

    # 4 Symmetric dual rails
    duals = [
        ("7805", "7905", "12V", "5V"),
        ("7808", "7908", "14V", "8V"),
        ("7809", "7909", "15V", "9V"),
        ("7815", "7915", "24V", "15V"),
    ]
    for pc, nc, vin, vl in duals:
        cid, fname = next_id(f"dual-{pc.lower()}-{nc.lower()}")
        specs.append(mk_spec(
            cid, fname, _make_dual_rail(pc, nc, vin, vl), cat,
            f"{pc} / {nc} 对称 ±{vl} 双路稳压电源",
            f"±{vin} 输入生成 ±{vl} 双极性模拟电源轨", "入门",
            f"由 {pc} 与 {nc} 对称搭配构成 ±{vl} 双路直流电源，模拟运放、传感器调理电路常用的正负对称供电母板。",
            [pc, nc, "100µF ×4", "DC VOLTMETER ×2"],
            [pc, nc, f"±{vl}", "双电源"],
            f"运行后分别读取 +{vl} 与 -{vl} 两侧输出电压表。", f"01-{cid}.png", None, target_t=0.35,
        ))

    # 6 Zener shunt regulators with SW1 input switch (params avoid pwr-03, pwr-21..26)
    anim_sw_z = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-1650.0, 100.0), 0.3, 1000), ((-1650.0, 100.0), 0.3, 1000)]}
    zeners = [
        ("1N4728A", "3.3V", "5V", "8V", "220", "1k"),
        ("1N4732A", "4.7V", "8V", "11V", "330", "2.2k"),
        ("1N4733A", "5.1V", "9V", "15V", "390", "2.2k"),
        ("1N4735A", "6.2V", "12V", "16V", "390", "3.3k"),
        ("1N4736A", "6.8V", "12V", "18V", "470", "3.3k"),
        ("1N4739A", "9.1V", "15V", "20V", "470", "4.7k"),
    ]
    for diode, vz, vlo, vhi, rs, rl in zeners:
        vzn = float(vz[:-1])
        for vin_s in (vlo, vhi):
            iz = (float(vin_s[:-1]) - vzn) / _ohm(rs) - vzn / _ohm(rl)
            assert 0.004 < iz < 0.028, f"zener Iz out of range: {iz*1000:.1f}mA for {vz} {vin_s} Rs={rs}"
        cid, fname = next_id(f"zener-{vz[:-1].replace('.','v')}-{rs.replace('.','p')}")
        specs.append(mk_spec(
            cid, fname, _make_zener(diode, vz, vlo, vhi, rs, rl), cat,
            f"{diode} 并联稳压（{vz}，Rs={rs}Ω 限流优化）",
            f"输入 {vlo}/{vhi} 波动 vs 输出钳位 {vz} · RL={rl}Ω", "入门",
            f"以 {diode}（稳压 {vz}）配合 Rs={rs}Ω 限流电阻与 RL={rl}Ω 负载构成并联稳压器，拨动 SW1 切换 {vlo}/{vhi} 输入观察钳位能力与稳压裕度。",
            [diode, f"Rs={rs}Ω", f"RL={rl}Ω", "SW-SPDT", "DC VOLTMETER ×2"],
            [diode, "稳压二极管", vz, "并联稳压"],
            f"点击 SW1 切换 {vlo}/{vhi} 输入电压，对比右侧输出电压保持在 {vz} 附近的稳定度。",
            f"01-{cid}.png", anim_sw_z, target_t=0.35,
        ))

    # 6 LM317 preset switchers
    anim_sw_317 = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((400.0, -900.0), 0.3, 1000), ((400.0, -900.0), 0.3, 1000)]}
    l317 = [
        ("12V", "240", "240", "720"),
        ("15V", "240", "330", "1k"),
        ("18V", "240", "560", "1.5k"),
        ("15V", "240", "120", "680"),
        ("24V", "240", "820", "2.4k"),
        ("9V", "240", "180", "560"),
    ]
    for vin, r1, r2, r3 in l317:
        vo2 = 1.25 * (1.0 + _ohm(r2) / _ohm(r1))
        vo3 = 1.25 * (1.0 + _ohm(r3) / _ohm(r1))
        lbl = f"{vo2:.2f}v-{vo3:.2f}v".replace(".", "p")
        cid, fname = next_id(f"lm317-{lbl}")
        desc = f"{vo2:.2f}V ↔ {vo3:.2f}V"
        specs.append(mk_spec(
            cid, fname, _make_lm317(vin, r1, r2, r3, f"{vo2:.1f}V/{vo3:.1f}V"), cat,
            f"LM317T 可调稳压电源（{desc}）",
            f"输入 {vin} · R1={r1}Ω 固定，R2={r2}Ω / R3={r3}Ω 切换", "中级",
            f"LM317T 三端可调正稳压器遵循 Vo ≈ 1.25(1 + R_adj/R1)，通过 SW1 切换反馈下电阻 {r2}Ω 与 {r3}Ω 在 {desc} 两档间精确切换。",
            ["LM317T", f"R1={r1}Ω", f"R2={r2}Ω", f"R3={r3}Ω", "SW-SPDT", "DC VOLTMETER"],
            ["LM317", "可调稳压", desc],
            f"点击底部 SW1 在 {desc} 两档预设电压间切换，观察输出电压表读数变化。",
            f"01-{cid}.png", anim_sw_317, target_t=0.35,
        ))

    assert len(specs) == 40, f"expected 40, got {len(specs)}"
    assert n == 70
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
