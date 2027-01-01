"""Batch 8 analog expansion: ana-46..ana-105 (60 new analog-555 circuits).

Reuses the real-machine verified LM741 op-amp and NE555 astable factories with
distinct component ratios, reference thresholds and RC time constants, producing
distinct circuit behaviours (no Keil / MCU dependency).
"""
from __future__ import annotations

import argparse

from build_exp_analog import (
    _make_555_astable,
    _make_adder,
    _make_comparator,
    _make_inv_amp,
    _make_noninv_amp,
    _make_subtractor,
)
from build_500_common import mk_spec


def _ohm(s: str) -> float:
    s = s.strip().lower()
    if s.endswith("k"):
        return float(s[:-1]) * 1000.0
    return float(s)


def _volt(s: str) -> float:
    return float(s[:-1].replace("V", "").replace("v", ""))


def _av_str(av: float) -> str:
    s = f"{abs(av):.2f}".rstrip("0").rstrip(".")
    return ("+" if av >= 0 else "-") + s


def _build_specs() -> list[dict]:
    cat = "analog-555"
    specs: list[dict] = []
    n = 45

    def next_id(slug):
        nonlocal n
        n += 1
        return f"ana-{n:02d}-{slug}", f"{slug}.pdsprj"

    sw_inv = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-2050.0, -100.0), 0.3, 1000), ((-2050.0, -100.0), 0.3, 1000)]}
    sw_ni = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-1800.0, 100.0), 0.3, 1000), ((-1800.0, 100.0), 0.3, 1000)]}
    sw_cmp = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-1650.0, 200.0), 0.3, 1000), ((-1650.0, 200.0), 0.3, 1000)]}
    sw_add = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-2050.0, 200.0), 0.3, 1000), ((-2050.0, 200.0), 0.3, 1000)]}
    sw_sub = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-2050.0, 300.0), 0.3, 1000), ((-2050.0, 300.0), 0.3, 1000)]}

    # 14 Inverting amplifiers with distinct gain ratios (Av = -Rf/Rin, |Vo| < 11V)
    inv_items = [
        ("4.7k", "10k", "1V", "3V"),
        ("2.2k", "10k", "0.5V", "1V"),
        ("5.1k", "15k", "0.8V", "1.5V"),
        ("10k", "15k", "2V", "4V"),
        ("10k", "33k", "1V", "2V"),
        ("10k", "22k", "1V", "4V"),
        ("10k", "47k", "1V", "1.5V"),
        ("10k", "68k", "0.5V", "1V"),
        ("20k", "20k", "1.5V", "4V"),
        ("20k", "10k", "3V", "8V"),
        ("4.7k", "22k", "1V", "1.8V"),
        ("1k", "5.1k", "0.8V", "1.4V"),
        ("33k", "100k", "1V", "2.5V"),
        ("15k", "30k", "2.5V", "4.5V"),
    ]
    for rin, rf, v1, v2 in inv_items:
        av = -_ohm(rf) / _ohm(rin)
        av_s = _av_str(av)
        vo1, vo2 = av * _volt(v1), av * _volt(v2)
        assert max(abs(vo1), abs(vo2)) < 10.8
        cid, fname = next_id(f"inv-{av_s.replace('-', '').replace('+', '').replace('.', 'p')}-{rin.replace('.','p')}-{rf.replace('.','p')}")
        specs.append(mk_spec(
            cid, fname, _make_inv_amp(rin, rf, v1, v2), cat,
            f"LM741 反相比例放大器（Av = {av_s}）",
            f"Rin={rin}, Rf={rf} · {v1}/{v2} 输入切换 · 输出 {vo1:.2f}V/{vo2:.2f}V", "入门",
            f"经典反相闭环放大电路，Av = -Rf/Rin = {av_s}，拨动 SW1 切换输入 {v1} 与 {v2}，双直流电压表验证输出 {vo1:.2f}V 与 {vo2:.2f}V。",
            ["LM741", f"Rin={rin}", f"Rf={rf}", "SW-SPDT", "DC VOLTMETER ×2"],
            ["LM741", "反相放大", f"Av={av_s}", "信号调理"],
            f"点击 SW1 在 {v1}/{v2} 间切换，观察输出在 {vo1:.2f}V 与 {vo2:.2f}V 间翻转。",
            f"01-{cid}.png", sw_inv,
        ))

    # 12 Non-inverting amplifiers (Av = 1 + Rf/R1) + 2 followers included
    ni_items = [
        (None, None, "1V", "7V"),
        ("4.7k", "10k", "1V", "2.5V"),
        ("2.2k", "10k", "1V", "1.5V"),
        ("10k", "30k", "1.5V", "2V"),
        ("10k", "100k", "0.6V", "0.9V"),
        ("20k", "20k", "1.5V", "4.5V"),
        ("5.1k", "20k", "1V", "1.8V"),
        ("10k", "5.1k", "3V", "6V"),
        ("1k", "2.2k", "1.2V", "3V"),
        ("47k", "47k", "3V", "4.8V"),
        ("3.3k", "6.8k", "1.5V", "2.8V"),
        (None, None, "0.5V", "9V"),
    ]
    for idx_ni, (r1, rf, v1, v2) in enumerate(ni_items):
        av = 1.0 if r1 is None else 1.0 + _ohm(rf) / _ohm(r1)
        av_s = _av_str(av)
        vo1, vo2 = av * _volt(v1), av * _volt(v2)
        assert max(abs(vo1), abs(vo2)) < 10.8
        cid, fname = next_id(f"noninv-{idx_ni+1:02d}-{av_s.replace('+','').replace('.', 'p')}")
        title = f"LM741 电压跟随器（Av = {av_s}，缓冲隔离）" if r1 is None else f"LM741 同相比例放大器（Av = {av_s}）"
        sub = f"输入 {v1}/{v2} 切换 · 输出 {vo1:.2f}V / {vo2:.2f}V"
        if r1 is not None:
            sub = f"R1={r1}, Rf={rf} · " + sub
        specs.append(mk_spec(
            cid, fname, _make_noninv_amp(r1, rf, v1, v2), cat, title, sub, "入门",
            f"{title}，同相增益 Av = 1+Rf/R1 = {av_s}，切换 {v1}/{v2} 输入验证输出 {vo1:.2f}V / {vo2:.2f}V 同相跟随关系。",
            ["LM741"] + ([f"R1={r1}", f"Rf={rf}"] if r1 else []) + ["SW-SPDT", "DC VOLTMETER ×2"],
            ["LM741", "同相放大" if r1 else "电压跟随器", f"Av={av_s}"],
            f"点击 SW1 在 {v1} 与 {v2} 间切换观察输出。",
            f"01-{cid}.png", sw_ni,
        ))

    # 10 Comparators
    cmp_items = [
        ("1V", "3.3V", "0.2V", False, "LED-GREEN"),
        ("3.0V", "6V", "1.5V", False, "LED-RED"),
        ("3.3V", "5V", "2V", False, "LED-YELLOW"),
        ("5.0V", "8V", "3V", False, "LED-BLUE"),
        ("6.0V", "9V", "4V", False, "LED-RED"),
        ("1.8V", "4V", "1V", True, "LED-GREEN"),
        ("3.0V", "6V", "1V", True, "LED-YELLOW"),
        ("4.5V", "8V", "2.5V", True, "LED-BLUE"),
        ("0.8V", "2.5V", "0.2V", False, "LED-RED"),
        ("3.6V", "6V", "1.8V", False, "LED-GREEN"),
    ]
    for vref, vh, vl, inv, led in cmp_items:
        mode_cn = "反相过压/欠压" if inv else "同相阈值"
        cid, fname = next_id(f"cmp-{vref[:-1].replace('.','v')}-{'inv' if inv else 'noninv'}")
        specs.append(mk_spec(
            cid, fname, _make_comparator(vref, vh, vl, inv, led), cat,
            f"LM741 {mode_cn}比较器（Vref = {vref}）",
            f"基准 {vref} · 输入 {vl}/{vh} 两档切换 · {led}", "入门",
            f"LM741 开环工作在 {vref} 阈值比较模式（{'反相端输入，高于阈值输出翻低' if inv else '同相端输入，高于阈值输出翻高'}），输入 {vl}/{vh} 切换驱动 {led} 指示。",
            ["LM741", f"Vref={vref}", led, "1kΩ", "SW-SPDT"],
            ["LM741", "电压比较器", f"Vref={vref}"],
            f"点击 SW1 切换 {vl} 与 {vh}，观察比较器输出与指示灯状态翻转。",
            f"01-{cid}.png", sw_cmp,
        ))

    # 10 Summing amplifiers (Vo = -(rf/r1*V1sw + rf/r2*v2))
    add_items = [
        ("20k", "10k", "10k", "2V", "6V", "2V"),
        ("10k", "20k", "10k", "1V", "4V", "3V"),
        ("10k", "10k", "20k", "1V", "3V", "1.5V"),
        ("20k", "20k", "20k", "1V", "5V", "2.5V"),
        ("10k", "5.1k", "5.1k", "2V", "5V", "1V"),
        ("10k", "30k", "10k", "1V", "4V", "1V"),
        ("4.7k", "10k", "10k", "0.5V", "2V", "2V"),
        ("15k", "15k", "30k", "1V", "3V", "2V"),
        ("10k", "10k", "20k", "0.5V", "1.5V", "2V"),
        ("33k", "22k", "11k", "1V", "4V", "3V"),
    ]
    for r1, r2, rf, v1a, v1b, v2 in add_items:
        g1, g2 = _ohm(rf) / _ohm(r1), _ohm(rf) / _ohm(r2)
        vo_a, vo_b = -(g1 * _volt(v1a) + g2 * _volt(v2)), -(g1 * _volt(v1b) + g2 * _volt(v2))
        assert max(abs(vo_a), abs(vo_b)) < 10.8
        cid, fname = next_id(f"adder-{r1.replace('.','p')}-{r2.replace('.','p')}-{rf.replace('.','p')}")
        specs.append(mk_spec(
            cid, fname, _make_adder(r1, r2, rf, v1a, v1b, v2), cat,
            f"LM741 加权反相加法器（g1={g1:.2f}, g2={g2:.2f}）",
            f"R1={r1}, R2={r2}, Rf={rf} · Vo={vo_a:.2f}V / {vo_b:.2f}V", "中级",
            f"双输入加权求和电路 Vo = -(Rf/R1·V1 + Rf/R2·V2)，固定 V2={v2}，切换 V1 在 {v1a}/{v1b} 间验证输出 {vo_a:.2f}V 与 {vo_b:.2f}V。",
            ["LM741", f"R1={r1}", f"R2={r2}", f"Rf={rf}", "SW-SPDT"],
            ["LM741", "加权加法器", "信号调理"],
            f"点击 SW1 切换 V1 输入（{v1a}/{v1b}）观察加权求和结果。",
            f"01-{cid}.png", sw_add,
        ))

    # 8 Subtractor amplifiers (Vo = r_fb/r_in * (V2sw - v1))
    sub_items = [
        ("10k", "10k", "1V", "4V", "2.5V"),
        ("20k", "10k", "2V", "5V", "3.5V"),
        ("10k", "30k", "1V", "2.5V", "1.5V"),
        ("20k", "40k", "1.5V", "3V", "0.5V"),
        ("4.7k", "10k", "2V", "5V", "3V"),
        ("5.1k", "10k", "0.5V", "2V", "1.2V"),
        ("10k", "22k", "1V", "3V", "2V"),
        ("15k", "30k", "2V", "4.5V", "3.5V"),
    ]
    for rin, rfb, v1, v2a, v2b in sub_items:
        av = _ohm(rfb) / _ohm(rin)
        vo_a, vo_b = av * (_volt(v2a) - _volt(v1)), av * (_volt(v2b) - _volt(v1))
        assert max(abs(vo_a), abs(vo_b)) < 10.8
        cid, fname = next_id(f"sub-{rin.replace('.','p')}-{rfb.replace('.','p')}")
        specs.append(mk_spec(
            cid, fname, _make_subtractor(rin, rfb, v1, v2a, v2b), cat,
            f"LM741 差分减法器（Av = {_av_str(av)}）",
            f"Rin={rin}, Rf={rfb} · V1={v1} · V2={v2a}/{v2b} · Vo={vo_a:.2f}V/{vo_b:.2f}V", "中级",
            f"对称差分减法器 Vo = (Rf/Rin)(V2-V1) = {_av_str(av)}(V2-{v1})，切换 V2 在 {v2a}/{v2b} 验证 {vo_a:.2f}V 与 {vo_b:.2f}V 输出。",
            ["LM741", f"{rin} ×2", f"{rfb} ×2", "SW-SPDT", "DC VOLTMETER"],
            ["LM741", "差分放大", "减法器"],
            f"点击 SW1 切换 V2（{v2a}/{v2b}）观察差分输出极性与幅值变化。",
            f"01-{cid}.png", sw_sub,
        ))

    # 6 NE555 astable oscillators at new frequencies / RC combinations
    rc_items = [
        ("4.7k", "47k", "10uF", 1.46),
        ("22k", "47k", "10uF", 1.24),
        ("5.1k", "22k", "10uF", 2.93),
        ("47k", "10k", "10uF", 2.15),
        ("10k", "15k", "22uF", 1.64),
        ("15k", "30k", "4.7uF", 4.09),
    ]
    for r1, r2, c1, freq in rc_items:
        period = 1.0 / freq
        dt = round(period / 2.35, 3)
        anim = {"mode": "series", "steps": [0.0] + [dt] * 9, "frame_ms": 180}
        cid, fname = next_id(f"555-astable-{freq:.2f}hz".replace(".", "p"))
        specs.append(mk_spec(
            cid, fname, _make_555_astable(r1, r2, c1), cat,
            f"NE555 多谐振荡器（≈ {freq:.2f}Hz 双色闪烁）",
            f"R1={r1}, R2={r2}, C={c1} · 周期约 {period*1000:.0f}ms", "入门",
            f"NE555 经典无稳态振荡拓扑，由 R1={r1}、R2={r2}、定时电容 C={c1} 决定振荡频率 f ≈ 1.44/((R1+2R2)C) ≈ {freq:.2f}Hz，驱动红绿 LED 交替闪烁。",
            ["NE555", f"R1={r1}", f"R2={r2}", f"C={c1}", "LED-RED", "LED-GREEN"],
            ["NE555", "多谐振荡器", f"{freq:.2f}Hz", "定时电路"],
            "运行仿真观察红绿双色 LED 按理论频率交替亮灭，LIVE 动图展示完整闪烁周期。",
            f"01-{cid}.png", anim, target_t=0.3,
        ))

    assert len(specs) == 60, f"expected 60, got {len(specs)}"
    assert n == 105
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
