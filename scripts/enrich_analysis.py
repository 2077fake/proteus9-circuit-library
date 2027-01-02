#!/usr/bin/env python3
"""Enrich every circuit manifest with structured teaching notes.

Fields added to ``circuits/<id>/circuit.json``:

- ``logicAnalysis``  : step-by-step logic / signal-flow explanation
- ``formulas``       : ``[{name, expression, note}]`` key formulas with real parameters
- ``triggerFeedback``: ``[{trigger, feedback}]`` observable cause -> effect rows

The generator is deterministic and rule-based per circuit family; it reads the
existing manifest (title/subtitle/summary/components) and derives parameterised
formulas. Run ``python scripts/enrich_analysis.py`` after editing manifests or
adding circuits, then rebuild the catalog.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CIRCUITS = ROOT / "circuits"
DATE = "2027-01-02"


def F(name: str, expression: str, note: str = "") -> dict:
    return {"name": name, "expression": expression, "note": note}


def TF(trigger: str, feedback: str) -> dict:
    return {"trigger": trigger, "feedback": feedback}


def fmt(x: float, nd: int = 2) -> str:
    s = f"{x:.{nd}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def num(text: str, pattern: str, default: float | None = None, group: int = 1) -> float | None:
    m = re.search(pattern, text, re.I)
    if not m:
        return default
    try:
        return float(m.group(group).replace("µ", "u"))
    except Exception:
        return default


def _scale(value: float, unit: str) -> float:
    u = unit.lower().replace("µ", "u").replace("Ω", "").replace("ω", "")
    if u.startswith("meg") or u.startswith("m"):
        return value * 1e6
    if u.startswith("k"):
        return value * 1e3
    if u.startswith("u"):
        return value * 1e-6
    if u.startswith("n"):
        return value * 1e-9
    if u.startswith("p"):
        return value * 1e-12
    return value


def _res(text: str, names: tuple[str, ...]) -> float | None:
    for name in names:
        m = re.search(rf"(?<![A-Za-z0-9]){name}\s*=\s*([\d.]+)\s*(meg|[kKmMµu]?)", text)
        if m:
            return _scale(float(m.group(1)), m.group(2) or "")
    return None


def _cap(text: str, names: tuple[str, ...]) -> float | None:
    for name in names:
        m = re.search(rf"(?<![A-Za-z0-9]){name}\s*=\s*([\d.]+)\s*(µF|uF|μF|nF|pF|mF)", text, re.I)
        if m:
            return _scale(float(m.group(1)), m.group(2))
    return None


def _volts_pair(text: str) -> tuple[float, float] | None:
    """Extract an input pair such as ``2V/5V 输入`` or ``0.5V 与 1V``."""
    patterns = [
        r"(\d+(?:\.\d+)?)\s*V\s*(?:/|与|↔|⇄|和)\s*(\d+(?:\.\d+)?)\s*V",
        r"(\d+(?:\.\d+)?)\s*V\s*/\s*(\d+(?:\.\d+)?)\s*V",
        r"输入\s*(\d+(?:\.\d+)?)\s*V\s*[,，/与]\s*(\d+(?:\.\d+)?)\s*V",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return float(m.group(1)), float(m.group(2))
    return None


def _output_pair(text: str) -> tuple[float, float] | None:
    m = re.search(r"(?:Vo\s*=\s*)?([+-]?\d+(?:\.\d+)?)\s*V\s*(?:/|与|和)\s*([+-]?\d+(?:\.\d+)?)\s*V", text)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.search(r"输出\s*([+-]?\d+(?:\.\d+)?)\s*V\s*(?:/|与|和)\s*([+-]?\d+(?:\.\d+)?)\s*V", text)
    if m:
        return float(m.group(1)), float(m.group(2))
    return None


def _seed_meta(meta: dict) -> str:
    return "\n".join(
        str(x)
        for x in (
            meta.get("id", ""),
            meta.get("title", ""),
            meta.get("subtitle", ""),
            meta.get("summary", ""),
            meta.get("usageNote", ""),
            " ".join(meta.get("components", []) or []),
        )
    )


# --------------------------------------------------------------------------- #
# Digital logic
# --------------------------------------------------------------------------- #

def _minterms(text: str) -> list[int]:
    m = re.search(r"Σm\s*\(([^)]*)\)", text)
    if m:
        vals = [int(x) for x in re.findall(r"\d+", m.group(1))]
        if vals:
            return sorted(set(vals))
    m = re.search(r"mux151-f-([0-9-]+)", text)
    if m:
        return sorted(set(int(x) for x in m.group(1).split("-") if x.isdigit()))
    return []


def _canonical_3(var_names: str, minterms: list[int]) -> str:
    a, b, c = var_names
    terms = []
    for m in minterms:
        if not 0 <= m <= 7:
            continue
        lit = []
        for bit, name in zip(f"{m:03b}", (a, b, c)):
            lit.append(name if bit == "1" else f"{name}'")
        terms.append("".join(lit))
    return " + ".join(terms) if terms else "0"


def _mux_analysis(meta: dict, minterms: list[int]) -> dict:
    terms = _canonical_3("ABC", minterms)
    low = [i for i in range(8) if i not in minterms]
    logic = (
        f"74LS151 是 8 选 1 数据选择器，3 位地址 A2A1A0（即 A、B、C）决定把 X0~X7 中哪一路送到输出 F。"
        f"本电路把最小项 {minterms} 对应的数据端接 VCC（逻辑 1），其余接 GND（逻辑 0），"
        f"因此当地址 ABC₂ 落入这些编号时 F=1，其余情况 F=0；这是一种不用化简、按真值表直接连线实现组合逻辑的标准方法。"
    )
    formulas = [
        F("最小项之和", f"F(A,B,C) = Σm({', '.join(map(str, minterms))})", "只有列出的最小项使 F=1"),
        F("74LS151 选择方程", "F = Σ Di·mi，Di=1（i∈最小项集合）否则 0", "地址 ABC 选中对应数据端 Xi"),
        F("标准与或式", f"F = {terms}" if terms else "F = 0", "由二进制地址展开得到"),
    ]
    triggers = [
        TF("拨动地址开关使 ABC₂ 等于 " + "、".join(str(x) for x in minterms[:3]) + (" 等最小项" if len(minterms) > 3 else ""),
           "对应的 X_i=1 被选通，输出探针/指示灯 F=1"),
        TF("拨动地址开关使 ABC₂ 取其余值（" + "、".join(f"{x:03b}" for x in low[:4]) + ("…" if len(low) > 4 else "") + "）",
           "选中的 X_i=0，输出 F=0，指示灯熄灭"),
        TF("保持地址不变、仅改变与地址无关的连线状态", "输出由所选通道的数据电平唯一决定，组合逻辑无记忆、无时钟"),
    ]
    return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}


def _ls138_analysis(meta: dict, minterms: list[int]) -> dict:
    bins = "、".join(f"{m:03b}₂({m})" for m in minterms)
    sigs = "·".join(f"~Y{m}" for m in minterms)
    logic = (
        f"74LS138 把 3 位地址 CBA 译成 8 路低有效的独热输出 ~Y0~~Y7：地址为 k 时只有 ~Yk=0，其余全为 1。"
        f"把最小项 {minterms} 对应的输出送入与非门（74LS20/74LS10）汇总：只要任一被选中的 ~Yi 变低，与非门输出 F 就变高，"
        f"从而实现 F=Σm({', '.join(map(str, minterms))})；译码器相当于硬件真值表发生器。"
    )
    formulas = [
        F("译码输出关系", "~Yi = 0（当 CBA = i 且使能有效），其余 ~Yi = 1", "74LS138 低有效独热输出"),
        F("最小项之和", f"F(C,B,A) = Σm({', '.join(map(str, minterms))})", f"覆盖地址 {bins}"),
        F("与非门汇总", f"F = ({sigs})'", "低有效译码输出经 NAND 得到高有效最小项之和"),
    ]
    triggers = [
        TF("设置地址/CBA 为某个列出最小项（如 " + f"{minterms[0]:03b}₂" + "）并使能有效", "对应 ~Y 输出 0，其余为 1，与非门输出 F=1"),
        TF("改变地址到未列出的编号", "被选中的 ~Y 不在与非门输入组内，F 回到 0"),
        TF("拨动使能开关使其进入禁止状态", "74LS138 全部输出 ~Y=1，与非门输出 F=0，电路被门控封锁"),
    ]
    return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}


def _counter_analysis(meta: dict, start: int, end: int, mod: int, family: str = "74LS161") -> dict:
    if family == "74LS163":
        mode = "同步清零/同步置数"
    else:
        mode = "同步置数（异步清零端保持无效）"
    states = f"{start}→{start + 1}→…→{end}→{start}"
    logic = (
        f"{family} 是四位同步二进制计数器，本电路用反馈{dmode_cn(mode)}把它改造成 {mod} 进制计数器："
        f"有效状态为 {start}~{end} 共 {end - start + 1} 个，每来一个时钟上升沿计数值加 1；"
        f"当译码门检测到终止态 {end}（{end:04b}₂）时，低有效 LOAD/CLR 生效，在下一个时钟沿把初值 {start}（{start:04b}₂）装入，"
        f"因此从 {end} 之后无毛刺回到 {start}，不会短暂出现非法状态。"
    )
    formulas = [
        F("计数范围与模值", f"有效状态 {start}~{end}；M = {end} − {start} + 1 = {end - start + 1}", f"电路标称 {mod} 进制"),
        F("状态转移", f"Q(t+1) = (Q(t) + 1) mod {mod}，溢出时同步装入初值 {start:04b}₂", f"{family} 同步置数反馈法"),
        F("译码条件", f"LD' = (Q == {end:04b}₂ = {end})? 0 : 1", "到达终止态后下一拍回到初值"),
        F("输出周期", f"T_out = M·T_clk = {end - start + 1}·T_clk；f_out = f_clk / {end - start + 1}", "MSB 输出为 M 分频方波"),
    ]
    triggers = [
        TF("每个时钟上升沿 CLK↑", f"计数值 Q 加 1，按 {states} 循环"),
        TF(f"计数值到达终止态 {end}（约定状态 {end:04b}₂）", f"译码门输出低电平置 LOAD/CLR 有效，下一拍同步装入 {start:04b}₂，输出回绕"),
        TF("上电或拨动预置/使能开关（若电路提供）", f"状态回到预置初值 {start}，四路 LED/探针按 8421 二进制更新显示"),
    ]
    return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}


def dmode_cn(mode: str) -> str:
    return "置数法" if "置数" in mode else "清零法"


def digital_analysis(meta: dict) -> dict | None:
    cid = meta["id"]
    text = _seed_meta(meta)
    title = meta.get("title", "")
    sub = meta.get("subtitle", "")
    summ = meta.get("summary", "")

    # ---- 74LS151 / 74LS138 minterm realisations
    if "mux151" in cid or re.search(r"dig-(5[6-9]|6[0-5])-mux", cid):
        mins = _minterms(title + " " + sub + " " + summ)
        if mins:
            return _mux_analysis(meta, mins)
    if "ls138-f-" in cid:
        mins = _minterms(title + " " + sub + " " + summ)
        if mins:
            return _ls138_analysis(meta, mins)
    if cid.startswith("dig-02-"):
        return _ls138_analysis(meta, [1, 4, 6, 7])

    # ---- 74LS283 arithmetic family
    if re.search(r"ls283|dig-15-adder|dig-55-inc", cid):
        if cid.startswith("dig-55"):
            return DIG_SPECIAL["dig-55-inc-74ls283"]
        if cid.startswith("dig-15"):
            logic = ("74LS283 四位超前进位加法器有 A3~A0、B3~B0 两组 4 位加数输入和最低位进位 C0，全部由交互开关/拨码输入。"
                     "内部先行进位逻辑并行算出各位进位，四位全加结果 S3~S0 实时送入 BCD 数码管与二进制探针，C4 指示和数 ≥16 时的进位。"
                     "组合逻辑无时钟，任何一侧输入改变，和数与进位立即更新。")
            formulas = [
                F("四位加法", "S = (A + B + C0) mod 16", "A、B 各 0~15，C0=0/1"),
                F("进位输出", "C4 = 1 当 A + B + C0 ≥ 16，否则 0", "超前进位并行计算"),
                F("结果范围", "S3~S0 ∈ 0000~1111（0~15）", "BCD 数码管与探针同时显示"),
            ]
            triggers = [
                TF("拨动 A3~A0 或 B3~B0 输入开关", "和数 S3~S0 实时改变，数码管与四位探针同步更新"),
                TF("使 A + B + C0 ≥ 16", "进位探针 C4=1，和数显示低 4 位 (A+B+C0−16)"),
                TF("使 A + B + C0 < 16", "C4=0，结果直接以二进制与十进制数码管显示"),
            ]
            return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

        m = re.search(r"S\s*=\s*A\s*([+-])\s*(\d+)", title + " " + sub + " " + summ)
        op, k = (m.group(1), int(m.group(2))) if m else ("+", 1)
        a0_f = num(title + " " + sub + " " + summ, r"(?:初值|初始\s*A)\s*=?\s*(\d+)", 5)
        a0 = int(a0_f) if a0_f is not None else None
        subtract = "减法" in title or op == "-"
        cin = 1 if subtract or ("C0=1" in text or "C0 接 1" in text or "加一" in title) else 0
        b = (16 - k) % 16 if subtract else k
        if subtract:
            logic = (
                f"74LS283 是四位超前进位加法器，用来实现补码减法：A − {k} 等价于 A + (−{k}) 的 4 位补码。"
                f"本电路把 B3~B0 固定接为 {b:04b}₂（即 −{k} 的补码），并把最低位进位 C0 接 1，"
                f"所以 S3~S0 = (A + {b:04b}₂ + 1) mod 16 = A − {k}（模 16）。"
                f"C4 为进位输出：减法中 C4=1 表示无借位，C4=0 表示向高位借位。"
            )
            formulas = [
                F("补码减法", f"S = A + B̄ + C0 = A − {k}（mod 16）", f"B = {b:04b}₂ = 16 − {k}"),
                F("进位/借位判定", "C4 = 1 ⇒ A ≥ %d（无借位）；C4 = 0 ⇒ A < %d（有借位）" % (k, k), "四位加法器进位输出极性"),
                F("初值验算", f"A₀ = {a0} ⇒ S = ({a0} − {k}) mod 16 = {(a0 - k) % 16}" if a0 is not None else "S = (A − k) mod 16", "以拨码开关当前值为准"),
            ]
            triggers = [
                TF("拨动 A3~A0 改变被减数 A", f"数码管与二进制探针立即显示 (A − {k}) mod 16，组合逻辑无时钟延迟"),
                TF(f"令 A < {k}（如 A = 0）", "产生借位，C4=0，结果为对应补码（负数）"),
                TF(f"令 A ≥ {k}", "无借位，C4=1，结果为正数或 0"),
            ]
        else:
            logic = (
                f"74LS283 执行 4 位二进制加法 S = A + B + C0。本电路 B3~B0 固定接为 {b:04b}₂（{b}），C0={cin}，"
                f"输入 A 由拨码开关给出：每一位全加器把 Ai、Bi 与低位进位相加，产生本位和 Si 与高位进位，"
                f"因此 S3~S0 = (A + {b} + {cin}) mod 16，C4 为和数超出 15 时的进位。"
            )
            total0 = (a0 + b + cin) if a0 is not None else None
            formulas = [
                F("四位加法", "S = (A + B + C0) mod 16；C4 = 1 当 A + B + C0 ≥ 16", f"B={b:04b}₂，C0={cin}"),
                F("本电路算式", f"S = A + {b} + {cin}（mod 16）", "B3~B0 固定接线"),
                F("初值验算", f"A₀ = {a0} ⇒ S = {a0} + {b} + {cin} = {total0} ⇒ S={total0 % 16}，C4={total0 // 16}" if a0 is not None else "按当前 A 实时计算", "数码管与探针同时显示"),
            ]
            triggers = [
                TF("拨动 A3~A0 输入开关", f"和数 S3~S0 实时变为 (A + {b} + {cin}) mod 16，进位 C4 同步更新"),
                TF("输入 A 使总和 ≥ 16", "C4 进位探针变 1，数码管显示低 4 位结果"),
                TF("输入 A 使总和 < 16", "C4=0，结果直接以二进制与 BCD 数码管显示"),
            ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # ---- Counter range family 74LS161/160/163 aToB
    m = re.search(r"74ls(161|160|163)-(\d+)to(\d+)-mod(\d+)", cid)
    if m:
        fam = "74LS" + m.group(1)
        return _counter_analysis(meta, int(m.group(2)), int(m.group(3)), int(m.group(4)), fam)

    m = re.search(r"offset-mod(\d+)-74ls161", cid)
    if m:
        r = re.search(r"(\d+)\s*~\s*(\d+)", title)
        a, b = (int(r.group(1)), int(r.group(2))) if r else (0, int(m.group(1)) - 1)
        return _counter_analysis(meta, a, b, int(m.group(1)), "74LS161")

    m = re.search(r"-mod(\d+)-74ls(161|160)", cid)
    if m:
        return _counter_analysis(meta, 0, int(m.group(1)) - 1, int(m.group(1)), "74LS" + m.group(2))

    if cid.startswith("dig-05-"):
        return _counter_analysis(meta, 0, 11, 12, "74LS161")
    if cid.startswith("dig-48-"):
        return _counter_analysis(meta, 0, 15, 16, "74LS163")
    if cid.startswith("dig-49-"):
        return _counter_analysis(meta, 0, 9, 10, "74LS163")
    if cid.startswith("dig-11-"):
        logic = ("两片 74LS160 通过进位输出 RCO 同步级联成 00~23 二十四进制小时计数器：个位十进制、十位按 0~2 循环；"
                 "当十位为 2、个位为 3（23）时译码门输出低电平置数，下一时钟同步回到 00。")
        return {
            "logicAnalysis": logic,
            "formulas": [
                F("计数模值", "M = 24，有效状态 00~23，24 时归 00", "RCO 进位同步使能高位片"),
                F("状态转移", "小时 H(t+1) = (H(t) + 1) mod 24", "双片 74LS160 同步级联"),
                F("译码复位", "LD' = (十位=2 且 个位=3)? 0 : 1", "检测 23 后下一拍置 00"),
            ],
            "triggerFeedback": [
                TF("每个时钟上升沿", "个位加 1；个位由 9 变 0 时向十位进位"),
                TF("显示到达 23 后的下一个时钟沿", "译码门触发同步置数，显示回绕到 00"),
                TF("拨动清零/使能开关", "计数器清零或暂停，两位数码管保持当前值"),
            ],
        }

    if cid.startswith("dig-03-"):
        logic = ("两片 74LS90 异步级联构成 00~59 六十进制计数：个位片接成 8421 BCD 十进制（0~9），"
                 "其高位 Q3 下降沿作为十位片时钟；十位片通过反馈清零接成六进制（0~5），两片输出分别驱动 BCD 数码管显示十位与个位。")
        return {
            "logicAnalysis": logic,
            "formulas": [
                F("模值", "个位模 10 × 十位模 6 ⇒ M = 60（00~59）", "级联计数"),
                F("分频关系", "f_个位 = f_clk / 10；f_十位 = f_clk / 60", "Q3 下降沿驱动十位"),
                F("BCD 显示", "显示值 = 10·B + A，A∈0..9，B∈0..5", "两位 BCD 数码管"),
            ],
            "triggerFeedback": [
                TF("每 10 个时钟脉冲", "个位 9→0，Q3 下降沿使十位加 1"),
                TF("显示到 59 后下一个脉冲", "十位反馈清零回 0，数码管整体回绕到 00"),
                TF("运行中观察个位/十位数码管", "两片分别按 BCD 码显示 00~59 循环"),
            ],
        }

    if cid.startswith("dig-16-"):
        return {
            "logicAnalysis": ("74LS192 是双时钟十进制同步可逆计数器：UP 端输入脉冲时递增、DN 端输入脉冲时递减，另一时钟端须保持高电平。"
                              "SW1 将 3 Hz 时钟切换到 UP 或 DN 并配合双 4.7kΩ 上拉电阻保证无效端为高；TCU/TCD 输出进位/借位脉冲用于多片级联。"),
            "formulas": [
                F("模值", "M = 10（8421 BCD 0000~1001）", "十进制可逆计数"),
                F("状态转移", "UP↑：Q+1（mod 10）；DN↑：Q−1（mod 10）", "另一时钟保持高电平"),
                F("级联条件", "TCU/TCD 在终端状态输出低脉冲", "可扩展多位十进制"),
            ],
            "triggerFeedback": [
                TF("SW1 拨向 UP 侧", "3 Hz 脉冲进入 UP，数码管递增 0→9→0 循环"),
                TF("SW1 拨向 DN 侧", "3 Hz 脉冲进入 DN，数码管递减 9→0→9 循环"),
                TF("计数到 9（加）或 0（减）", "TCU 或 TCD 进位/借位探针产生低脉冲，指示级联点"),
            ],
        }
    if cid.startswith("dig-50-"):
        return {
            "logicAnalysis": meta["summary"] + " 74LS192 的 UP 与 DN 不能同时为有效脉冲，SW1 与上拉电阻保证另一时钟端静态为高。",
            "formulas": [
                F("模值", "M = 16（四位二进制 0000~1111）", "74LS193 双时钟可逆计数"),
                F("状态转移", "UP↑：Q+1（mod 16）；DN↑：Q−1（mod 16）", "方向由当前有效时钟决定"),
                F("级联", "TCU/TCD 低脉冲作高位时钟", "可扩展至 8 位"),
            ],
            "triggerFeedback": [
                TF("SW1 切换到加计数时钟端", "输出随脉冲递增 0000→1111→0000"),
                TF("SW1 切换到减计数时钟端", "输出随脉冲递减 1111→0000→1111"),
                TF("到达 15 或 0", "对应进位/借位输出产生低脉冲"),
            ],
        }

    # ---- 74LS85 comparator families
    if re.search(r"ls85|comparator-74ls85", cid):
        if "threshold" in cid:
            t = int(re.search(r"threshold-(\d+)", cid).group(1))
            logic = (f"74LS85 把拨码开关输入的 4 位无符号数 A（0~15）与固定阈值 B={t}（{t:04b}₂）逐位比较，"
                     f"从高位到低位判断大小并输出 A>B、A=B、A<B 三个互斥结果。"
                     f"级联输入按单片模式接 I(A=B)=1、I(A>B)=I(A<B)=0，使比较结果只由当前 A 与 B 决定。")
            formulas = [
                F("阈值比较", f"A = Σ Ai·2^i（0~15）；B = {t} = {t:04b}₂", "4 位无符号数"),
                F("输出判别", f"A > {t} ⇒ 绿灯亮；A = {t} ⇒ 黄灯亮；A < {t} ⇒ 红灯亮", "三路输出互斥"),
                F("相等条件", "A = B ⇔ A3=B3, A2=B2, A1=B1, A0=B0", "各位全部相同"),
            ]
            if t == 0:
                formulas.append(F("边界说明", "A 为无符号数 ≥0，A<0 永不成立 ⇒ 红灯恒灭；A=0 黄灯亮，A>0 绿灯亮", "阈值取最小值的边界情形"))
                triggers = [
                    TF("拨动 A 开关使 A = 0（0000₂）", "黄灯亮、绿灯/红灯灭，A=B 输出高"),
                    TF("拨动 A 开关使 A = 1~15（>0 任意值）", "绿灯亮、黄/红灯灭，A>B 输出高"),
                    TF("观察红灯支路", "由于 A<0 不可能出现，红灯始终不亮（边界特性）"),
                ]
            elif t == 15:
                formulas.append(F("边界说明", "A 为 4 位无符号数 ≤15，A>15 永不成立 ⇒ 绿灯恒灭；A=15 黄灯亮，A<15 红灯亮", "阈值取最大值的边界情形"))
                triggers = [
                    TF("拨动 A 开关使 A = 15（1111₂）", "黄灯亮、红/绿灯灭，A=B 输出高"),
                    TF("拨动 A 开关使 A = 0~14（<15 任意值）", "红灯亮、黄/绿灯灭，A<B 输出高"),
                    TF("观察绿灯支路", "由于 A>15 不可能出现，绿灯始终不亮（边界特性）"),
                ]
            else:
                triggers = [
                    TF(f"拨动 A 开关使 A > {t}", "绿灯亮、黄/红灯灭，A>B 输出高"),
                    TF(f"拨动 A 开关使 A = {t}", "黄灯亮，A=B 输出高"),
                    TF(f"拨动 A 开关使 A < {t}", "红灯亮，A<B 输出高"),
                ]
        else:
            logic = (meta["summary"] + " 74LS85 从最高位开始逐位比较两组四位二进制数，仅当高位全相等时才由低位决定大小。")
            formulas = [
                F("比较输出", "A>B、A=B、A<B 三路输出互斥且优先级由高位决定", "级联输入固定为单片模式"),
                F("相等条件", "A=B ⇔ Ai=Bi（i=0..3）", "四位逐位相等"),
                F("LED 指示", "红=A<B，黄=A=B，绿=A>B", "三色 LED 实时显示"),
            ]
            triggers = [
                TF("拨动 A/B 任意一位开关", "三色 LED 与探针立即更新比较结果（组合逻辑）"),
                TF("A>B、A=B、A<B 三种情况", "分别只有绿、黄、红一路 LED 点亮"),
                TF("级联输入保持标准配置", "结果仅取决于当前 A、B 数值"),
            ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # ---- 74LS157 bus mux
    if "ls157" in cid:
        mm = re.search(r"bus-([01]{4})-([01]{4})", cid)
        a_bus, b_bus = (mm.group(1), mm.group(2)) if mm else ("1010", "0101")
        ds = re.search(r"默认\s*SEL=(\d)、~E=(\d)", sub + " " + summ)
        sel0, en0 = (ds.group(1), ds.group(2)) if ds else ("0", "0")
        logic = (f"74LS157 内含四路 2 选 1 数据选择器，四路共用选择端 SEL 和低有效使能端 ~E。"
                 f"本电路 A 总线默认 {a_bus}₂、B 总线默认 {b_bus}₂（每位也可独立拨动），"
                 f"当 ~E=0 时输出 Y = A（SEL=0）或 Y = B（SEL=1）；当 ~E=1 时四路输出被强制为 0，实现总线隔离。")
        formulas = [
            F("选择方程", "Yi = ~E·(SEL'·Ai + SEL·Bi)", "i = 0..3，四路共用 SEL/~E"),
            F("当前默认值", f"A={a_bus}₂({int(a_bus,2)})，B={b_bus}₂({int(b_bus,2)})，默认 SEL={sel0}、~E={en0}", "初始开关状态"),
            F("禁止态", "~E=1 ⇒ Y3Y2Y1Y0 = 0000₂", "输出与 A/B 无关"),
        ]
        def exp_out(sel, en):
            if en == "1":
                return "0000₂"
            return a_bus if sel == "0" else b_bus
        triggers = [
            TF("拨动 SEL 在 0 与 1 之间切换（~E=0）", f"输出总线在 A={a_bus}₂ 与 B={b_bus}₂ 之间切换"),
            TF("拨动 ~E 使能开关到 1", "四路输出全部被封锁为 0，探针/指示灯熄灭"),
            TF("拨动某一路 Ai/Bi 开关", "仅当该路被选中且使能有效时，对应 Yi 跟随变化"),
            TF(f"当前默认状态（SEL={sel0}, ~E={en0}）", f"输出 Y = {exp_out(sel0, en0)}₂"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "decoder-138" in cid:
        logic = (summ + " 使能条件为 E1=1 且 E2'=E3'=0；禁止时所有输出 ~Y0~~Y7 均为高电平。")
        formulas = [
            F("译码方程", "~Yi = 0 当 E1·~E2·~E3=1 且 CBA=i；否则 ~Yi=1", "低有效独热输出"),
            F("使能条件", "使能有效 ⇔ E1=1 且 ~E2=0 且 ~E3=0", "任一条件不满足则禁止"),
            F("地址权重", "地址值 = 4·C + 2·B + A（A 为最低位）", "对应 ~Y0~~Y7 中唯一低电平"),
        ]
        triggers = [
            TF("拨动地址开关改变 C/B/A", "唯一对应的 ~Yi 变低（0），其余七路保持高（1）"),
            TF("拨动 ~E2 使能开关到禁止电平（~E2=1）", "全部输出 ~Y0~~Y7 变高，无选中通道"),
            TF("使能有效且地址回到默认值", "默认地址对应的那一路低电平探针点亮"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if cid.startswith("dig-04-"):
        logic = ("四路选手按键分别接 74LS175 四个 D 触发器的 D 输入，公共时钟由门控逻辑提供。主持人清零后 S=0 解除封锁，"
                 "第一位按下按键的选手使对应 D=1，在时钟/门控作用下锁存到 Q 输出并点亮自己的 LED，同时 Q 经 74LS20 与非门反馈封锁后续时钟，"
                 "其余选手再按也不会改变状态，直到主持人复位。")
        formulas = [
            F("抢答锁存", "Q_i(t+) = D_i（仅最先有效者被时钟捕获）；Q_i=1 点亮 LED", "74LS175 四 D 触发器"),
            F("封锁条件", "LOCK = ~(Q1·Q2·Q3·Q4)' 反馈封锁时钟", "任一路抢中后禁止再翻转"),
            F("优先级", "响应时间最早的按键获胜，与按键编号无关", "硬件先到先得"),
        ]
        triggers = [
            TF("主持人复位 S=0 后放开", "四路 Q 清零、LED 全灭，门控解除等待抢答"),
            TF("某选手最先按下按钮", "对应 LED 点亮，封锁逻辑立即禁止其余三路再抢"),
            TF("封锁期间其他选手按键", "输出状态保持不变，无效"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if cid.startswith("dig-06-"):
        return {
            "logicAnalysis": ("74LS194 设为右移模式（S1S0=01），末级 Q3 经 74LS04 反相后反馈到右移串行输入 SR=~Q3，构成扭环形（Johnson）计数器。"
                              "从 0000 起依次移入 1，经过 1111 后再移入 0，共 8 个有效状态后回到起点。"),
            "formulas": [
                F("反馈方程", "SR = ~Q3；Q(next) = {SR, Q3, Q2, Q1}", "右移模式 S1S0=01"),
                F("状态数", "N = 2n = 2×4 = 8", "n 位 Johnson 计数器"),
                F("分频比", "f_Q3 = f_clk / 8", "每 8 个时钟完成一个循环"),
            ],
            "triggerFeedback": [
                TF("每个时钟上升沿（S1S0=01）", "寄存器右移一位，序列 0000→1000→1100→…→1111→0111→…→0000"),
                TF("Q3 由 0 变 1 或由 1 变 0", "反馈输入 SR 随 ~Q3 翻转，决定下一拍移入 0 还是 1"),
                TF("观察 Q0~Q3 探针", "四位依次出现流水波浪状态，共 8 拍循环"),
            ],
        }
    if cid.startswith("dig-13-"):
        return {
            "logicAnalysis": ("四位 74LS74 D 触发器级联移位，反馈端 D0 = ~Q0·~Q1·~Q2 由 74LS10 与 74LS04 实现。"
                              "正常工作时只有一位为 1，独热码 1000→0100→0010→0001 循环；若上电落入 0000，反馈 D0=1 在下一拍把它推入 1000，"
                              "从而消除全零死锁，实现自启动。"),
            "formulas": [
                F("反馈逻辑", "D0 = ~Q0·~Q1·~Q2；D1=Q0，D2=Q1，D3=Q2", "移位 + 自启动反馈"),
                F("有效状态", "1000→0100→0010→0001→1000（4 拍独热循环）", "每拍仅一位为 1"),
                F("自启动", "Q=0000 ⇒ D0=1 ⇒ 下一拍进入 1000", "不会卡死在全零"),
            ],
            "triggerFeedback": [
                TF("每个时钟上升沿", "独热 1 向下一级移位，LED/探针指示当前节拍"),
                TF("上电处于 0000 非法态", "反馈 D0=1，下一个时钟自动进入 1000 正常循环"),
                TF("观察 Q0~Q3", "依次循环 1000、0100、0010、0001 四相节拍"),
            ],
        }
    if cid.startswith("dig-14-"):
        return {
            "logicAnalysis": ("74LS148 是 8 线-3 线优先编码器，输入 I0~I7 与输出均低有效。EI 接地常使能，"
                              "当多个请求同时有效时，编号最高（优先级最高）的输入抢占编码，输出其反码 ~A2~A1~A0；~GS=0 表示有有效请求，~EO 用于多片扩展。"),
            "formulas": [
                F("优先级", "I7 > I6 > … > I1 > I0", "高位请求自动抢占"),
                F("编码输出", "~A2~A1~A0 = 最高有效输入编号的反码（低有效）", "如 I5 有效输出 ~101"),
                F("状态标志", "~GS=0 表示至少一路请求有效；无请求时 ~GS=1、~EO=0", "用于中断判别"),
            ],
            "triggerFeedback": [
                TF("仅 I1 有效（低电平）", "~GS=0，输出 I1 编号的反码"),
                TF("同时 I3 与 I5 有效", "I5 优先级更高，输出 I5 的反码，I3 被屏蔽"),
                TF("所有输入均无效（高电平）", "~GS=1、各输出高，表示无请求"),
            ],
        }
    if cid.startswith("dig-17-"):
        return {
            "logicAnalysis": ("74LS161 的低三位 Q2Q1Q0 作为 74LS151 的地址 A2A1A0，每来一个时钟地址从 000 递增到 111，"
                              "数据端 X0~X7 按目标序列 10110010 固定接 1 或 0；74LS151 将当前地址选中的数据直接送到输出，"
                              "因此每 8 个时钟循环输出一遍 10110010。"),
            "formulas": [
                F("序列长度", "N = 8 位，f_out = f_clk / 8", "计数器低 3 位作地址"),
                F("输出方程", "Y(t) = X[Q2Q1Q0(t)]，X = 1,0,1,1,0,0,1,0", "X0~X7 固定接 VCC/GND"),
                F("地址周期", "Q2Q1Q0：000→001→…→111→000", "74LS161 低三位"),
            ],
            "triggerFeedback": [
                TF("每个时钟上升沿", "地址加 1，输出切换到下一位序列值"),
                TF("地址为 0/2/3/6", "选中 Xi=1，输出探针高、绿灯亮"),
                TF("地址为 1/4/5/7", "选中 Xi=0，输出探针低、绿灯灭，8 拍后重复"),
            ],
        }
    if cid.startswith("dig-09-"):
        return {
            "logicAnalysis": ("74LS48 接收 4 位 8421 BCD 码 D/C/B/A，经内部组合译码产生 a~g 七段高有效驱动，点亮共阴极数码管对应字符 0~9。"
                              "LT、RBI、BI/RBO 按正常显示规范接高电平，不启用试灯、灭零或强制灭灯；字段串联限流电阻防止过流。"),
            "formulas": [
                F("输入范围", "DCBA ∈ 0000~1001 ⇒ 显示 0~9", "非法码 1010~1111 按芯片真值显示特殊符号"),
                F("段电流", "I_seg ≈ (VOH − V_F − VOL)/(R_limit)", "74LS48 输出经限流电阻驱动共阴段"),
                F("译码关系", "seg = f(D,C,B,A)（7 路组合逻辑输出）", "内建上拉适合共阴数码管"),
            ],
            "triggerFeedback": [
                TF("拨动输入开关改变 BCD 码", "数码管立即显示对应十进制数字"),
                TF("输入 0000~1001 范围内任意码", "a~g 段按标准字形点亮"),
                TF("LT/RBI/BI 保持高电平", "试灯、灭零、灭灯功能不动作，显示正常"),
            ],
        }
    if cid.startswith("dig-54-"):
        return {
            "logicAnalysis": ("74LS280 是 9 位奇偶校验器/发生器，本电路取 D0~D3 四位数据输入，其余高位接 0。"
                              "内部异或树统计输入中 1 的个数：EVEN 输出在偶数个 1 时为 1（偶校验），ODD 输出在奇数个 1 时为 1（奇校验），两输出互补。"),
            "formulas": [
                F("偶校验", "EVEN = ~(D3⊕D2⊕D1⊕D0)", "输入含偶数个 1 时为高"),
                F("奇校验", "ODD = D3⊕D2⊕D1⊕D0", "输入含奇数个 1 时为高"),
                F("互补关系", "EVEN = ~ODD", "两标志永远相反"),
            ],
            "triggerFeedback": [
                TF("翻转任意一位 D 输入开关", "输入中 1 的个数奇偶性改变，EVEN 与 ODD 同时翻转"),
                TF("输入含奇数个 1（如 0001）", "ODD=1、EVEN=0"),
                TF("输入含偶数个 1（如 0011）", "EVEN=1、ODD=0"),
            ],
        }
    if cid.startswith("dig-53-"):
        return {
            "logicAnalysis": ("74LS157 四路 2 选 1 选择器共用选择端 A/~B：A=1010、B=0101 分别接两组输入总线，输出 Y1~Y4 由选择端决定跟随 A 总线还是 B 总线，~E 需有效（低）。"),
            "formulas": [
                F("选择方程", "Y = (~E=0 时) (SEL=0 ? A : B)；SEL=1 时选择 ~B 通道", "四路共用选择端"),
                F("两组数据", "A = 1010₂，B = 0101₂，逐位互补", "默认输入总线"),
                F("禁止态", "~E=1 ⇒ Y1~Y4 = 0000₂", "总线高阻/全零隔离"),
            ],
            "triggerFeedback": [
                TF("点击选择开关切换 SEL", "输出总线在 1010 与 0101 之间整体翻转"),
                TF("使能端 ~E=0", "输出跟随被选总线"),
                TF("使能端 ~E=1", "四路输出全部为 0"),
            ],
        }

    # ---- 74LS90 family
    if cid.startswith("dig-232-"):
        return {
            "logicAnalysis": ("74LS90 是异步二-五-十进制计数器，内部含二分频（CKA→Q0）与五分频（CKB→Q3Q2Q1）两部分。"
                              "本电路外部 3 Hz 时钟从 CKA 输入，再把 Q0 接到 CKB，级联成 8421 BCD 十进制计数器，Q3Q2Q1Q0 按 0000~1001 循环。"),
            "formulas": [
                F("模值", "M = 10（8421 BCD 0000~1001）", "Q0 接 CKB 标准接法"),
                F("分频关系", "f_Q0 = f_clk / 2；f_Q3 = f_clk / 10", "异步级联"),
                F("状态编码", "Q3Q2Q1Q0 = BCD 0~9", "Q3 为最高位"),
            ],
            "triggerFeedback": [
                TF("每个时钟下降沿（CKA）", "计数值加 1，四路探针按 8421 二进制更新"),
                TF("计数由 9 回到 0", "Q0~Q3 全部翻转回初始态，完成一个十进制周期"),
                TF("R0/R9 清零端保持接地", "不清零、不置 9，持续十进制计数"),
            ],
        }
    if cid.startswith("dig-233-"):
        return {
            "logicAnalysis": ("74LS90 计数到 6（0110₂）瞬间，Q2 与 Q1 同时为高，分别反馈到高电平有效的异步清零端 R0(1)、R0(2)，"
                              "立即把计数器清回 0000，因此稳定循环状态只有 0~5 共六个。反馈清零法会在 6 态短暂停留形成窄毛刺，但仿真/显示稳定为六进制。"),
            "formulas": [
                F("清零条件", "R01·R02 = Q2·Q1 = 1（状态 6）⇒ 立即清零", "74LS90 异步清零"),
                F("有效状态", "0→1→2→3→4→5→0，M = 6", "0~5 六进制循环"),
                F("分频比", "f_out = f_clk / 6", "Q2 输出为六分频"),
            ],
            "triggerFeedback": [
                TF("时钟脉冲使状态从 5 变 6", "Q2、Q1 同时为高触发 R0 清零端，输出瞬间回到 0000"),
                TF("正常运行观察探针", "只在 000~101（0~5）六个状态循环"),
                TF("复位/清零端状态", "由 Q2、Q1 反馈自动产生短清零脉冲"),
            ],
        }
    if cid.startswith("dig-234-"):
        return {
            "logicAnalysis": ("74LS90 内部五分频链由 CKB 驱动 Q1、Q2、Q3（Q0 不参与），本电路把时钟直接送入 CKB、CKA 接地，"
                              "使内部模 5 计数器独立工作，输出 Q3Q2Q1 按 000→001→010→011→100 五个状态循环。"),
            "formulas": [
                F("模值", "M = 5（状态 000~100）", "74LS90 内部五分频"),
                F("分频比", "f_Q3 = f_clk / 5", "Q3 为五分频输出"),
                F("计数序列", "Q3Q2Q1：0→1→2→3→4→0", "CKA 接地、时钟入 CKB"),
            ],
            "triggerFeedback": [
                TF("每个时钟脉冲输入 CKB", "Q1/Q2/Q3 按 000→100 的五状态序列递增"),
                TF("状态达到 100（4）后下一脉冲", "回到 000，完成五分频循环"),
                TF("观察 Q1~Q3 探针", "只出现 000、001、010、011、100 五种状态"),
            ],
        }

    # ---- 74LS194 shift variants
    if "shift194" in cid:
        bits = re.search(r"D3~D0=([01]{4})", summ)
        data = bits.group(1) if bits else "0000"
        ms = re.search(r"S0=(\d)、S1=(\d)", summ)
        s0, s1 = (ms.group(1), ms.group(2)) if ms else ("0", "1")
        logic = (f"74LS194 四位双向通用移位寄存器由 S1、S0 选择工作模式：11 并行装载、01 右移、10 左移、00 保持。"
                 f"本电路预置数据 D3~D0={data}₂，当前开关 S1S0={s1}{s0}，串行输入 SR/SL 及模式端均可由开关拨动，"
                 f"每个时钟上升沿按所选模式更新 Q3~Q0 并送逻辑探针。")
        formulas = [
            F("模式表", "S1S0=11 装载 D；01 右移（Q3←SR）；10 左移（Q0←SL）；00 保持", "74LS194 真值表"),
            F("当前预置", f"D3D2D1D0 = {data}₂", "并行输入"),
            F("移位关系", "右移：Q(t+1) = {SR, Q3, Q2, Q1}；左移：Q(t+1) = {Q2, Q1, Q0, SL}", "时钟上升沿生效"),
        ]
        triggers = [
            TF("S1S0 拨到 11 并给时钟上升沿", f"输出 Q3~Q0 并行装载为 D={data}₂"),
            TF("S1S0 拨到 01（右移）并改变 SR", "每个时钟上升沿数据右移一位，SR 从 Q3 移入"),
            TF("S1S0 拨到 10（左移）并改变 SL", "每个时钟上升沿数据左移一位，SL 从 Q0 移入；S1S0=00 时保持不变"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # ---- 74LS175 registers
    if "ls175" in cid:
        pat = re.search(r"D3~D0=([01]{4})", summ)
        data = pat.group(1) if pat else "0000"
        fclk = re.search(r"CLOCK（([\d.]+Hz)）", summ)
        fk = fclk.group(1) if fclk else "2Hz"
        logic = (f"74LS175 内含四个边沿 D 触发器，共用时钟 CLK 和低有效异步清零 MR。本电路 D3~D0 由开关设为 {data}₂，"
                 f"时钟为 {fk}；CLOCK 有效沿到来时四位输入被同时锁存到 Q3~Q0，Q 与 ~Q 输出互补。MR 低电平时不受时钟控制立即把 Q 清零。")
        formulas = [
            F("同步锁存", "CLK↑：Q3Q2Q1Q0 ← D3D2D1D0（同时写入四位）", f"预置 D={data}₂，时钟 {fk}"),
            F("异步清零", "~MR=0 ⇒ Q3~Q0 = 0000（立即，不等时钟）", "MR 低有效"),
            F("互补输出", "~Qi = Qi'", "差分/反相探针观测"),
        ]
        triggers = [
            TF(f"时钟 {fk} 有效沿到来", f"输入 {data}₂ 被锁存到 Q3~Q0，探针更新"),
            TF("拨动 ~CLR 使 MR=0", "四位输出立即清零，与时钟无关"),
            TF("MR 恢复高电平后改变 D 输入", "在下一个有效时钟沿前输出保持原值，时钟沿后才更新"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # ---- JK / D flip-flops
    if cid.startswith("dig-220-"):
        return {
            "logicAnalysis": ("74LS112 是下降沿触发双 JK 触发器，J、K 由独立开关设定，S/R 异步端接高无效。"
                              "每个时钟下降沿根据 J/K 组合执行：J=K=0 保持、J=0 K=1 置 0、J=1 K=0 置 1、J=K=1 翻转。"),
            "formulas": [
                F("特性方程", "Q(t+1) = J·Q' + K'·Q（CLK↓ 时采样）", "JK 触发器状态方程"),
                F("功能表", "JK=00 保持；01 置 0；10 置 1；11 翻转", "异步 S/R 均接高无效"),
                F("互补输出", "~Q = Q'", "两路探针同时观测"),
            ],
            "triggerFeedback": [
                TF("设 J=0, K=0 后给时钟下降沿", "Q 保持原状态不变"),
                TF("设 J=1, K=0（或 J=0, K=1）后给下降沿", "Q 被置 1（或清 0）"),
                TF("设 J=K=1 后给下降沿", "Q 翻转，~Q 同步取反"),
            ],
        }
    if "jk" in cid and ("div2" in cid or "div4" in cid or cid.startswith("dig-51-")):
        hz = num(sub + " " + summ, r"([\d.]+)\s*Hz", None)
        div = 2 if "div2" in cid or cid.startswith("dig-217") or cid.startswith("dig-218") or cid.startswith("dig-219") else 4
        detail = f"输入时钟 {fmt(hz)} Hz 经二分频后 Q 输出约 {fmt(hz / 2)} Hz" if hz else "输入时钟二分频"
        return {
            "logicAnalysis": (meta["summary"] + " J=K=1 时每个时钟下降沿 Q 翻转一次，因此 Q 输出周期为时钟的 2 倍；"
                              "多级 T' 触发器把前级 Q 接后级时钟即可实现 2、4 分频。"),
            "formulas": [
                F("翻转特性", "J=K=1 ⇒ Q(t+1) = Q'(t)（CLK↓）", "T' 触发器接法"),
                F("二分频", "f_Q = f_clk / 2；T_Q = 2·T_clk", detail),
                F("四分频" if div == 4 else "占空比", "f_Q2 = f_clk / 4（两级级联）" if div == 4 else "占空比 50%，Q 与 ~Q 互补", "下降沿触发"),
            ],
            "triggerFeedback": [
                TF("时钟下降沿到来", "Q 翻转一次、~Q 取反，输出频率减半"),
                TF("继续输入时钟" if div == 2 else "观察两级输出 Q0/Q1", f"Q 输出约 {fmt(hz / 2) if hz else 'f/2'} Hz" if div == 2 else "第二级输出约 f/4，同时可看 f/2 与 f/4"),
                TF("S/R 保持高电平", "异步端无效，分频连续进行"),
            ],
        }
    if re.search(r"dig-22[1-4]-", cid):
        hz = num(sub + " " + summ, r"([\d.]+)\s*Hz", None)
        if "div2" in cid:
            logic = ("74LS74 是上升沿 D 触发器，本电路把反相输出 ~Q 直接反馈到 D 端（D=~Q），使每个时钟有效沿 Q 都取反，构成 T' 触发器实现二分频。")
            formulas = [
                F("反馈连接", "D = ~Q ⇒ Q(t+1) = ~Q(t)（CLK↑）", "T' 二分频"),
                F("分频关系", "f_Q = f_clk / 2" + (f" = {fmt(hz)} / 2 = {fmt(hz / 2)} Hz" if hz else ""), "Q 为对称方波"),
                F("互补", "~Q = Q'", "双探针观测"),
            ]
            triggers = [
                TF("每个时钟上升沿", "Q 取反一次，输出频率为时钟的一半"),
                TF("观察 Q 与 ~Q 探针", "两路始终互补，每来一个有效沿同时翻转"),
                TF("时钟频率变化" if hz else "继续运行", f"输出跟随变为 f/2（当前约 {fmt(hz / 2)} Hz）" if hz else "Q 频率始终等于输入的一半"),
            ]
        else:
            logic = (meta["summary"] + " D 端与低有效异步清零 ~CLR 由开关控制：~CLR=0 时 Q 立即清零；~CLR=1 后，"
                     "Q 只在时钟有效沿采样 D 端电平并更新，~Q 始终与 Q 互补。")
            formulas = [
                F("特性方程", "CLK↑：Q(t+1)=D；~CLR=0：Q=0（异步立即）", "清零优先于时钟"),
                F("Q 与 ~Q", "~Q = Q'", "互补探针"),
                F("恢复过程", "~CLR 由 0→1 后，下一次时钟沿才重新写入 D", "清零释放不立即置位"),
            ]
            triggers = [
                TF("拨动 ~CLR=0", "Q 立即变为 0、~Q 变为 1，无需等待时钟"),
                TF("~CLR 恢复 1 并设置 D=1/0", "输出保持清零后的值直到下一个时钟有效沿"),
                TF("时钟有效沿到来", "Q 采样并锁存 D 端电平，~Q 同步取反"),
            ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # ---- special exact digital circuits
    special = DIG_SPECIAL.get(cid)
    if special:
        return special

    return None


DIG_SPECIAL: dict[str, dict] = {
    "dig-01-nand-to-xor": {
        "logicAnalysis": "仅用一片 74LS00 的四个二输入与非门：前两个门分别把 A、B 与中间的 NAND(A,B) 再与非，最后一级与非合并，得到 (A·(AB)')' 与 (B·(AB)')' 的与非，逻辑化简后即 A⊕B。任何一个输入变化都会沿两级门传播到输出。",
        "formulas": [F("异或表达式", "Y = A⊕B = A·B' + A'·B", "四与非门实现"), F("与非形式", "Y = NAND( NAND(A, NAND(A,B)), NAND(B, NAND(A,B)) )", "74LS00 四级映射"), F("真值", "A=B ⇒ Y=0；A≠B ⇒ Y=1", "全 4 组输入验证")],
        "triggerFeedback": [TF("拨动 A、B 为 00 或 11", "输出探针 Y=0"), TF("拨动 A、B 为 01 或 10", "输出探针 Y=1"), TF("同时翻转一位输入", "信号经级联与非门传播，输出立即按异或更新")],
    },
    "dig-18-nand-to-not": {
        "logicAnalysis": "把二输入与非门的两个输入短接后接同一信号 A，则 Y = ~(A·A) = ~A；这是与非门作为通用逻辑门实现反相的基本接法。",
        "formulas": [F("反相关系", "Y = ~(A·A) = A'", "双输入短接"), F("真值", "A=0 ⇒ Y=1；A=1 ⇒ Y=0", "单输入反相")],
        "triggerFeedback": [TF("A 开关置 1", "输出探针 Y=0"), TF("A 开关置 0", "输出探针 Y=1")],
    },
    "dig-19-nand-to-and": {
        "logicAnalysis": "前级与非门产生 (A·B)'，后级与非门两输入短接当作反相器，二次取反得到 Y = (A·B)'' = A·B。",
        "formulas": [F("与关系", "Y = (A·B)'' = A·B", "两级 74LS00"), F("真值", "仅 A=B=1 时 Y=1", "其余输出 0")],
        "triggerFeedback": [TF("A=1 且 B=1", "输出探针 Y=1"), TF("A、B 任一为 0", "输出探针 Y=0")],
    },
    "dig-20-nand-to-or": {
        "logicAnalysis": "先分别用两只输入短接的与非门得到 A'、B'，再送入第三只与非门：Y = (A'·B')' = A+B（德摩根定律）。",
        "formulas": [F("或关系", "Y = (A'·B')' = A+B", "三只 74LS00"), F("真值", "任一输入为 1 则 Y=1，仅 00 时 Y=0", "德摩根验证")],
        "triggerFeedback": [TF("A=0、B=0", "输出 Y=0"), TF("A 或 B 任一置 1", "输出 Y=1")],
    },
    "dig-21-nand-to-nor": {
        "logicAnalysis": "用前级与非门分别取反得到 A'、B'，再用与非门等效反相器合成，最终实现 Y = ~(A+B)；全部由 74LS00 完成。",
        "formulas": [F("或非关系", "Y = ~(A+B) = A'·B'", "四只 74LS00"), F("真值", "仅 A=B=0 时 Y=1", "有 1 即输出 0")],
        "triggerFeedback": [TF("A=0、B=0", "输出 Y=1"), TF("A、B 任一为 1", "输出 Y=0")],
    },
    "dig-22-nor-to-not": {
        "logicAnalysis": "二输入或非门两输入短接接 A，则 Y = ~(A+A) = ~A，用 74LS02 实现反相。",
        "formulas": [F("反相关系", "Y = ~(A+A) = A'", "双输入短接"), F("真值", "A=0⇒Y=1；A=1⇒Y=0", "单输入")],
        "triggerFeedback": [TF("A=1", "输出 Y=0"), TF("A=0", "输出 Y=1")],
    },
    "dig-23-nor-to-or": {
        "logicAnalysis": "前级或非门得到 (A+B)'，后级或非门短接输入再取反，得 Y = (A+B)'' = A+B。",
        "formulas": [F("或关系", "Y = ((A+B)')' = A+B", "两级 74LS02"), F("真值", "任一输入 1 ⇒ Y=1", "仅 00 出 0")],
        "triggerFeedback": [TF("A、B 任一置 1", "输出 Y=1"), TF("A=B=0", "输出 Y=0")],
    },
    "dig-24-nor-to-and": {
        "logicAnalysis": "由德摩根对偶律：先分别用或非门取反得 A'、B'，再或非合并：Y = (A'+B')' = A·B。",
        "formulas": [F("与关系", "Y = (A'+B')' = A·B", "三只 74LS02"), F("真值", "仅 A=B=1 时 Y=1", "其余为 0")],
        "triggerFeedback": [TF("A=1、B=1", "输出 Y=1"), TF("任一输入为 0", "输出 Y=0")],
    },
    "dig-07-mux-74ls151-majority": _mux_analysis({"id": "dig-07"}, [3, 5, 6, 7]),
    "dig-08-half-full-adder": {
        "logicAnalysis": "第一级半加器（74LS86 + 74LS08）计算 A⊕B 与 AB，第二级把半和 A⊕B 与 Cin 再相加得到本位和 S=A⊕B⊕Cin 与进位 (A⊕B)Cin，最后 74LS32 或门合并两路进位输出 Cout=AB+Cin(A⊕B)。",
        "formulas": [F("本位和", "S = A⊕B⊕Cin", "两级半加器"), F("进位输出", "Cout = A·B + Cin·(A⊕B)", "74LS32 汇总"), F("真值范围", "Σ 输入为 1 的个数：0/1 个 ⇒ S=该奇偶；≥2 ⇒ Cout=1", "8 组输入验证")],
        "triggerFeedback": [TF("Cin=0", "电路退化为半加器：S=A⊕B，Cout=AB"), TF("A=B=Cin=1", "S=1，Cout=1（1+1+1=11₂）"), TF("任意输入翻转", "S 与 Cout 立即按组合逻辑更新")],
    },
    "dig-25-xnor-74ls266": {
        "logicAnalysis": "74LS266 同或门对 A、B 做相等比较：相同时 Y=1，不同时 Y=0，是数字比较器与判等电路的基本单元。",
        "formulas": [F("同或", "Y = A⊙B = ~(A⊕B) = A·B + A'·B'", "74LS266"), F("真值", "A=B⇒Y=1；A≠B⇒Y=0", "一位相等判别")],
        "triggerFeedback": [TF("A、B 同时为 0 或同时为 1", "输出 Y=1"), TF("A、B 取值不同", "输出 Y=0")],
    },
    "dig-26-and3-74ls11": {
        "logicAnalysis": "74LS11 三输入与门对 A、B、C 做逻辑乘，只有三路输入全部为高时输出 Y=1。",
        "formulas": [F("与逻辑", "Y = A·B·C", "三输入与门"), F("真值", "仅 111 时 Y=1", "其余 7 组输出 0")],
        "triggerFeedback": [TF("A、B、C 全部置 1", "输出探针 Y=1"), TF("任一输入置 0", "输出探针 Y=0")],
    },
    "dig-27-nor3-74ls27": {
        "logicAnalysis": "74LS27 三输入或非门先对 A、B、C 做或，再取反，只有三路全为 0 时输出 Y=1（全零检测）。",
        "formulas": [F("或非逻辑", "Y = ~(A+B+C)", "三输入或非门"), F("真值", "仅 000 时 Y=1", "任一为 1 输出 0")],
        "triggerFeedback": [TF("A=B=C=0", "输出 Y=1"), TF("任一输入置 1", "输出 Y=0")],
    },
    "dig-52-decoder-74ls139": {
        "logicAnalysis": "74LS139 是双 2-4 线译码器之一，地址 A、B 与低有效使能 ~E 由开关控制。~E=0 时，地址 00/01/10/11 分别使 ~Y0/~Y1/~Y2/~Y3 唯一拉低；~E=1 时所有输出保持高电平。",
        "formulas": [F("译码", "~Yi = 0 当 ~E=0 且 BA=i；其余输出 1", "低有效独热"), F("地址", "i = 2B + A", "2 位地址对应 4 路"), F("禁止", "~E=1 ⇒ ~Y0~Y3 全为 1", "门控封锁")],
        "triggerFeedback": [TF("~E=0，切换 A/B 地址", "对应一路 ~Yi 变低，其余三路为高"), TF("~E 拨到 1", "四路输出全部为高，无选中通道"), TF("使能恢复 ~E=0", "输出重新按当前地址独热译码")],
    },
    "dig-55-inc-74ls283": {
        "logicAnalysis": "74LS283 的 B3~B0 全部接地（0），最低位进位 C0 接高电平（1），加法器执行 S = A + 0 + 1 = A + 1，无需任何额外门电路即可实现四位自增，是 CPU 程序计数器自增单元的雏形。",
        "formulas": [F("自增", "S = (A + 1) mod 16", "B=0000₂，C0=1"), F("进位", "C4=1 当 A=1111₂（15+1=16）", "溢出回绕 0")],
        "triggerFeedback": [TF("拨动 A 输入为任意值", "S 立即显示 A+1 的二进制结果"), TF("A=1111₂", "S 回绕 0000₂，C4=1 指示进位")],
    },
    "dig-66-half-adder": {
        "logicAnalysis": "异或门 74LS86 计算本位和 S=A⊕B，与门 74LS08 计算进位 C=A·B，两者并行组成一位半加器，无低位进位输入。",
        "formulas": [F("和数", "S = A⊕B", "74LS86"), F("进位", "C = A·B", "74LS08"), F("算术关系", "A + B = 2C + S", "0+0=0, 0+1=1, 1+0=1, 1+1=10₂")],
        "triggerFeedback": [TF("A=1、B=1", "S=0、C=1（进位点亮）"), TF("A、B 恰有一个为 1", "S=1、C=0"), TF("A=B=0", "S=0、C=0")],
    },
    "dig-67-half-subtractor": {
        "logicAnalysis": "差 D=A⊕B，借位 Bout=~A·B：仅当被减数 A=0、减数 B=1 时需要向高位借位。",
        "formulas": [F("差值", "D = A⊕B", "异或门"), F("借位", "Bout = A'·B", "非门 + 与门"), F("算术", "A − B = D − 2·Bout", "0−1 时借位 1")],
        "triggerFeedback": [TF("A=0、B=1", "D=1，Bout=1 借位亮"), TF("A=1、B=0", "D=1，Bout=0 不借位"), TF("A=B", "D=0，Bout=0")],
    },
    "dig-68-bin-to-gray3": {
        "logicAnalysis": "二进制到格雷码：最高位不变，其余每位为相邻两二进制位异或；两只 74LS86 完成 G1=B2⊕B1 与 G0=B1⊕B0 的组合转换。",
        "formulas": [F("变换式", "G2=B2；G1=B2⊕B1；G0=B1⊕B0", "Binary→Gray"), F("特点", "相邻两个输出码仅有 1 位变化", "降低翻转毛刺")],
        "triggerFeedback": [TF("拨动 B2/B1/B0 开关", "G2/G1/G0 探针立即输出对应格雷码"), TF("输入 011₂→100₂ 等跳变", "输出格雷码仅改变一位，无多位同时翻转")],
    },
    "dig-69-gray-to-bin3": {
        "logicAnalysis": "格雷码到二进制的逆变换：最高位直接保留，低位逐级异或还原；74LS86 级联实现 B2=G2，B1=B2⊕G1，B0=B1⊕G0。",
        "formulas": [F("逆变换", "B2=G2；B1=B2⊕G1；B0=B1⊕G0", "Gray→Binary"), F("级联", "每一位二进制等于本位及以上所有格雷位的异或", "异或链")],
        "triggerFeedback": [TF("拨动 G2/G1/G0 输入", "B2/B1/B0 立即还原为自然二进制码"), TF("依次改变一位格雷码", "二进制输出仅按权值跳变，与编码电路互逆")],
    },
    "dig-70-controlled-inv": {
        "logicAnalysis": "三只 74LS86 的异或门一端分别接 3 位数据，另一端共用控制信号 INV：利用 X⊕0=X、X⊕1=X'，实现可控直通/按位取反，是 ALU 补码加减法切换的核心。",
        "formulas": [F("单比特", "Yi = Xi⊕INV", "INV=0 直通、INV=1 取反"), F("整体", "INV=0：Y=X；INV=1：Y=~X", "3 位并行可控反相")],
        "triggerFeedback": [TF("INV=0", "三位数据原码直通到输出"), TF("INV=1", "输出变为三位按位取反（反码）")],
    },
    "dig-235-xor-3gate-4bit": {
        "logicAnalysis": "两级异或树对 A、B、C、D 依次异或：中间节点得到 A⊕B 与 C⊕D，再异或合并为 Y=A⊕B⊕C⊕D。输出为 1 表示输入中含奇数个 1，可作为四位奇校验位。",
        "formulas": [F("奇校验输出", "Y = A⊕B⊕C⊕D", "两级 74LS86 树"), F("奇偶性质", "输入含奇数个 1 ⇒ Y=1；偶数个 1 ⇒ Y=0", "校验位生成")],
        "triggerFeedback": [TF("四路输入中 1 的个数为奇数", "输出探针 Y=1"), TF("翻转任意一位输入", "Y 随奇偶性翻转"), TF("1 的个数为偶数", "输出 Y=0")],
    },
    "dig-236-xor-xnor-not": {
        "logicAnalysis": "异或门 74LS86 输出 A⊕B，后级 74LS04 反相得到 XNOR：Y=~(A⊕B)=A⊙B，输入相同时输出 1。",
        "formulas": [F("同或", "Y = ~(A⊕B) = A⊙B", "XOR + NOT"), F("真值", "A=B⇒Y=1；A≠B⇒Y=0", "一位判等")],
        "triggerFeedback": [TF("A=B", "输出 Y=1"), TF("A≠B", "输出 Y=0")],
    },
    "dig-237-eq2-74ls266": {
        "logicAnalysis": "两位分别用同或门比较得 E1=~(A1⊕B1)、E0=~(A0⊕B0)，再经 74LS08 与门合并：EQUAL=E1·E0，只有两位都相等时输出 1。",
        "formulas": [F("两位判等", "EQUAL = (A1⊙B1)·(A0⊙B0)", "双 XNOR + AND"), F("等价", "EQUAL=1 ⇔ A1B1 = A0B0", "两位完全相同")],
        "triggerFeedback": [TF("两位输入都对应相等", "EQUAL=1"), TF("任一位不相等", "EQUAL=0")],
    },
    "dig-238-nand4-xor": {
        "logicAnalysis": "四个二输入与非门按标准连接实现异或：中间门产生 NAND(A,B)，上下两门分别把 A、B 与该中间结果再与非，末级与非合并输出 A⊕B。",
        "formulas": [F("异或", "Y = A⊕B", "四与非门 74LS00"), F("与非展开", "Y = NAND(NAND(A,NAND(A,B)), NAND(B,NAND(A,B)))", "全与非实现")],
        "triggerFeedback": [TF("A≠B", "Y=1"), TF("A=B", "Y=0")],
    },
    "dig-239-nand5-xnor": {
        "logicAnalysis": "在四与非门 XOR 拓扑后增加一级与非反相器（两输入短接），把 A⊕B 取反得到同或 Y=~(A⊕B)，共五只 74LS00。",
        "formulas": [F("同或", "Y = ~(A⊕B) = A⊙B", "五与非门 74LS00"), F("真值", "A=B⇒Y=1；A≠B⇒Y=0", "一位判等")],
        "triggerFeedback": [TF("A=B", "Y=1"), TF("A≠B", "Y=0")],
    },
    "dig-240-and4-tree": {
        "logicAnalysis": "三片 74LS08 组成两级平衡与树：前级两个门分别算 A·B 与 C·D，末级与门合并 Y=ABCD。",
        "formulas": [F("四输入与", "Y = (A·B)·(C·D) = A·B·C·D", "两级与门树"), F("真值", "仅 1111 时 Y=1", "其余 15 组为 0")],
        "triggerFeedback": [TF("四路输入全部为 1", "输出 Y=1"), TF("任一输入为 0", "输出 Y=0")],
    },
    "dig-241-or4-tree": {
        "logicAnalysis": "三片 74LS32 组成树形或逻辑：Y=(A+B)+(C+D)=A+B+C+D，任一输入为 1 输出即高。",
        "formulas": [F("四输入或", "Y = A+B+C+D", "两级或门树"), F("真值", "仅 0000 时 Y=0", "其余 15 组为 1")],
        "triggerFeedback": [TF("任一输入为 1", "输出 Y=1"), TF("四路全 0", "输出 Y=0")],
    },
    "dig-242-majority3-tree": {
        "logicAnalysis": "多数表决：M=AB+C(A+B)，等价于 AB+BC+CA。74LS32 先算 A+B，74LS08 分别算 AB 与 C(A+B)，末级 74LS32 合并；三个输入中至少两个为 1 时输出 1。",
        "formulas": [F("多数表决", "M = AB + C(A+B) = AB+BC+CA", "三人表决器"), F("真值", "输入含 1 的个数 ≥2 ⇒ M=1", "Σm(3,5,6,7)")],
        "triggerFeedback": [TF("三人中两人或以上为 1", "输出 M=1"), TF("只有一人或无人为 1", "输出 M=0")],
    },
    "dig-243-full-adder-1bit": {
        "logicAnalysis": "两片 74LS86 串联求 S=A⊕B⊕Cin；A⊕B 与 Cin 经 74LS08 得到辅助进位，AB 经另一 74LS08 得到直接进位，两者经 74LS32 或门合成 Cout=AB+Cin(A⊕B)。",
        "formulas": [F("本位和", "S = A⊕B⊕Cin", "74LS86 级联"), F("进位", "Cout = AB + Cin·(A⊕B)", "74LS08 + 74LS32"), F("算术", "A+B+Cin = 2·Cout + S", "可级联多位")],
        "triggerFeedback": [TF("输入中 1 的个数为奇数", "S=1；为偶数 S=0"), TF("输入中至少两个 1", "Cout=1，向高位进位"), TF("三输入全 0", "S=0、Cout=0")],
    },
    "dig-244-bcd-invalid-detect": {
        "logicAnalysis": "8421 BCD 合法码为 0000~1001，输入落入 1010~1111 时非法。检测逻辑 F=B3B2+B3B1=B3(B2+B1)：最高位 B3=1 且低三位至少有一个 1 即判非法，10~15 全覆盖，8、9 合法不误报。",
        "formulas": [F("非法检测", "F = B3·B2 + B3·B1 = B3·(B2+B1)", "74LS 与/或门实现"), F("非法范围", "F=1 ⇔ B3B2B1B0 ∈ {1010~1111}", "Σm(10..15)"), F("合法范围", "F=0 ⇔ 0000~1001", "BCD 0~9")],
        "triggerFeedback": [TF("输入 1010~1111", "F=1 报警探针亮，合法码探针为 0"), TF("输入 0000~1001", "F=0，合法码指示正常"), TF("输入 1000 或 1001（8/9）", "B3=1 但 B2=B1=0，F 保持 0")],
    },
    "dig-245-priority-enc-4to2": {
        "logicAnalysis": "四路请求 I3>I2>I1 优先级（I0 隐含最低）：Y1=I3+I2，Y0=I3+~I2·I1。I3 有效时直接覆盖低位；I3=0、I2=1 时编码 10；I2、I3 均 0 时由 I1 编出 01。",
        "formulas": [F("编码输出", "Y1 = I3 + I2；Y0 = I3 + ~I2·I1", "I3 最高优先级"), F("优先级表", "I3→11，I2→10，I1→01，仅 I0→00", "多路同时有效时取最高"), F("互斥", "高位为 1 时屏蔽所有低位编码", "中断仲裁")],
        "triggerFeedback": [TF("I3=1（其余任意）", "输出 11，最高优先级抢占"), TF("I3=0、I2=1", "输出 10，I1 被屏蔽"), TF("I3=I2=0、I1=1", "输出 01"), TF("仅 I0 有效或无有效", "输出 00")],
    },
    "dig-56-mux-odd-parity": _mux_analysis({"id": "dig-56"}, [1, 2, 4, 7]),
    "dig-57-mux-even-parity": _mux_analysis({"id": "dig-57"}, [0, 3, 5, 6]),
    "dig-58-mux-prime3": _mux_analysis({"id": "dig-58"}, [2, 3, 5, 7]),
    "dig-59-mux-div3": _mux_analysis({"id": "dig-59"}, [0, 3, 6]),
    "dig-60-mux-one-hot": _mux_analysis({"id": "dig-60"}, [1, 2, 4]),
    "dig-61-mux-two-hot": _mux_analysis({"id": "dig-61"}, [3, 5, 6]),
    "dig-62-mux-alarm-gate": _mux_analysis({"id": "dig-62"}, [5, 6, 7]),
    "dig-63-mux-range1to5": _mux_analysis({"id": "dig-63"}, [1, 2, 3, 4, 5]),
    "dig-64-mux-even-val": _mux_analysis({"id": "dig-64"}, [0, 2, 4, 6]),
    "dig-65-mux-func-0257": _mux_analysis({"id": "dig-65"}, [0, 2, 5, 7]),
}


# --------------------------------------------------------------------------- #
# Analog & 555
# --------------------------------------------------------------------------- #

def analog_analysis(meta: dict) -> dict | None:
    cid = meta["id"]
    title = meta.get("title", "")
    sub = meta.get("subtitle", "")
    summ = meta.get("summary", "")
    text = _seed_meta(meta)

    # 555 astable
    if "astable" in cid or "ne555-astable" in cid:
        r1 = _res(text, ("R1",)) or 10e3
        r2 = _res(text, ("R2",)) or 47e3
        c = _cap(text, ("C1", "C", "C2")) or 10e-6
        f = 1.44 / ((r1 + 2 * r2) * c)
        th = 0.693 * (r1 + r2) * c
        tl = 0.693 * r2 * c
        duty = (r1 + r2) / (r1 + 2 * r2) * 100
        stated = num(title + " " + summ, r"[≈约]\s*([\d.]+)\s*Hz", f)
        logic = ("NE555 接成无稳态多谐振荡器：上电后 C1 经 R1+R2 充电，电压升到 2/3 VCC（约 3.33V）时内部比较器翻转，OUT 变低、放电管导通；"
                 "随后 C1 经 R2 放电到 1/3 VCC（约 1.67V）时再次翻转，OUT 变高。"
                 "如此周而复始，输出方波经限流电阻互补驱动红/绿 LED 交替闪烁。")
        formulas = [
            F("振荡频率", "f ≈ 1.44 / ((R1 + 2R2)·C)", f"代入 R1={fmt(r1 / 1e3)}kΩ, R2={fmt(r2 / 1e3)}kΩ, C={fmt(c * 1e6)}µF ⇒ f≈{fmt(f)} Hz（标称 {fmt(stated)} Hz）"),
            F("高/低电平时间", "T_high ≈ 0.693·(R1+R2)·C；T_low ≈ 0.693·R2·C", f"T_high≈{fmt(th * 1e3, 1)} ms，T_low≈{fmt(tl * 1e3, 1)} ms"),
            F("周期与占空比", "T = T_high + T_low = 1/f；D = (R1+R2)/(R1+2R2)", f"T≈{fmt(1000 / f, 1)} ms，D≈{fmt(duty, 1)}%"),
        ]
        triggers = [
            TF("上电运行", f"OUT(Pin3) 输出约 {fmt(f)} Hz 方波，红/绿 LED 按周期交替闪烁"),
            TF("C1 充电到 2/3 VCC（约 3.33V）", "555 翻转，输出变低、放电管导通，C1 开始经 R2 放电"),
            TF("C1 放电到 1/3 VCC（约 1.67V）", "输出重新变高，C1 再次经 R1+R2 充电，进入下一周期"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # 555 monostable
    if "monostable" in cid or "mono-" in cid:
        r = _res(text, ("R", "R2", "R1")) or 100e3
        c = _cap(text, ("C", "C1", "C2")) or 10e-6
        tw = 1.1 * r * c
        stated = num(title + " " + sub, r"([\d.]+)\s*s", tw)
        logic = ("NE555 接成单稳态触发器：静态时 OUT 为低，C 放电完毕。TRIG 端收到低于 1/3 VCC 的负脉冲后，内部触发器置位，"
                 "OUT 立即翻高（约 4.9V）点亮绿灯，同时内部放电管截止，C 经 R 按指数规律充电；当电容电压上升到 2/3 VCC（约 3.33V）时，"
                 "比较器使触发器复位，OUT 回到低电平、C 迅速放电，输出一个宽度固定的单脉冲。")
        formulas = [
            F("单稳态脉宽", "Tw ≈ 1.1·R·C", f"R={fmt(r / 1e3)}kΩ，C={fmt(c * 1e6)}µF ⇒ Tw≈{fmt(tw)} s（标称 {fmt(stated)} s）"),
            F("充电规律", "Vc(t) = VCC·(1 − e^(−t/(R·C)))", "充到 2/3 VCC 时翻转"),
            F("阈值条件", "Vc = (2/3)·VCC ≈ 3.33 V（VCC=5V）", "比较器翻转点"),
        ]
        triggers = [
            TF("按下 TRIG 触发键（TRIG < 1/3 VCC）", "OUT 立即跳高（约 4.9V），绿灯点亮，进入暂稳态"),
            TF("经过 Tw 后 C 电压达到 2/3 VCC", "比较器复位，OUT 自动回低，绿灯熄灭"),
            TF("暂稳态期间再次触发", "单稳态被重新计时/保持，输出脉宽不叠加"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if cid.startswith("ana-09-"):
        return {
            "logicAnalysis": ("NE555 的触发端 TR 与阈值端 TH 短接作为输入，内部两个比较器阈值分别为 1/3 VCC 与 2/3 VCC。"
                              "输入升高越过 2/3 VCC 时 OUT 翻低；降低到 1/3 VCC 以下时 OUT 翻高，中间区域保持原态，形成反相施密特回差特性。"),
            "formulas": [F("正向阈值", "Vt+ = (2/3)·VCC = 3.33 V", "VCC=5V 时"), F("负向阈值", "Vt− = (1/3)·VCC = 1.67 V", "VCC=5V 时"), F("回差", "ΔVt = Vt+ − Vt− = (1/3)·VCC = 1.67 V", "抗噪声抖动")],
            "triggerFeedback": [TF("输入升至 4V（>3.33V）", "OUT 翻转低电平，输出指示灯灭"), TF("输入降到 1V（<1.67V）", "OUT 翻转高电平，输出指示灯亮"), TF("输入停留在 1.67~3.33V 之间", "输出保持上一次状态，体现回差记忆")],
        }

    # hysteresis / comparator must be checked before op-amp linear families
    if "hysteresis" in cid:
        r1 = _res(sub + " " + summ, ("R1",)) or 10e3
        r2 = _res(sub + " " + summ, ("R2",)) or 20e3
        uz = 10.8
        ut = r1 / (r1 + r2) * uz
        stated = re.search(r"±\s*([\d.]+)\s*V", summ)
        if stated:
            ut = float(stated.group(1))
        inv = "反相" in title or "ana-08" in cid
        logic = (f"LM741 通过 R1={fmt(r1 / 1e3)}kΩ、R2={fmt(r2 / 1e3)}kΩ 从输出引入正反馈，加速比较器翻转并产生上下两个门限 ±Ut。"
                 f"输出饱和电压约 ±Uz（约 ±{fmt(uz, 1)}V），反馈分压决定门限 U_t = ±[R1/(R1+R2)]Uz ≈ ±{fmt(ut, 2)}V，"
                 f"回差 ΔUt = 2Ut ≈ {fmt(2 * ut, 2)}V。输入必须越过相反门限才翻转，因此对门限附近的噪声抖动不敏感。")
        formulas = [
            F("门限电压", "Ut = ±[R1/(R1+R2)]·Uz", f"R1={fmt(r1 / 1e3)}kΩ，R2={fmt(r2 / 1e3)}kΩ，Uz≈±{fmt(uz, 1)}V ⇒ Ut≈±{fmt(ut, 2)}V"),
            F("回差宽度", "ΔUt = 2·Ut", f"≈ {fmt(2 * ut, 2)} V"),
            F("翻转方向", "反相滞回：Vin>+Ut 输出翻负；Vin<−Ut 输出翻正" if inv else "同相滞回：Vin>+Ut 输出翻正；Vin<−Ut 输出翻负", "输出经正反馈锁定"),
        ]
        if inv:
            triggers = [
                TF(f"输入升至 +6V（超过 +Ut≈{fmt(ut, 1)}V）", "输出翻转到负饱和并保持，LED 状态改变"),
                TF(f"输入降至 −6V（低于 −Ut≈−{fmt(ut, 1)}V）", "输出翻回正饱和，形成回差环"),
                TF("输入回到 0V（介于两门限之间）", "输出保持上一状态不变，体现迟滞记忆与抗抖动"),
            ]
        else:
            triggers = [
                TF(f"输入升至 +6V（超过 +Ut≈{fmt(ut, 1)}V）", "输出翻转到正饱和并保持，对应指示灯亮"),
                TF(f"输入降至 −6V（低于 −Ut≈−{fmt(ut, 1)}V）", "输出翻回负饱和，对应指示灯熄灭"),
                TF("输入回到 0V（介于两门限之间）", "输出保持上一状态不变，体现迟滞记忆与抗抖动"),
            ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "comparator" in cid or re.match(r"ana-(07|21|22|23|24|25|72|73|74|75|76|77|78|79|80|81)-", cid):
        vref = num(title + " " + sub + " " + summ, r"Vref\s*=\s*([\d.]+)\s*V", None)
        if vref is None:
            vref = num(title, r"(\d+(?:\.\d+)?)\s*[vV]", 3.0)
        ins = _volts_pair(sub + " " + summ) or (1.0, 5.0)
        inverted = any(k in (title + cid + summ) for k in ("反相过压", "cmp-inverting", "-inv", "反相/欠压"))
        if "反相端接" in summ and "基准" in summ and "同相端" in summ:
            inverted = False
        logic = (f"LM741 工作于开环（无反馈）非线性区，反相/同相输入端分别接 Vref={fmt(vref)}V 基准与可切换输入信号。"
                 f"运放开环增益极大，输入差只要略微过零输出就饱和到正/负电源轨：V+ > V− 输出正饱和（约 +10.8V），反之负饱和。"
                 f"本电路为{'反相' if inverted else '同相'}阈值比较器，阈值 Vref={fmt(vref)}V，输出状态由 LED 指示。")
        if inverted:
            triggers = [
                TF(f"输入切到高电平 {fmt(max(ins))}V（> Vref={fmt(vref)}V）", "V+ < V−，输出翻负饱和，指示灯状态翻转（过压/欠压报警）"),
                TF(f"输入切到低电平 {fmt(min(ins))}V（< Vref）", "V+ > V−，输出回到正饱和"),
                TF("输入恰好等于 Vref", "处于临界翻转区，实际受失调/噪声影响"),
            ]
            formula_out = F("输出逻辑", f"Vin > {fmt(vref)}V ⇒ Vo = −Usat；Vin < {fmt(vref)}V ⇒ Vo = +Usat", "反相比较，输出与判定反相")
        else:
            triggers = [
                TF(f"输入切到高电平 {fmt(max(ins))}V（> Vref={fmt(vref)}V）", "同相端高于反相端，输出正饱和（约 +10.8V），对应指示灯亮"),
                TF(f"输入切到低电平 {fmt(min(ins))}V（< Vref）", "输出翻负饱和（约 −10.8V），指示灯熄灭"),
                TF("输入移过阈值附近", "输出在临界点快速翻转，无线性放大区"),
            ]
            formula_out = F("输出逻辑", f"Vin > {fmt(vref)}V ⇒ Vo = +Usat；Vin < {fmt(vref)}V ⇒ Vo = −Usat", "同相比较")
        formulas = [
            F("阈值条件", f"Vref = {fmt(vref)} V（输入切换 {fmt(min(ins))}V / {fmt(max(ins))}V）", "比较器门限"),
            formula_out,
            F("开环判断", "Vo = Aol·(V+ − V−) → ±Usat", "Aol 极大，输出仅两种饱和态"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # op-amps
    if ("noninverting" not in cid and "inverting" in cid) or ("inv-amp" in cid and "noninv" not in cid) or re.match(r"ana-(02|46|47|48|49|50|51|52|53|54|55|56|57|58|59)-", cid) or (cid.startswith("ana-12-") or cid.startswith("ana-13-") or cid.startswith("ana-14-") or cid.startswith("ana-15-")):
        av = num(title + " " + sub + " " + summ, r"Av\s*=\s*([+-]?[\d.]+)", None)
        rin = _res(sub + " " + summ + " " + title, ("Rin", "R1")) or 10e3
        rf = _res(sub + " " + summ + " " + title, ("Rf",)) or 10e3
        if av is None:
            av = -(rf / rin)
        ins = _volts_pair(sub + " " + summ) or (2.0, 5.0)
        outs = (av * ins[0], av * ins[1])
        logic = (f"LM741 构成反相比例放大器：同相端接地，输入信号经 Rin={fmt(rin / 1e3)}kΩ 加到反相端，反馈电阻 Rf={fmt(rf / 1e3)}kΩ 跨接在输出与反相端之间形成深度负反馈。"
                 "由于反相端≈虚地（0V），输入电流几乎全部流过 Rf，因此输出与输入反相且按 −Rf/Rin 比例放大；双电源供电保证正负输出电压都能线性摆动。")
        formulas = [
            F("闭环电压增益", "Av = −Rf / Rin", f"= −{fmt(rf / 1e3)}k / {fmt(rin / 1e3)}k = {fmt(av, 2)}（标称 {fmt(av, 2)}）"),
            F("输出关系", "Vout = Av · Vin = −(Rf/Rin)·Vin", f"输入 {fmt(ins[0])}V / {fmt(ins[1])}V ⇒ 输出 {fmt(outs[0])}V / {fmt(outs[1])}V"),
            F("输入电阻", "Ri ≈ Rin", f"≈ {fmt(rin / 1e3)} kΩ"),
        ]
        triggers = [
            TF(f"SW1 切换到输入 {fmt(ins[0])}V", f"输出实时变为 {fmt(outs[0])}V（Av={fmt(av, 2)}）"),
            TF(f"SW1 切换到输入 {fmt(ins[1])}V", f"输出实时变为 {fmt(outs[1])}V，与输入反相"),
            TF("改变输入或反馈电阻（若替换参数）", "按 Av=-Rf/Rin 重新确定输出幅值，线性区由 ±12V 电源限制"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "noninv" in cid or "voltage-follower" in cid or cid.startswith("ana-04-") or cid.startswith("ana-60-") or cid.startswith("ana-71-") or re.match(r"ana-(16|17|18|19|20|61|62|63|64|65|66|67|68|69|70)-", cid):
        av = num(title + " " + sub + " " + summ, r"Av\s*=\s*([+-]?[\d.]+)", None)
        r1 = _res(sub + " " + summ + " " + title, ("R1",)) or 10e3
        rf = _res(sub + " " + summ + " " + title, ("Rf",)) or 0
        if av is None:
            av = 1 + rf / r1 if rf else 1.0
        ins = _volts_pair(sub + " " + summ) or (1.0, 2.0)
        outs = (av * ins[0], av * ins[1])
        if abs(av - 1.0) < 0.05:
            logic = ("LM741 输出端直接反馈到反相输入端，构成全电压串联负反馈的电压跟随器。"
                     "运放虚短使反相端电位跟随同相输入，输出电压 ≈ 输入电压（Av=+1），输入阻抗极高、输出阻抗极低，用于信号隔离与阻抗匹配。")
            formulas = [
                F("电压增益", "Av = 1（单位增益缓冲）", "100% 电压串联负反馈"),
                F("输出", "Vout ≈ Vin", f"输入 {fmt(ins[0])}V / {fmt(ins[1])}V ⇒ 输出约 {fmt(outs[0])}V / {fmt(outs[1])}V"),
                F("阻抗变换", "Ri → 高阻；Ro → 低阻", "隔离前后级负载效应"),
            ]
        else:
            logic = (f"LM741 构成同相比例放大器：输入信号直接加到同相端，输出经 Rf={fmt(rf / 1e3)}kΩ 与 R1={fmt(r1 / 1e3)}kΩ 分压反馈到反相端。"
                     "由于虚短，反相端电压≈Vin，反馈网络迫使输出按 1+Rf/R1 放大且与输入同相；高输入阻抗适合传感器等弱信号源。")
            formulas = [
                F("闭环电压增益", "Av = 1 + Rf / R1", f"= 1 + {fmt(rf / 1e3)}k / {fmt(r1 / 1e3)}k = {fmt(av, 2)}"),
                F("输出关系", "Vout = Av · Vin", f"输入 {fmt(ins[0])}V / {fmt(ins[1])}V ⇒ 输出 {fmt(outs[0])}V / {fmt(outs[1])}V"),
                F("反馈系数", "β = R1/(R1+Rf) = 1/Av", "深度电压串联负反馈"),
            ]
        triggers = [
            TF(f"SW1 切换到输入 {fmt(ins[0])}V", f"输出变为约 {fmt(outs[0])}V，与输入同相"),
            TF(f"SW1 切换到输入 {fmt(ins[1])}V", f"输出变为约 {fmt(outs[1])}V，按 Av={fmt(av, 2)} 线性放大"),
            TF("输入信号超过电源轨允许范围", "输出饱和到 ±12V 附近，失去线性关系（本电路输入均在范围内）"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "hysteresis" in cid:
        r1 = _res(sub + " " + summ, ("R1",)) or 10e3
        r2 = _res(sub + " " + summ, ("R2",)) or 20e3
        uz = 10.8
        ut = r1 / (r1 + r2) * uz
        stated = re.search(r"±\s*([\d.]+)\s*V", summ)
        if stated:
            ut = float(stated.group(1))
        inv = "反相" in title or "ana-08" in cid
        logic = (f"LM741 通过 R1={fmt(r1 / 1e3)}kΩ、R2={fmt(r2 / 1e3)}kΩ 从输出引入正反馈到同相端（或反相滞回网络），加速比较器翻转并产生上下两个门限 ±Ut。"
                 f"输出饱和电压约 ±Uz（约 ±{fmt(uz, 1)}V），反馈分压决定门限 U_t = ±[R1/(R1+R2)]Uz ≈ ±{fmt(ut, 2)}V，"
                 f"回差 ΔUt = 2Ut ≈ {fmt(2 * ut, 2)}V。输入必须越过相反门限才翻转，因此对门限附近的噪声抖动不敏感。")
        formulas = [
            F("门限电压", "Ut = ±[R1/(R1+R2)]·Uz", f"R1={fmt(r1 / 1e3)}kΩ，R2={fmt(r2 / 1e3)}kΩ，Uz≈±{fmt(uz, 1)}V ⇒ Ut≈±{fmt(ut, 2)}V"),
            F("回差宽度", "ΔUt = 2·Ut", f"≈ {fmt(2 * ut, 2)} V"),
            F("翻转方向", "反相滞回：Vin>+Ut 输出翻负；Vin<−Ut 输出翻正" if inv else "同相滞回：Vin>+Ut 输出翻正；Vin<−Ut 输出翻负", "输出经正反馈锁定"),
        ]
        triggers = [
            TF("输入从 0 升到 +5V（超过 +Ut）", "输出翻转到负饱和（反相型）并保持，LED 状态改变"),
            TF("输入降到 −5V（低于 −Ut）", "输出翻回正饱和，形成回差环"),
            TF("输入回到 0V（介于两门限之间）", "输出保持上一状态不变，体现迟滞记忆与抗抖动"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "comparator" in cid or re.match(r"ana-(07|21|22|23|24|25|72|73|74|75|76|77|78|79|80|81)-", cid):
        vref = num(title + " " + sub + " " + summ, r"Vref\s*=\s*([\d.]+)\s*V", None)
        if vref is None:
            vref = num(title, r"(\d+(?:\.\d+)?)\s*[vV]", 3.0)
        ins = _volts_pair(sub + " " + summ) or (1.0, 5.0)
        inverted = any(k in (title + cid + summ) for k in ("反相过压", "cmp-inverting", "-inv", "反相/欠压"))
        if "反相端接" in summ and "基准" in summ and "同相端" in summ:
            inverted = False
        logic = (f"LM741 工作于开环（无反馈）非线性区，反相/同相输入端分别接 Vref={fmt(vref)}V 基准与可切换输入信号。"
                 f"运放开环增益极大，输入差只要略微过零输出就饱和到正/负电源轨：V+ > V− 输出正饱和（约 +10.8V），反之负饱和。"
                 f"本电路为{'反相' if inverted else '同相'}阈值比较器，阈值 Vref={fmt(vref)}V，输出状态由 LED 指示。")
        if inverted:
            triggers = [
                TF(f"输入切到高电平 {fmt(max(ins))}V（> Vref={fmt(vref)}V）", "V+ < V−，输出翻负饱和，指示灯状态翻转（过压/欠压报警）"),
                TF(f"输入切到低电平 {fmt(min(ins))}V（< Vref）", "V+ > V−，输出回到正饱和"),
                TF("输入恰好等于 Vref", "处于临界翻转区，实际受失调/噪声影响"),
            ]
            formula_out = F("输出逻辑", f"Vin > {fmt(vref)}V ⇒ Vo = −Usat；Vin < {fmt(vref)}V ⇒ Vo = +Usat", "反相比较，输出与判定反相")
        else:
            triggers = [
                TF(f"输入切到高电平 {fmt(max(ins))}V（> Vref={fmt(vref)}V）", "同相端高于反相端，输出正饱和（约 +10.8V），对应指示灯亮"),
                TF(f"输入切到低电平 {fmt(min(ins))}V（< Vref）", "输出翻负饱和（约 −10.8V），指示灯熄灭"),
                TF("输入移过阈值附近", "输出在临界点快速翻转，无线性放大区"),
            ]
            formula_out = F("输出逻辑", f"Vin > {fmt(vref)}V ⇒ Vo = +Usat；Vin < {fmt(vref)}V ⇒ Vo = −Usat", "同相比较")
        formulas = [
            F("阈值条件", f"Vref = {fmt(vref)} V（输入切换 {fmt(min(ins))}V / {fmt(max(ins))}V）", "比较器门限"),
            formula_out,
            F("开环判断", "Vo = Aol·(V+ − V−) → ±Usat", "Aol 极大，输出仅两种饱和态"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "adder" in cid:
        outs = _output_pair(sub + " " + summ)
        m_g = re.search(r"g1=([\d.]+)[,，]\s*g2=([\d.]+)", title)
        m_coef = re.search(r"Vo\s*=\s*-\((\d*(?:\.\d+)?)\s*V1\s*\+\s*([\d.]*)\s*V2\)", title + " " + sub + " " + summ)
        avg = ("平均值" in title or "(V1+V2)/2" in (title + sub + summ).replace(" ", ""))
        if avg:
            g1, g2 = 0.5, 0.5
        elif m_g:
            g1, g2 = float(m_g.group(1)), float(m_g.group(2))
        elif m_coef:
            g1 = float(m_coef.group(1)) if m_coef.group(1) else 1.0
            g2 = float(m_coef.group(2)) if m_coef.group(2) else 1.0
        else:
            g1, g2 = 1.0, 1.0
        logic = (f"LM741 反相求和放大器：各输入经各自电阻 R1、R2 汇入反相输入端，反馈电阻 Rf 形成深度负反馈，反相端虚地使各支路电流互不影响，"
                 f"总电流流过 Rf 产生输出 Vo=−(Rf/R1·V1 + Rf/R2·V2)。本电路对应权重 g1={fmt(g1, 2)}、g2={fmt(g2, 2)}。")
        if avg:
            formulas = [
                F("反相求和", "Vo = −[(Rf/R1)·V1 + (Rf/R2)·V2]", "每路权重 Rf/Ri = 10k/20k = 0.5"),
                F("平均值关系", "Vo = −(V1 + V2)/2 = −0.5·(V1+V2)", "反相平均器，本质是等权求和再除以 2"),
                F("示例验算", "V1=V2=2V ⇒ Vo=−2.00V；V1=2V、V2=0V ⇒ Vo=−1.00V", "输出始终为两输入负平均值"),
            ]
            triggers = [
                TF("两输入均为 2V", "输出 −0.5×(2+2) = −2.00V"),
                TF("V1=2V、V2=0V（或任一路单独变化）", "输出 −0.5×(2+0) = −1.00V，体现平均关系"),
                TF("任一输入电压变化", "输出按两输入负平均值连续更新，两路权重各 0.5"),
            ]
            return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}
        fixed_v2 = num(summ + " " + sub, r"V2\s*=\s*([\d.]+)\s*V", None)
        ins = _volts_pair(summ) or _volts_pair(sub) or (1.0, 2.0)
        if fixed_v2 is not None:
            v1a, v1b = ins
            outs = (-(g1 * v1a + g2 * fixed_v2), -(g1 * v1b + g2 * fixed_v2))
            extra_note = f"V2={fmt(fixed_v2)}V 固定，V1 在 {fmt(v1a)}V/{fmt(v1b)}V 之间切换，对应输出约 {fmt(outs[0])}V/{fmt(outs[1])}V"
            trig = [
                TF(f"SW1 使 V1={fmt(v1a)}V（V2={fmt(fixed_v2)}V）", f"Vo = −({fmt(g1, 2)}×{fmt(v1a)} + {fmt(g2, 2)}×{fmt(fixed_v2)}) ≈ {fmt(outs[0])}V"),
                TF(f"SW1 使 V1={fmt(v1b)}V（V2={fmt(fixed_v2)}V）", f"Vo = −({fmt(g1, 2)}×{fmt(v1b)} + {fmt(g2, 2)}×{fmt(fixed_v2)}) ≈ {fmt(outs[1])}V"),
                TF("运放反相端虚地", "两路输入电流独立经 Ri 汇入虚地节点、互不串扰，输出按权重线性叠加"),
            ]
        else:
            v1a, v1b = ins
            if not outs:
                outs = (-(g1 * v1a + g2 * v1b), -(g1 * v1b + g2 * v1a))
            extra_note = f"两路输入在 {fmt(v1a)}V/{fmt(v1b)}V 之间变化，对应输出约 {fmt(outs[0])}V/{fmt(outs[1])}V"
            trig = [
                TF(f"输入组合变化到第一档（{fmt(v1a)}V/{fmt(v1b)}V）", f"输出约为 {fmt(outs[0])}V（加权求和结果）"),
                TF(f"输入组合变化到第二档（{fmt(v1b)}V/{fmt(v1a)}V）", f"输出约为 {fmt(outs[1])}V"),
                TF("任一输入独立变化", "输出按 Vo=−(g1·V1+g2·V2) 线性叠加，两路权重由 Rf/Ri 决定"),
            ]
        formulas = [
            F("反相求和", "Vo = −[(Rf/R1)·V1 + (Rf/R2)·V2]", f"g1=Rf/R1={fmt(g1, 2)}，g2=Rf/R2={fmt(g2, 2)}"),
            F("本电路算式", f"Vo = −({fmt(g1, 2)}·V1 + {fmt(g2, 2)}·V2)", extra_note),
            F("输出验算", f"Vo1≈{fmt(outs[0])} V；Vo2≈{fmt(outs[1])} V", "由当前输入档位决定"),
        ]
        return {"logicAnalysis": logic + " " + extra_note + "。", "formulas": formulas, "triggerFeedback": trig}

    if "subtractor" in cid or re.match(r"ana-(06|29|30|92|93|94|95|96|97|98|99)-", cid):
        av = num(title + " " + sub + " " + summ, r"Av\s*=\s*([+-]?[\d.]+)", None)
        m = re.search(r"Vo\s*=\s*([\d.]+)\(V2\s*[-−]\s*V1\)", title + " " + summ)
        if av is None and m:
            av = float(m.group(1))
        if av is None:
            av = 1.0
        outs = _output_pair(sub + " " + summ)
        if "V1" in summ:
            v1 = num(summ, r"V1\s*=\s*([\d.]+)\s*V", 1.0)
            pairs = re.search(r"V2\s*在?\s*([\d.]+)\s*V\s*/\s*([\d.]+)\s*V", summ)
            if not pairs:
                pairs = re.search(r"([\d.]+)\s*V\s*/\s*([\d.]+)\s*V", summ.split("V2")[-1])
            v2a, v2b = (float(pairs.group(1)), float(pairs.group(2))) if pairs else (4.0, 2.0)
            outs = (av * (v2a - v1), av * (v2b - v1))
            pair_txt = f"V1={fmt(v1)}V 固定，V2 在 {fmt(v2a)}V/{fmt(v2b)}V 切换"
        else:
            ins = _volts_pair(sub + " " + summ) or (3.0, 5.0)
            v1, v2a, v2b = ins[0], ins[0], ins[1]
            outs = outs or (av * (v2a - v1), av * (v2b - v1))
            pair_txt = f"输入在 {fmt(ins[0])}V/{fmt(ins[1])}V 两档切换"
        logic = (f"LM741 差分减法放大器：同相支路与反相支路电阻按 Rf/R 匹配，利用叠加定理与虚短虚断可得输出只与两输入之差有关："
                 f"Vo = (Rf/R)·(V2 − V1)。本电路比例系数 Av={fmt(av, 2)}，四电阻对称匹配保证共模抑制；{pair_txt}，双极性输出由 ±12V 双电源支持。")
        formulas = [
            F("差分输出", "Vo = (Rf/R)·(V2 − V1)", f"本电路 Vo = {fmt(av, 2)}·(V2 − V1)"),
            F("输入组合", pair_txt, "经单刀双掷开关切换"),
            F("输出验算", f"Vo ≈ {fmt(outs[0])} V / {fmt(outs[1])} V", "与双电压表读数一致"),
        ]
        triggers = [
            TF("V2 切到较高档", f"Vo 立即变为 {fmt(outs[0])}V（= {fmt(av, 2)}×(V2−V1)）"),
            TF("V2 切到较低档", f"Vo 立即变为 {fmt(outs[1])}V，可能进入负半周"),
            TF("两输入相等（若可调到 V1=V2）", "输出为 0V，体现差模放大与共模抑制"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if cid.startswith("ana-10-"):
        return {
            "logicAnalysis": ("2N2222 分压式射极偏置共射放大电路：RB1=33kΩ 与 RB2=10kΩ 对 VCC=12V 分压固定基极电位，RE=1kΩ 引入直流负反馈稳定静态工作点，RC=2.2kΩ 将集电极电流变化转为电压输出。"
                              "三只 DC 电压表直读 VB、VE、VC，验证 VBE≈0.7V、VCE 位于放大区。"),
            "formulas": [
                F("基极电位", "VB ≈ VCC·RB2/(RB1+RB2)", "= 12×10/43 ≈ 2.79 V"),
                F("射极电流", "IE = (VB − VBE)/RE", "≈ (2.79−0.7)/1k ≈ 2.09 mA，IC≈IE"),
                F("集电极/管压降", "VC = VCC − IC·RC；VCE = VC − IE·RE", "≈ 12−2.09m×2.2k ≈ 7.40V；VCE≈5.31V（>1V 放大区）"),
            ],
            "triggerFeedback": [
                TF("上电观察三只电压表", "VB≈2.8V、VE≈2.1V、VC≈7.4V，VBE≈0.7V，VCE≈5.3V 处于放大区"),
                TF("环境温度变化由 RE 负反馈稳定 IE", "VE 略微变化即可调节 VBE，抑制工作点漂移"),
                TF("叠加交流小信号到基极", "IC 随输入变化，经 RC 转为反相放大的集电极电压输出"),
            ],
        }
    if cid.startswith("ana-40-"):
        return {
            "logicAnalysis": ("2N2222 集电极接 VCC、输出取自发射极，构成共集电极（射极跟随器）电路。"
                              "基极电位被输入钳位在 Vin，发射极电位始终比基极低一个 VBE≈0.7V，因此 Av≈1 且输入输出同相，"
                              "具有高输入阻抗、低输出阻抗，适合做缓冲隔离。"),
            "formulas": [F("电压增益", "Av = Ve/Vb ≈ 1（略小于 1）", "射极跟随"), F("发射极电位", "Ve ≈ Vb − 0.7 V", "硅管 VBE≈0.7V"), F("输入输出", "输入 5V/8V ⇒ 输出约 4.3V/7.3V", "实时电压表验证")],
            "triggerFeedback": [TF("输入切换到 5V", "VE 电压表约 4.3V，跟随输入"), TF("输入切换到 8V", "VE 约 7.3V，仍保持 0.7V 压降"), TF("负载变化", "射极跟随器输出阻抗低，输出电压基本不变")],
        }
    if cid.startswith("ana-11-"):
        return {
            "logicAnalysis": ("一阶 RC 动态电路：10V 直流源经 R=100kΩ、C=10µF 充放电，时间常数 τ=RC=1s。"
                              "SW1 切到充电侧时电容从 0V 按指数规律趋向 10V（零状态响应）；切到接地侧时电容经 R 按指数衰减到 0V（零输入响应）。"),
            "formulas": [F("时间常数", "τ = R·C", "= 100kΩ×10µF = 1.00 s"), F("充电（零状态）", "Vc(t) = 10·(1 − e^(−t/τ)) V", "1τ≈6.32V，2τ≈8.65V"), F("放电（零输入）", "Vc(t) = V0·e^(−t/τ) V", "1τ 后剩 36.8%")],
            "triggerFeedback": [TF("SW1 切到 10V 充电侧", "电压表从 0V 按指数上升，1τ≈6.32V、2τ≈8.65V 后趋于 10V"), TF("SW1 切到接地放电侧", "电压表按指数衰减回 0V，1τ 约剩初值 36.8%"), TF("充电过程中途切换", "以当前电容电压为初值继续按同一 τ 响应")],
        }
    if "divider" in cid:
        ins = _volts_pair(sub + " " + summ)
        vin = num(summ, r"(\d+(?:\.\d+)?)\s*V", 10.0)
        r1 = num(summ, r"(\d+(?:\.\d+)?)\s*kΩ", None)
        r2 = num(summ, r"(\d+(?:\.\d+)?)\s*kΩ", None)
        # extract two resistor values from summary like 10kΩ/20kΩ or 两只 10kΩ
        mm = re.search(r"(\d+(?:\.\d+)?)\s*kΩ\s*/\s*(\d+(?:\.\d+)?)\s*kΩ", summ)
        if mm:
            r1, r2 = float(mm.group(1)), float(mm.group(2))
        elif "两只" in summ:
            r1 = r2 = num(summ, r"(\d+(?:\.\d+)?)\s*kΩ", 10.0)
        r1 = r1 or 10.0
        r2 = r2 or 10.0
        vout = vin * r2 / (r1 + r2)
        logic = (f"电阻分压器由 R1={fmt(r1)}kΩ（上臂）与 R2={fmt(r2)}kΩ（下臂）串联在 {fmt(vin)}V 直流源两端。"
                 "流过两电阻的电流相同，输出电压取自 R2 两端，按电阻比例分配输入电压；负载阻抗需远大于 R2 才不会明显拉低输出。")
        formulas = [
            F("分压公式", "Vout = Vin · R2/(R1+R2)", f"= {fmt(vin)} × {fmt(r2)}/({fmt(r1)}+{fmt(r2)}) = {fmt(vout)} V"),
            F("分压比", "k = R2/(R1+R2)", f"= {fmt(r2 / (r1 + r2), 3)}"),
            F("支路电流", "I = Vin/(R1+R2)", f"≈ {fmt(vin / ((r1 + r2) * 1000) * 1000, 3)} mA（理想电压表）"),
        ]
        triggers = [
            TF(f"接通 {fmt(vin)}V 直流源", f"输出端电压表稳定显示 {fmt(vout)}V"),
            TF("改变任一电阻比例（若替换元件）", "输出按 R2/(R1+R2) 重新分配"),
            TF("接入负载", "负载与 R2 并联会降低等效下臂电阻，实际输出略低于空载值"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}
    if cid.startswith("ana-44-"):
        return {
            "logicAnalysis": ("惠斯通电桥由四个桥臂电阻组成，电源加在对角两端，输出取自另外两个中点之差。"
                              "SW1 把右下臂从 10kΩ 切换到 20kΩ：四臂对称时两中点电位相等输出为 0（平衡）；一臂增大后电桥失衡，中点亮起压差。"),
            "formulas": [F("电桥平衡条件", "R1·R4 = R2·R3 ⇔ Vout = 0", "四臂比例相等"), F("输出压差", "Vout = Vin·[R2/(R1+R2) − R4/(R3+R4)]", "两分压中点之差"), F("本电路验算", "平衡：VA=VB=5.00V；失衡（20k）：VB=6.67V，ΔV≈1.67V", "12V 供电")],
            "triggerFeedback": [TF("SW1 切到 10kΩ 平衡支路", "两中点均为 5.00V，输出压差为 0，指示灯/表头平衡"), TF("SW1 切到 20kΩ 支路", "VB 跃升至 6.67V，输出约 1.67V 失衡信号"), TF("微调任一桥臂电阻", "输出压差随之连续变化，可测微小阻值变化")],
        }
    if cid.startswith("ana-45-"):
        return {
            "logicAnalysis": ("两只 1N4148 二极管正极分别接输入、负极并接输出，输出端经 10kΩ 下拉电阻到地，构成二极管“或”门。"
                              "任一输入为高时对应二极管正偏导通，把输出钳位在输入高电平减去一个管压降；两输入都低时输出被下拉为 0。"),
            "formulas": [F("输出逻辑", "Vout ≈ max(V1, V2) − 0.7 V", "二极管正向压降 VF≈0.7V"), F("逻辑真值", "任一输入高 ⇒ 输出高；全低 ⇒ 输出低", "正逻辑或"), F("下拉电流", "I = Vout/10kΩ", "保证全低时可靠输出 0V")],
            "triggerFeedback": [TF("输入变为 5V（另一路 0V）", "对应二极管导通，输出约 4.3V 高电平"), TF("两路输入均为 0V", "两只二极管截止，下拉电阻把输出拉为 0V"), TF("两路同时为高", "输出由较高一路钳位，约高输入减 0.7V")],
        }
    return None


# --------------------------------------------------------------------------- #
# Power supply
# --------------------------------------------------------------------------- #

def power_analysis(meta: dict) -> dict | None:
    cid = meta["id"]
    title = meta.get("title", "")
    sub = meta.get("subtitle", "")
    summ = meta.get("summary", "")

    if "zener" in cid:
        vz = num(title + " " + sub + " " + summ, r"(\d+(?:\.\d+)?)\s*V", None)
        m = re.search(r"1N47(\d+)", title + " " + summ)
        if vz is None and m:
            code = int(m.group(1))
            table = {28: 3.3, 32: 4.7, 33: 5.1, 35: 6.2, 36: 6.8, 39: 9.1, 42: 12.0}
            vz = table.get(code, 5.1)
        vz = vz or 5.1
        ins = re.findall(r"输入\s*(\d+(?:\.\d+)?)V(?:\s*/\s*(\d+(?:\.\d+)?)V)?", sub + " " + summ)
        vin_pair = (float(ins[0][0]), float(ins[0][1])) if ins and ins[0][1] else (vz + 4, vz + 7)
        rs = num(sub + " " + summ, r"Rs\s*=\s*(\d+(?:\.\d+)?)\s*Ω", None) or 470.0
        rl = num(sub + " " + summ, r"RL\s*=\s*(\d+(?:\.\d+)?)\s*k?Ω", 1.0)
        rl_ohm = rl * 1000 if "kΩ" in (sub + summ).split("RL")[-1][:10] else rl
        if rl < 100:
            rl_ohm = rl * 1000
        iz = (vin_pair[1] - vz) / rs - vz / rl_ohm
        pz = vz * iz * 1000
        logic = (f"稳压二极管 {('1N47xx' if '1N47' in (title + summ) else '')} 反向并联在输出端，阳极接地、阴极经限流电阻 Rs={fmt(rs)}Ω 接输入电源。"
                 f"当输入高于稳压值 Vz={fmt(vz)}V 时二极管进入反向击穿区，端电压被钳位在 {fmt(vz)}V 附近：输入升高时 Rs 上压降增大、电流增大，"
                 f"而负载电压基本不变；输入过低或限流电阻过大导致电流小于维持电流时则失去稳压。")
        formulas = [
            F("输出钳位", f"Vout ≈ Vz = {fmt(vz)} V（当 Vin > Vz 且 Iz 足够）", "反向击穿并联稳压"),
            F("稳压管电流", "Iz ≈ (Vin − Vz)/Rs − Vz/RL", f"Vin={fmt(vin_pair[1])}V 时 Iz≈{fmt(iz * 1000, 1)} mA"),
            F("稳压管功耗", "Pz = Vz·Iz", f"≈ {fmt(pz, 1)} mW（选型需留裕量）"),
            F("输入波动对比", f"输入 {fmt(vin_pair[0])}V 或 {fmt(vin_pair[1])}V，输出均钳位约 {fmt(vz)}V", "负载变化由稳压管电流补偿"),
        ]
        triggers = [
            TF(f"输入电源从 {fmt(vin_pair[0])}V 切换到 {fmt(vin_pair[1])}V", f"输出电压表仍稳定在约 {fmt(vz)}V，多余电压落在 Rs 上"),
            TF("输入低于 Vz（若可调至更低）", "稳压管截止，输出跟随输入（失去稳压）"),
            TF("负载电阻改变", "负载电流由 Iz 与 Rs 电流自动重新分配，输出近似不变"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "lm317" in cid:
        out_pair = re.search(r"([\d.]+)V\s*(?:↔|/|与)\s*([\d.]+)V", title)
        if not out_pair:
            out_pair = re.search(r"([\d.]+)V\s*/\s*([\d.]+)V", sub)
        out_a, out_b = (float(out_pair.group(1)), float(out_pair.group(2))) if out_pair else (5.0, 9.0)
        vin = num(title + " " + sub + " " + summ, r"输入\s*(\d+(?:\.\d+)?)\s*V", None) or num(sub, r"(\d+(?:\.\d+)?)\s*V\s*输入", 12.0)
        r1 = _res(sub + " " + summ, ("R1",)) or 240.0
        r2 = _res(sub + " " + summ, ("R2",))
        r3 = _res(sub + " " + summ, ("R3",))
        if r2 is None:
            # pwr-05 5V/9V maybe no explicit R2/R3: approximate from outputs
            r2, r3 = r1 * (out_a / 1.25 - 1), r1 * (out_b / 1.25 - 1)
        if r3 is None:
            r3 = r2
        logic = (f"LM317T 是三端可调线性稳压器，在输出端 OUT 与调整端 ADJ 之间维持 1.25V 基准电压，输出电压由外部分压电阻设定。"
                 f"本电路 R1={fmt(r1)}Ω 固定，通过开关在 R2={fmt(r2)}Ω 与 R3={fmt(r3)}Ω 之间切换，从而把输出在 {fmt(out_a)}V 与 {fmt(out_b)}V 两档间调节；"
                 f"输入 VIN={fmt(vin)}V 必须比输出高约 2~3V 才能维持稳压。")
        formulas = [
            F("LM317 调压公式", "Vout = 1.25·(1 + R2/R1) + Iadj·R2", "忽略 Iadj·R2（≈50µA×R2 很小）得 1.25·(1+R2/R1)"),
            F("两档输出", f"R2={fmt(r2)}Ω ⇒ Vout≈{fmt(1.25 * (1 + r2 / r1))}V；R3={fmt(r3)}Ω ⇒ Vout≈{fmt(1.25 * (1 + r3 / r1))}V", f"标称 {fmt(out_a)}V / {fmt(out_b)}V"),
            F("压差与功耗", "稳压条件 Vin − Vout ≥ 2V；Pd ≈ (Vin−Vout)·Iout", f"当前 Vin={fmt(vin)}V，最坏压差约 {fmt(vin - out_a)}V"),
        ]
        triggers = [
            TF("拨动档位开关接入 R2 支路", f"ADJ 分压变化，输出电压表升至约 {fmt(out_a)}V"),
            TF("拨动档位开关接入 R3 支路", f"输出电压切换为约 {fmt(out_b)}V"),
            TF("输入电压降低接近输出电压", "压差不足进入 dropout，输出不再稳压并随输入下降"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if cid.startswith("pwr-02-"):
        return {"logicAnalysis": ("单相桥式整流电路利用四只 1N4007 组成全波整流桥，12Vrms 50Hz 交流输入在正负半周分别有两只二极管导通，把交流变为脉动直流；"
                                  "并联滤波电容后，电容在峰值附近充电、其余时间向负载放电，输出趋于平滑直流（带载时叠加纹波）。"),
                "formulas": [F("整流输出（无滤波）", "Vdc ≈ 0.9·Vrms = 0.9×12 ≈ 10.8V", "全波/桥式整流"), F("带滤波峰值", "Vpeak ≈ √2·Vrms − 2·Vd ≈ 1.414×12 − 1.4 ≈ 15.6V", "二极管压降 2×0.7V"), F("纹波估算", "Vr ≈ Iload/(2·f·C)", "f=50Hz，全波 100Hz 脉动")],
                "triggerFeedback": [TF("接通 12Vrms 交流输入", "整流桥输出脉动直流，电压表建立读数"), TF("接入滤波电容", "输出抬升并平滑，纹波明显减小"), TF("改变负载/滤波切换开关", "比较滤波前后波形与电压表读数差异")]}
    if cid.startswith("pwr-06-"):
        return {"logicAnalysis": ("单相半波整流只使用一只 1N4007：交流正半周二极管导通给电容充电/向负载供电，负半周截止由电容维持输出；"
                                  "滤波电容使输出接近峰值但纹波较大，适合与桥式整流对比理解导通角与纹波频率。"),
                "formulas": [F("半波整流平均值", "Vdc ≈ 0.45·Vrms ≈ 0.45×12 ≈ 5.4V", "无滤波"), F("峰值", "Vpeak ≈ √2·Vrms − Vd ≈ 16.3V", "单管压降约 0.7V"), F("纹波", "Vr ≈ Iload/(f·C)，f=50Hz", "半波脉动频率 50Hz")],
                "triggerFeedback": [TF("接通 12Vrms 输入", "正半周导通，输出建立约半波整流电压"), TF("接入滤波电容", "输出接近峰值 16V 但 50Hz 纹波较桥式大"), TF("切换滤波/负载对比开关", "观察带载后电压下降与纹波增大")]}
    if cid.startswith("pwr-07-"):
        return {"logicAnalysis": ("Greinacher 二倍压电路由两只二极管与两只电容组成：负半周 D1 导通把 C1 充到交流峰值，正半周交流源与 C1 叠加经 D2 给 C2 充到约两倍峰值；"
                                  "理想空载输出约 2√2·Vrms 减二极管压降，12Vrms 理论约 31V DC，适合无电感倍压升压演示。"),
                "formulas": [F("二倍压输出", "Vout ≈ 2·√2·Vrms − 2·Vd", "≈ 2×16.97 − 1.4 ≈ 32.5V（空载）"), F("标称实测", "12Vrms 50Hz ⇒ 约 31V DC", "带载略降"), F("电容耐压", "C1、C2 需承受 ≥ Vpeak×2", "实际选 ≥50V")],
                "triggerFeedback": [TF("接通 12Vrms 交流输入", "电容逐周期电荷泵升压，输出升至约 31V DC"), TF("带上负载", "输出略下降且纹波增大，倍压关系仍成立"), TF("观察两只二极管交替导通", "负半周 C1 充电，正半周叠压向 C2 充电")]}
    if cid.startswith("pwr-02-") or cid.startswith("pwr-03-"):
        pass

    if cid.startswith("pwr-02-") or cid.startswith("pwr-03-"):
        pass

    if "dual" in cid:
        codes = re.findall(r"7[89]\d\d", title + " " + cid)
        pos_codes = [c for c in codes if c.startswith("78")]
        neg_codes = [c for c in codes if c.startswith("79")]
        out_pos = float(pos_codes[0][-2:]) if pos_codes else 12.0
        out_neg = float(neg_codes[0][-2:]) if neg_codes else out_pos
        m_in = re.search(r"±\s*([\d.]+)\s*V\s*(?:输入|→)", sub) or re.search(r"输入\s*±?\s*([\d.]+)\s*V", sub + " " + summ)
        vin = float(m_in.group(1)) if m_in else max(out_pos, out_neg) + 3
        logic = (f"正负双电源由正稳压器 {pos_codes[0] if pos_codes else '78xx'} 与负稳压器 {neg_codes[0] if neg_codes else '79xx'} 对称组成：输入 ±{fmt(vin)}V 分别经两只线性稳压器得到稳定的 ±{fmt(out_pos)}V 输出轨，"
                 "公共地连接在一起。正负两路各自独立稳压，为运放、功放等需要双极性供电的电路提供对称电源。")
        formulas = [
            F("正轨输出", f"V+ ≈ +{fmt(out_pos)} V（由 78 系列固定稳压）", f"输入 +{fmt(vin)}V"),
            F("负轨输出", f"V− ≈ −{fmt(out_neg)} V（由 79 系列固定稳压）", f"输入 −{fmt(vin)}V"),
            F("压差/功耗", "Vin − Vout ≥ 2V；Pd ≈ (Vin−Vout)·Iload（每路）", f"总压差约 {fmt(vin - max(out_pos, out_neg), 1)}V"),
        ]
        triggers = [
            TF("接通 ±%sV 双路输入" % fmt(vin), f"两路输出表分别稳定显示 +{fmt(out_pos)}V 与 −{fmt(out_neg)}V，地电位为 0V"),
            TF("负载电流变化", "线性稳压器自动调整调整管压降，输出电压保持稳定（需满足最小压差与散热）"),
            TF("输入电压不足或掉电", "对应轨输出下降，正负对称性被破坏"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    # fixed 78xx / 79xx regulators and generic fixed
    m = re.search(r"(7[89]\d{2})", cid + " " + title)
    if m:
        code = m.group(1)
        neg = code.startswith("79")
        out = float(code[-2:])
        if neg:
            out = -out
        vin = num(title + " " + sub + " " + summ, r"输入\s*-?(\d+(?:\.\d+)?)\s*V", None)
        if vin is None:
            vin = num(title + " " + sub, r"(-?\d+(?:\.\d+)?)\s*V\s*(?:→|输入)", None)
        if vin is None:
            vin = num(sub, r"输入\s*[-−]?(\d+(?:\.\d+)?)\s*V", out + 5)
        vin_signed = -abs(vin) if neg else abs(vin)
        low_input = "欠压" in title or "欠压" in sub or "欠压" in summ or abs(vin_signed) - abs(out) < 2.1
        logic = (f"{code} 是三端固定线性稳压器，内部带隙基准与误差放大器驱动串联调整管，使输出稳定在标称 {fmt(out)}V。"
                 f"本电路输入为 {fmt(vin_signed)}V，输入输出压差约 {fmt(abs(vin_signed) - abs(out), 1)}V；"
                 + ("该压差低于最小 dropout 要求，实际输出会跌落（约 Vin − 1.5~2V），用于演示欠压临界特性。" if low_input else "压差充足（一般需 ≥2V），输出稳定在标称电压。")
                 + "输入/输出端滤波电容用于抑制纹波与改善瞬态响应。")
        formulas = [
            F("输出关系", "Vout ≈ min(Vreg, |Vin| − Vdo)" if low_input else f"Vout ≈ {fmt(out)} V（固定稳压）", f"{code} 标称 {fmt(out)}V" + ("；当前欠压，输出低于标称" if low_input else "")),
            F("稳压压差条件", "Vin − Vout ≥ Vdo（78/79 系列约 2V）", f"当前 |Vin|−|Vout| = {fmt(abs(vin_signed) - abs(out), 1)}V" + ("（临界/欠压）" if low_input else "（满足）")),
            F("功耗与效率", "Pd ≈ (Vin−Vout)·Iout；η ≈ Vout/Vin", f"理论效率约 {fmt(abs(out) / abs(vin_signed) * 100, 1)}%"),
            F("滤波电容作用", "C 抑制输入/输出纹波并改善负载瞬态", "通常取 100µF 电解 + 0.1µF 退耦"),
        ]
        if low_input:
            first_trigger = TF(f"接通 {fmt(vin_signed)}V 输入直流源", f"压差不足，输出电压低于标称 {fmt(out)}V（约输入减 dropout），随负载加重进一步下降，演示欠压临界现象")
        else:
            first_trigger = TF(f"接通 {fmt(vin_signed)}V 输入直流源", f"输出端电压表稳定显示约 {fmt(out)}V，电源指示灯亮")
        triggers = [
            first_trigger,
            TF("负载电流变化", "调整管压降自动补偿，输出电压基本保持恒定（受散热与压差限制）"),
            TF("输入电压变化（若有切换）", "只要维持压差条件，输出仍为标称值；低于 dropout 时输出跟随输入下降"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if cid.startswith("pwr-01-"):
        return {"logicAnalysis": meta["summary"] + " 12V 经 7805 内部调整管降至 +5V，输入/输出滤波电容稳定电压并抑制纹波。",
                "formulas": [F("输出", "Vout = +5.0 V", "7805 固定稳压"), F("压差/功耗", "Vdo≈2V；Pd=(12−5)·Iout", "输入 12V 时压差 7V"), F("效率", "η ≈ 5/12 ≈ 41.7%", "线性稳压，损耗主要在热")],
                "triggerFeedback": [TF("接通 12V 输入", "输出表显示 +5.00V，绿色电源灯点亮"), TF("负载变化", "输出电压保持 +5V，芯片发热随电流增大"), TF("输入滤波电容上电", "抑制上电纹波，双电压表读数稳定")]}
    return None


# --------------------------------------------------------------------------- #
# Motor / interface
# --------------------------------------------------------------------------- #

def interface_analysis(meta: dict) -> dict | None:
    cid = meta["id"]
    title = meta.get("title", "")
    sub = meta.get("subtitle", "")
    summ = meta.get("summary", "")
    text = _seed_meta(meta)

    if "l293d" in cid:
        init = re.search(r"初始\s*EN1=(\d)[/，,]\s*IN1=(\d)[/，,]\s*IN2=(\d)", title + " " + summ)
        if init:
            en0, in10, in20 = init.groups()
        else:
            en0, in10, in20 = "1", "1", "0"
        logic = ("L293D 内含双 H 桥功率驱动级，逻辑侧 VSS=5V、功率侧 VS=12V。"
                 "EN1 为使能端，IN1/IN2 控制半桥上下管组合：EN1=1 且 IN1≠IN2 时电流从 OUT1→OUT2（正转）或反向（反转）；"
                 "EN1=1 且 IN1=IN2 时两输出同电位实现能耗制动；EN1=0 时输出高阻，电机自由滑行。"
                 f"本电路开关初始状态 EN1={en0}、IN1={in10}、IN2={in20}。")
        formulas = [
            F("输出状态表", "EN1=1: IN1≠IN2 正/反转；IN1=IN2 刹车；EN1=0 高阻滑行", "H 桥真值表"),
            F("电机端电压", "V_M ≈ ±(VS − 2·VCE(sat)) ≈ ±10.4V（VS=12V）", "扣除上下管饱和压降"),
            F("转速/方向", "方向由 IN1−IN2 符号决定；平均电压 ∝ EN1 占空比 D", "PWM 调速时 n ∝ D"),
        ]
        triggers = [
            TF(f"初始状态 EN1={en0}, IN1={in10}, IN2={in20}", "电机按对应真值表状态启动（正转/反转/停止/刹车）"),
            TF("拨动 IN1/IN2 使两者电平互换", "H 桥电流反向，电机转向反转"),
            TF("拨动 EN1=0（或使能开关关闭）", "输出高阻，电机失去驱动自由滑行；EN1=1 恢复驱动"),
            TF("EN1=1 且 IN1=IN2 同高/同低", "两端等电位，电机能耗制动迅速停转"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "opto" in cid or "pc817" in cid or "4n25" in cid:
        typ = "PC817" if "pc817" in cid else "4N25"
        vl = num(title + " " + sub + " " + summ, r"(\d+)\s*V", 12)
        rin = _res(text, ("R1",)) or (330.0 if typ == "PC817" else 330.0)
        ct = "CTR 约 50%~600%" if typ == "PC817" else "CTR 约 20%~50%"
        inverted = any(k in (title + cid + summ) for k in ("npn-led", "npn-cascade", "反相灯控", "反相驱动", "级联"))
        logic = (f"光耦 {typ} 把 5V 控制侧与 {fmt(vl)}V 负载侧隔离：输入 5V 逻辑经 R1={fmt(rin)}Ω 限流驱动内部红外 LED，"
                 f"发光强度使输出侧光敏三极管导通（{ct}）。两侧没有共地直连，信号以光传递，可阻断负载侧浪涌反灌。"
                 + ("本电路光耦输出再经三极管/MOSFET 二级反相放大，因此输入与负载开关状态呈反相关系。" if inverted else "光耦输出直接/经上拉电阻控制负载支路，输入高电平时负载导通。"))
        if_ma = (5 - 1.2) / rin * 1000
        formulas = [
            F("输入侧 LED 电流", "IF = (5V − VF)/R1，VF≈1.2V", f"R1={fmt(rin)}Ω ⇒ IF≈{fmt(if_ma, 1)} mA"),
            F("隔离传输", "IC ≈ CTR · IF（受 CTR 范围与负载限制）", ct),
            F("输出侧", "导通时 VCE≈0.1~0.3V（饱和）；截止时 VCE≈Vload（上拉）", f"负载电源 {fmt(vl)}V"),
        ]
        triggers = [
            TF("IN_5V 开关置 1（5V 高电平）", f"内部 LED 点亮，光敏管导通，VCE 由约 {fmt(vl)}V 降到约 0.1~0.3V；" + ("二级反相后负载红灯熄灭" if inverted else "负载侧指示灯/负载导通")),
            TF("IN_5V 开关置 0（0V 低电平）", "内部 LED 熄灭，光敏管截止，VCE 回到负载电源电压；" + ("反相级输出使红灯点亮" if inverted else "负载侧指示灯熄灭")),
            TF("切换瞬间观察电压表 VCE", f"读数在约 {fmt(vl)}V 与 0.1V 之间翻转，验证隔离传输"),
            TF("调整 R1 或负载电阻", "IF 与 IC 改变，影响饱和深度与负载亮度/驱动能力"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "relay" in cid and "irlz44n" not in cid and "mosfet" not in cid:
        tr = "TIP122" if "tip122" in cid else ("2N3904" if "2n3904" in cid else "2N2222")
        rb = num(title + " " + sub + " " + summ, r"Rb\s*=\s*([\d.]+)\s*k?Ω", None)
        if rb is None:
            m = re.search(r"Rb\s*=\s*([\d.]+)\s*Ω", title + " " + sub)
            rb = float(m.group(1)) if m else 1000.0
        else:
            rb = rb * 1000 if "kΩ" in title + sub else rb
        ib = (5 - 0.7) / rb * 1000
        logic = (f"{tr} 作为低边开关驱动 12V 继电器线圈：控制端 5V 经基极电阻 Rb={fmt(rb)}Ω 注入基极电流使三极管导通，线圈得电吸合。"
                 "线圈两端反向并联 1N4007 续流二极管：关断瞬间线圈电流不能突变，二极管提供泄放回路，把反向电动势钳位在约 −0.7V，保护三极管不被击穿。"
                 "COM 触点切换 NC（常闭，红灯）与 NO（常开，绿灯）两路指示灯。")
        formulas = [
            F("基极电流", "Ib = (Vctrl − VBE)/Rb", f"=(5−0.7)/{fmt(rb)}Ω ≈ {fmt(ib, 2)} mA"),
            F("饱和条件", "β·Ib > Ic(sat) = (12 − VCE(sat))/Rcoil", "达林顿/高 β 管所需 Ib 更小" if tr == "TIP122" else "普通 NPN 需足够基流"),
            F("续流保护", "关断时 VL = −Vd ≈ −0.7V（二极管钳位）", "避免 VCE 过压损坏"),
        ]
        triggers = [
            TF("控制开关置 1（5V 高电平）", "三极管饱和导通，线圈吸合，COM 从 NC 红灯切换到 NO 绿灯"),
            TF("控制开关置 0（0V）", "三极管截止，线圈失电释放，触点回到 NC，红灯亮绿灯灭"),
            TF("线圈关断瞬间", "1N4007 续流二极管导通泄放感应电流，保护三极管"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if "mosfet" in cid or "irlz44n" in cid:
        logic = ("IRLZ44N 是逻辑电平 N 沟道功率 MOSFET，5V 逻辑电压即可使栅极充分增强。"
                 "采用低边开关接法：负载接 12V 与漏极之间，源极接地，逻辑高电平加到栅极（经栅极电阻）时 RDS(on) 很低（毫欧级），"
                 "负载电流流过；栅极低电平时沟道关断，负载断电。感性负载（电机/继电器）并联 1N4007 续流二极管吸收反峰。")
        formulas = [
            F("导通条件", "VGS > VGS(th)（IRLZ44N 约 1~2V，5V 充分导通）", "逻辑电平直接驱动"),
            F("导通压降/电流", "VDS ≈ ID·RDS(on)（RDS(on)≈0.022Ω）", "大电流下损耗远低于三极管"),
            F("负载电流", "ID ≈ (12 − VDS)/Rload", "由负载阻抗决定"),
            F("栅极驱动", "静态栅极电流≈0，仅在开关瞬间充放电 Qg", "可串小电阻抑制振荡"),
        ]
        triggers = [
            TF("GATE/CTRL 开关置 1（5V 高电平）", "VGS 升高使 MOSFET 导通，负载（电机/灯/蜂鸣器/LED）得电工作"),
            TF("GATE/CTRL 开关置 0（0V）", "沟道关断，负载断电；电机/继电器能量经续流二极管释放"),
            TF("切换感性负载的瞬间", "续流二极管导通钳位漏极反峰，保护 MOSFET"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    if any(k in cid for k in ("2n2222", "2n3904", "tip122", "bjt")):
        tr = "TIP122" if "tip122" in cid else ("2N3904" if "2n3904" in cid else "2N2222")
        rb = num(title + " " + sub + " " + summ, r"Rb\s*=\s*([\d.]+)\s*k?Ω", None)
        if rb is None:
            rb = 1000.0
        elif "kΩ" in title + sub + summ and rb < 50:
            rb *= 1000
        if rb < 50 and "kΩ" in title:
            rb *= 1000
        ib = (5 - 0.7) / rb * 1000
        load = "电机" if "motor" in cid else "蜂鸣器" if "buzzer" in cid else "双路 LED" if "dual-led" in cid or "led-array" in cid else "灯泡/照明灯" if "lamp" in cid or "light" in cid else "继电器" if "relay" in cid else "负载"
        beta = "β≥1000（达林顿）" if tr == "TIP122" else "β≈100~300"
        logic = (f"{tr} 接成低边开关驱动 12V {load}：5V 控制信号经基极电阻 Rb={fmt(rb)}Ω 注入基极电流 Ib，使发射结正偏、集电极反偏进入饱和导通，"
                 f"集电极-发射极近似短接把负载低端拉到地，{load}得电；控制端回 0 时三极管截止，负载失电。"
                 + ("TIP122 达林顿结构电流增益极高，较小基极电流即可驱动更大负载。" if tr == "TIP122" else "Rb 越大基极电流越小，带载能力/饱和深度越弱，用于对比基极驱动匹配。"))
        formulas = [
            F("基极电流", "Ib = (Vctrl − VBE)/Rb", f"=(5−0.7)/{fmt(rb)}Ω ≈ {fmt(ib, 3)} mA"),
            F("饱和条件", f"β·Ib ≫ Ic(sat)（{beta}）", "β·Ib 大于负载所需电流时进入饱和"),
            F("负载电流", "Ic ≈ (12 − VCE(sat))/R_load（LED 支路另扣 ~2V 正向压降）", "负载类型决定具体电流"),
            F("管子功耗", "P ≈ VCE(sat)·Ic（饱和时很小）", "若线性区则会发热"),
        ]
        triggers = [
            TF("CTRL/IN 开关置 1（5V 高电平）", f"{tr} 饱和导通，12V {load}得电工作（亮/转/响）"),
            TF("CTRL/IN 开关置 0（0V）", f"基极无电流，{tr} 截止，{load}断电停止"),
            TF("对比不同 Rb 档位（若切换）", "Rb 越大 Ib 越小；过小 Ib 可能导致饱和不足、负载变弱"),
            TF("电机/感性负载关断瞬间", "续流二极管导通吸收反峰电压，保护三极管"),
        ]
        return {"logicAnalysis": logic, "formulas": formulas, "triggerFeedback": triggers}

    return None


# --------------------------------------------------------------------------- #
# MCU 8051
# --------------------------------------------------------------------------- #

def mcu_analysis(meta: dict) -> dict:
    cid = meta["id"]
    summ = meta.get("summary", "")
    base = summ
    formulas: list[dict] = []
    triggers: list[dict] = []
    extra = ""

    if cid.startswith("mcu-01-"):
        extra = ("程序将运行状态组织为有限状态机：Timer0 每 50ms 中断一次，20 次中断为 1 秒并递减倒计时；倒计时到 0 切换到下一相位，"
                 "按照相位表点亮东西/南北方向的红、黄、绿 LED，同时主循环用 P0/P2 动态扫描两位共阳数码管显示剩余秒数。"
                 "P3.2/INT0 下降沿触发外部中断，立即保存当前相位并进入东西南北全红应急状态，再次触发恢复。")
        formulas = [F("定时中断节拍", "T_tick = (65536−TH0TH1)·12/f_osc", "11.0592MHz、方式1 约 50ms 中断"), F("1 秒计时", "N = 1s / 50ms = 20 次中断", "软件计数分频"), F("倒计时", "remain = remain − 1；remain=0 ⇒ 相位切换并重装", "数码管动态刷新"), F("动态扫描", "f_scan = 1/(2×单字延时) ≫ 50Hz", "消隐避免鬼影")]
        triggers = [TF("上电运行", "进入初始相位，绿灯/红灯点亮，两位数码管从设定值倒计时"), TF("倒计时减到 0", "相位状态机切换，东西与南北灯色互换并重装倒计时"), TF("按下 K1（INT0 应急按钮）", "立即切换全红应急模式，倒计时暂停/保持；再次触发恢复"), TF("50ms 定时中断", "节拍计数加 1，每 20 次减 1 秒并刷新数码管")]
    elif cid.startswith("mcu-02-"):
        extra = ("固件按 HD44780 时序初始化 LM016L：设置 8 位总线、2 行显示、开显示关光标，然后写入两页字符串；P0 口外接 10k 上拉排阻提供高电平驱动能力。"
                 "主循环检测 K1 按键并消抖，每次按下翻页并清屏写入另一页内容。")
        formulas = [F("指令/数据周期", "使能脉冲 E 高电平宽度 ≥450ns，整条指令 ≈37µs", "HD44780 8 位模式"), F("字符显示", "LM016L = 16×2 字符，DDRAM 两行各 16 字节", "共 32 字符"), F("键消抖", "检测到低电平后延时 10~20ms 再确认", "防止机械抖动误翻页"), F("P0 上拉", "RESPACK-8 10kΩ 提供高电平输出能力", "8051 P0 为开漏")]
        triggers = [TF("上电复位", "LCD 初始化后显示第一页两行字符串"), TF("按下 K1 按键", "消抖识别后清屏并写入下一页内容"), TF("再次按下 K1", "页面循环切换回第一页"), TF("观察 P0 与 E/RS/RW 波形（调试时）", "按 HD44780 时序逐字节输出")]
    elif cid.startswith("mcu-03-"):
        extra = ("固件把 8 位花样数据按 MSB 先出移位写入 CD4094 数据端 D，在 CLK 上升沿逐位移入内部移位寄存器，8 位送完后给 STB 一个上升沿把数据锁存到并行输出 Q0~Q7，"
                 "从而只用 P2.0~P2.2 三根线控制 8 路 LED；主循环依次输出交替闪烁、双向对撞、单灯流水等花样。")
        formulas = [F("串行位数", "N = 8 bit/帧；f_out = f_clk_shift/8", "三线串行扩展"), F("锁存", "STB↑：Q0~Q7 ← 移位寄存器内容", "输出在移位时保持稳定"), F("IO 占用", "3 根（D、CLK、STB）扩展 8 路输出", "节省 5 个 I/O")]
        triggers = [TF("上电运行", "8 路 LED 开始按交替/对撞/流水花样循环"), TF("每个 CLK 上升沿", "数据位移入一位（MSB 先入）"), TF("8 位送完 STB 产生上升沿", "新一帧 8 位数据同时出现在 Q0~Q7 LED 上")]
    elif cid.startswith("mcu-04-"):
        extra = ("固件按四相八拍（半步）相序表依次向 ULN2003A 输出励磁码：A→AB→B→BC→C→CD→D→DA，每拍间隔由延时决定转速；"
                 "ULN2003A 达林顿阵列把 8051 口线电流放大到足以驱动步进电机绕组，同时 P1 口探针/相序 LED 显示当前励磁相位；K1 按键切换方向。")
        formulas = [F("步距角", "八拍：步距 = 整步角/2（常见 5.625°/半步）", "四相八拍驱动"), F("转速", "n ∝ 1 / (8·T_step)", "T_step 为每拍延时"), F("相序", "A→AB→B→BC→C→CD→D→DA 循环", "正序正转、逆序反转")]
        triggers = [TF("上电运行", "ULN2003A 按八拍相序轮流导通，步进电机连续转动"), TF("每个节拍延时到达", "切换到下一拍励磁码，相序 LED 跟随移动"), TF("按下 K1 方向键", "相序表逆序输出，电机平滑反转")]
    elif cid.startswith("mcu-05-"):
        extra = ("Timer1 方式 2（8 位自动重装）产生 9600bps 波特率，SCON 设 8-N-1 串口模式；主循环轮询 RI 接收字节，"
                 "对 '?' 返回帮助字符串，对 '1'/'0' 控制 LED 亮灭，其余字符原样回显到虚拟终端。")
        formulas = [F("波特率", "f_baud = (2^SMOD/32)·f_osc/(12·(256−TH1))", "11.0592MHz、SMOD=0、TH1=0xFD ⇒ 9600bps 零误差"), F("帧格式", "1 起始位 + 8 数据位 + 1 停止位", "8-N-1"), F("字符时间", "T_char = 10/9600 ≈ 1.04 ms", "全双工通信")]
        triggers = [TF("打开虚拟终端并运行", "终端显示启动提示，LED 处于初始状态"), TF("在终端键入 '1'", "固件解析命令并点亮受控 LED，可回显确认"), TF("键入 '0'", "熄灭受控 LED"), TF("键入 '?'", "终端返回可用指令帮助；其他字符原样回显")]
    elif cid.startswith("mcu-06-"):
        extra = ("Timer0 产生基准定时中断，固件在其中累计 500ms 翻转秒点标志、每 1 秒秒加 1 并处理进位（秒 60→分、分 60→时、时 24→0）；"
                 "主循环动态扫描 6 位共阳数码管显示 HH.MM.SS，四按键分别为选择位、加、减、确认，选中位闪烁提示当前调时对象。")
        formulas = [F("计时基准", "1s = N_tick × T_tick；0.5s 翻转冒号/秒点", "Timer0 中断分频"), F("进制回绕", "秒、分：mod 60；时：mod 24", "边界自动回绕"), F("扫描刷新", "每位点亮时间 1~2ms，整屏刷新 ≥50Hz", "6 位动态扫描无闪烁"), F("调时", "加/减键对选中位 ±1 并按进制回绕", "选择键切换位置")]
        triggers = [TF("上电运行", "6 位共阳数码管按 24 小时制走时，秒点每秒闪烁"), TF("按选择键", "选中位（时/分/秒）开始闪烁，进入调时状态"), TF("按加/减键", "选中位数值 ±1，越界按 60/24 回绕"), TF("按确认键", "保存并退出调时，时钟从新值继续走时")]
    elif cid.startswith("mcu-07-"):
        extra = ("Timer0 定时中断以 200Hz 频率运行，每个周期计数 0~4（5 个时隙），根据当前档位占空比 30%/60%/100% 在高电平计数值时输出 PWM=1、其余输出 0，"
                 "经 IRLZ44N 驱动 12V 电机；档位同时用共阳数码管与绿/黄/红 LED 指示，K1 按键循环切换三档。")
        formulas = [F("PWM 频率", "f_PWM = 1/(T_pwm) = 200 Hz（定时中断周期 5ms）", "软件 PWM 由 Timer0 产生"), F("占空比", "D = T_on/T_pwm = 30% / 60% / 100%", "三档速度"), F("平均电压/转速", "V_avg = D·12V；n ≈ K·(V_avg − Ia·Ra)", "转速随 D 增大而升高"), F("档位指示", "数码管 1/2/3 + 绿/黄/红 LED", "同步显示当前档")]
        triggers = [TF("上电运行", "默认 1 档 30% 占空比，电机低速转动，绿灯亮、数码管显示 1"), TF("按下 K1", "切换到 2 档 60%，平均电压升高、转速加快，黄灯亮"), TF("再按 K1", "切换到 3 档 100%，电机全速转动，红灯亮"), TF("继续按 K1", "循环回到 1 档 30%")]
    elif cid.startswith("mcu-08-"):
        extra = ("固件采用逐行扫描法：P1.4~P1.7 依次输出低电平选中一行，读取 P1.0~P1.3 列线；若某列为低则记录行列号，"
                 "经 10~20ms 延时确认消抖后查表得到键值 0~F，送 P0 口共阳数码管显示并点亮命中绿灯。")
        formulas = [F("按键数", "4 行 × 4 列 = 16 键（0~9、A~F）", "仅占 8 根 I/O"), F("扫描", "逐行拉低一行、读列线，列低⇒该行列交叉键按下", "P1 高四位行/低四位列"), F("消抖", "首次检测后延时 10~20ms 复测", "过滤机械抖动"), F("显示", "键值查七段表送 P0 共阳数码管", "十六进制 0~F")]
        triggers = [TF("上电运行", "数码管待机显示初始字符，绿灯灭"), TF("点击矩阵键盘任意按键（如 1/5/9/A）", "扫描定位行列，数码管立即显示对应键值，绿灯点亮"), TF("松开按键", "键值保持显示，等待下一次按键"), TF("按下不同键", "显示随键值更新")]
    elif cid.startswith("mcu-09-"):
        extra = ("固件按 ADC0808 时序：输出通道地址并给 ALE/START 脉冲启动转换，查询 EOC 变高表示转换完成，再给 OE 读出 8 位数字量 D（0~255）；"
                 "随后执行定点式 (D×50+128)/256 得到 0.0~5.0V 的十分位数，拆位送两位共阳数码管动态显示并点亮小数点。")
        formulas = [F("量化关系", "D = Vin/Vref × 255（Vref=5V）", "8 位 ADC0808"), F("电压换算", "V = D × 5.0 / 256；定点式 (D×50+128)/256 得 0.1V 单位", "保留 1 位小数显示"), F("转换时序", "START/ALE → EOC 等待 → OE 读数", "逐次逼近转换时间约 100µs"), F("刷新", "主循环持续采样并动态扫描数码管", "实时电压表")]
        triggers = [TF("上电运行", "ADC 持续采样并在两位数码管显示当前电压（如 2.5V 对应 2.5）"), TF("点击 SW1 切换输入到 2.5V", "转换值约 128，数码管显示 2.5"), TF("点击 SW1 切换到 4.5V", "转换值约 230，数码管显示 4.5"), TF("改变模拟输入电压", "读数随采样值实时刷新")]
    elif cid.startswith("mcu-10-"):
        extra = ("固件配置 TCON 中 IT0=IT1=1（下降沿触发）及 IE 中 EX0=EX1=1，进入主循环动态扫描两位共阳数码管；"
                 "K1 在 INT0 触发中断服务程序使计数值加 1（99 回绕到 00），K2 在 INT1 触发使计数值减 1（00 回绕到 99），并点亮绿/红 LED 表示最近一次增减方向。")
        formulas = [F("中断触发", "IT0=IT1=1 ⇒ 下降沿触发外部中断", "INT0=P3.2，INT1=P3.3"), F("计数范围", "00~99，mod 100 回绕", "两位 BCD 显示"), F("显示拆位", "十位 = N/10，个位 = N%10", "动态扫描"), F("响应", "中断延迟为几个机器周期（µs 级）", "远快于机械按键")]
        triggers = [TF("点击 K1 按钮", "INT0 下降沿触发中断，计数值 +1，绿灯指示最近为加"), TF("点击 K2 按钮", "INT1 下降沿触发中断，计数值 −1，红灯指示最近为减"), TF("计数值在 99 继续加 / 00 继续减", "自动回绕到 00 / 99，无非法显示"), TF("无按键时", "主循环持续扫描数码管，显示稳定")]
    elif cid.startswith("mcu-11-"):
        extra = ("固件将 4 套花样（单灯流水、双向奔赴、奇偶交替、渐进累积）各做成 8 字节查表数据，主循环延时输出当前表；"
                 "K1 按键改变模式索引 1~4，同步送数码管显示当前模式编号并点亮对应彩灯。")
        formulas = [F("花样数", "模式 1~4，每个模式 8 拍 LED 状态", "查表法"), F("刷新节拍", "T_frame = N_step × T_delay", "延时决定流水速度"), F("端口映射", "P1 口 8 位 ↔ 8 路四色 LED", "低有效/高有效按电路定义"), F("模式索引", "mode = (mode % 4) + 1", "按键循环切换")]
        triggers = [TF("上电运行", "默认模式 1 单灯流水，数码管显示 1"), TF("按下 K1", "切换到模式 2 双向对撞，数码管显示 2"), TF("再次按 K1", "依次切换模式 3 奇偶交替、模式 4 渐进累积"), TF("继续按 K1", "回绕到模式 1 循环")]
    elif cid.startswith("mcu-12-"):
        extra = "主循环把 8 位计数变量从 0x00 加到 0xFF 后回绕，取反后送 P1 口以低有效驱动 8 路 LED，LED 二进制亮度直观对应 0~255。"
        formulas = [F("计数范围", "0~255（0x00~0xFF），mod 256", "8 位无符号"), F("显示映射", "P1 = ~count（低有效点亮）", "LED 亮灭对应二进制位"), F("节拍", "计数值每 T_delay 加 1", "延时控制速度")]
        triggers = [TF("上电运行", "LED 按 00000000→11111111 二进制递增闪烁"), TF("计数值到 255", "下一拍回绕到 0，重新开始"), TF("观察 8 路 LED", "各位按 2^0~2^7 权值依次增亮")]
    elif cid.startswith("mcu-13-"):
        extra = "8 位计数变量从 0xFF 递减到 0x00，下溢后自动回绕到 0xFF，取反送 P1 显示，演示无符号字节下溢行为。"
        formulas = [F("计数范围", "255→0，mod 256 递减", "8 位无符号"), F("显示映射", "P1 = ~count", "低有效 LED"), F("节拍", "每 T_delay 减 1", "延时决定速度")]
        triggers = [TF("上电运行", "LED 由全亮 11111111 开始递减熄灭"), TF("计数到 0 后下一拍", "无符号下溢回绕到 0xFF，LED 重新全亮"), TF("观察过程", "8 位二进制按递减规律变化")]
    elif cid.startswith("mcu-14-"):
        extra = "固件用查表输出 4 位反射格雷码序列（0,1,3,2,6,7,5,4,12,13,15,14,10,11,9,8），任意相邻状态仅一位变化，与普通二进制计数形成对比。"
        formulas = [F("格雷码", "G = B ⊕ (B>>1)", "反射格雷码"), F("序列", "0~15 共 16 个状态循环", "每步仅 1 位翻转"), F("显示", "4 位输出映射到 LED", "低有效按电路定义")]
        triggers = [TF("上电运行", "4 路 LED 按格雷序列循环点亮"), TF("每一步计数", "与上一步相比仅一颗 LED 翻转，无多位竞争"), TF("循环到 15 后", "回到 0 继续循环")]
    elif cid.startswith("mcu-15-"):
        extra = "主循环用一个 1 位变量在 P1 口左右移位：先左移直到第 8 位，再改为右移回到第 1 位，边界自动反向，形成霹雳游侠式乒乓扫描。"
        formulas = [F("扫描", "每次左移/右移到相邻位，到边界反向", "8 路 LED"), F("往返周期", "T = 2×(8−1)×T_delay = 14T_delay", "乒乓往返"), F("边界条件", "bit7→右移，bit0→左移", "避免移出丢失")]
        triggers = [TF("上电运行", "单颗 LED 从左向右逐位扫描"), TF("到达最右端", "方向切换为向左扫描回最左端"), TF("循环运行", "左右往返持续进行，速度由延时决定")]
    elif cid.startswith("mcu-16-"):
        extra = "固件让 P1 口 LED 从全灭逐级点亮（累加掩码）直至全亮，再逐级熄灭（递减掩码）回到全灭，模拟 VU 电平柱/进度条。"
        formulas = [F("点亮数量", "n = 0→8→0 对称变化", "8 路 LED"), F("掩码", "out = (0xFF << (8−n)) 或逐位置 1/清 0", "查表/移位实现"), F("周期", "T = 16×T_delay", "填充与回落各 8 拍")]
        triggers = [TF("上电运行", "LED 由下往上逐颗点亮直至全亮"), TF("达到全亮", "再逐颗熄灭回落到全灭"), TF("循环运行", "形成对称的充电/放电柱状效果")]
    elif cid.startswith("mcu-17-"):
        extra = "固件把 SOS 编码为“... --- ...”：每拍按点(短)/划(长)/间隔延时输出，三短后暂停、三长后暂停、再三短，循环发送；8 路 LED 可同步显示节拍。"
        formulas = [F("摩尔斯编码", "S = ···（3 短），O = −−−（3 长）；SOS = ··· −−− ···", "国际求救码"), F("时间比例", "划 = 3·点；字符内间隔 = 1·点；字符间 = 3·点", "标准时序"), F("输出", "P1 口 LED 随键控通断", "节拍由延时实现")]
        triggers = [TF("上电运行", "LED 按三短三长三短的节拍闪烁"), TF("短码阶段", "快速闪 3 次（···）"), TF("长码阶段", "持续亮 3 次较长时间（−−−），随后重复 SOS")]
    elif cid.startswith("mcu-18-"):
        extra = "固件依次输出 0F/F0、AA/55、33/CC、C3/3C 四组互补字节并交替闪烁，每组持续若干拍后切换，用于演示 8 位端口掩码与位操作。"
        formulas = [F("互补掩码", "A 与 ~A 成对出现（0F↔F0、AA↔55、33↔CC、C3↔3C）", "每组亮灭互补"), F("位权", "低位半字节与高位半字节交替", "4 组×2 状态"), F("切换", "每组保持 N 拍后切下一组", "延时控制")]
        triggers = [TF("上电运行", "LED 按 0F/F0 交替闪烁"), TF("每组保持时间到", "依次切换到 AA/55、33/CC、C3/3C"), TF("四组轮完", "回到 0F/F0 循环")]
    elif cid.startswith("mcu-19-"):
        extra = "主循环检测 K1 按键，消抖确认后对单灯掩码执行 RL 循环左移一条指令，输出到 P1 口；每按一次仅移动一位，松开不重复。"
        formulas = [F("移位", "mask = RL(mask,1)（循环左移 1 位）", "8051 RL 指令"), F("单灯", "mask 初值只有一个 1，共 8 个位置循环", "8 拍回到起点"), F("消抖", "按下延时确认，等待释放后再响应", "一次按键移一位")]
        triggers = [TF("上电运行", "单颗 LED 停在初始位置"), TF("按下 K1 并松开", "LED 左移一位，仅移动一格"), TF("连续按 8 次", "LED 循环回到初始位置")]
    elif cid.startswith("mcu-20-"):
        extra = "P0 口查表输出共阳数码管 0~9 段码，主循环每延时 T 将索引 0→9→0 循环，由段码表控制 a~g 点亮组合。"
        formulas = [F("段码", "seg = TABLE[idx]，共阳低有效", "0~9 十字节表"), F("循环", "idx = (idx+1) mod 10", "每 T 秒更新"), F("显示", "P0 直接驱动共阳数码管", "限流电阻")]
        triggers = [TF("上电运行", "数码管从 0 开始逐秒递增显示"), TF("显示 9 后下一拍", "回绕显示 0"), TF("持续运行", "0~9 稳定循环计数")]
    elif cid.startswith("mcu-21-"):
        extra = "段码表按倒序查表：9→8→…→0→9 循环，适合做倒计时/发射前显示演示。"
        formulas = [F("倒序", "idx = (idx−1) mod 10，初值 9", "倒计时序列"), F("段码", "P0 = TABLE[idx]（共阳）", "0~9 显示"), F("节拍", "每 T 秒切换一位", "延时控制")]
        triggers = [TF("上电运行", "数码管从 9 开始倒序显示"), TF("显示到 0 后", "自动回到 9 开始下一轮倒计时"), TF("持续运行", "9→0→9 循环")]
    elif cid.startswith("mcu-22-"):
        extra = "固件使用完整 16 字节段码表覆盖 0~9 与 A/b/C/d/E/F，索引 0~15 循环送 P0 共阳数码管显示。"
        formulas = [F("十六进制", "idx = 0~15（0x0~0xF）", "16 字节段码表"), F("字符映射", "0~9, A, b, C, d, E, F", "共阳段码"), F("循环", "idx = (idx+1) mod 16", "每 T 秒更新")]
        triggers = [TF("上电运行", "数码管依次显示 0~9"), TF("继续计数", "显示 A、b、C、d、E、F"), TF("F 之后下一拍", "回绕到 0 循环")]
    elif cid.startswith("mcu-23-"):
        extra = "主循环无阻塞轮询 K1：置位 running 标志则每 1 秒计数 0~9 循环，按下 K1 消抖后翻转 running，暂停时保持当前数字，继续后从原值接着计。"
        formulas = [F("状态", "running ∈ {0,1}，K1 翻转", "单键启停"), F("计数", "running=1 时每 1s idx=(idx+1) mod 10", "0~9 秒表"), F("暂停", "running=0 保持显示值", "无阻塞轮询")]
        triggers = [TF("上电运行", "计数启动，数码管每秒递增 0~9"), TF("按下 K1", "暂停计数，当前数字保持点亮"), TF("再按 K1", "恢复计数，从暂停值继续递增")]
    elif cid.startswith("mcu-24-"):
        extra = "主循环分别检测 K1/K2 并消抖：K1 使设定值加 1、K2 减 1，结果与 0x0F 按位与自动回绕 0~F，送共阳数码管显示。"
        formulas = [F("设定范围", "value = (value ± 1) & 0x0F", "0~F 掩码回绕"), F("按键", "K1 加一 / K2 减一", "独立消抖"), F("显示", "P0 = TABLE[value]", "十六进制字符")]
        triggers = [TF("上电运行", "数码管显示初始设定值"), TF("按 K1", "数值加 1，F→0 自动回绕"), TF("按 K2", "数值减 1，0→F 自动回绕"), TF("持续按键", "在 0~F 范围内自由设定")]
    elif cid.startswith("mcu-25-"):
        extra = "定时/延时每 1 秒使秒计数 0→59 循环；显示部分用 DIV AB 把值拆成十位与个位，分别查段码送 P0/P2 并轮流点亮两位共阳数码管实现动态扫描。"
        formulas = [F("计数", "sec = (sec+1) mod 60", "00~59 秒循环"), F("拆位", "十位 = sec/10，个位 = sec%10（DIV AB）", "8051 除法指令"), F("动态扫描", "交替点亮十位/个位，刷新率 ≥50Hz", "视觉暂留")]
        triggers = [TF("上电运行", "两位数码管从 00 开始每秒递增"), TF("到 59 后下一秒", "回绕到 00 重新计数"), TF("观察显示", "动态扫描无明显闪烁/鬼影")]
    elif cid.startswith("mcu-26-"):
        extra = "从 10 开始每秒减 1，减到 00 后自动重装 10 继续倒计时，两级数码管动态扫描显示。"
        formulas = [F("倒计时", "n = n−1；n<0 ⇒ n=10", "10→00 自动重装"), F("显示", "十位=n/10，个位=n%10", "动态扫描"), F("时基", "1s 减 1 次", "延时/定时器")]
        triggers = [TF("上电运行", "数码管从 10 开始逐秒倒数"), TF("显示到 00", "自动重装 10 开始下一轮倒计时"), TF("持续运行", "10→00 循环重复")]
    elif cid.startswith("mcu-27-"):
        extra = "小时变量按 00→23→00 模 24 递增，拆位后两位动态扫描显示，模拟 24 小时制数字钟的小时模块。"
        formulas = [F("计数", "hour = (hour+1) mod 24", "00~23"), F("显示拆位", "十位=hour/10，个位=hour%10", "动态扫描"), F("时基", "每 1 小时等效计时单位 +1", "仿真中加速显示")]
        triggers = [TF("上电运行", "两位数码管按小时递增显示"), TF("显示到 23 后", "下一拍回到 00，完成 24 小时循环"), TF("持续运行", "00→23 模 24 计数")]
    elif cid.startswith("mcu-28-"):
        extra = "固件通过 DATA/CLK/STB 三线把 8 位二进制计数值串行写入 CD4094，每计数值加 1 就刷新一次并行输出驱动 8 路 LED，实现 00H~FFH 二进制计数。"
        formulas = [F("计数", "count = 0x00~0xFF（mod 256）", "8 位二进制"), F("串行写入", "3 根线 D/CLK/STB 送 8 位", "CD4094 移位+锁存"), F("显示", "Q0~Q7 驱动 8 路 LED", "实时二进制")]
        triggers = [TF("上电运行", "8 路 LED 按二进制计数递增"), TF("每个计数更新", "三线串行写入新值并锁存到 Q0~Q7"), TF("计数到 FFH 后", "回绕到 00H 重新计数")]
    elif cid.startswith("mcu-29-"):
        extra = "固件维护方向标志 dir，正转按 A→AB→B→BC→C→CD→D→DA 顺序、反转按逆序输出励磁码到 ULN2003A；K1 按键消抖后翻转 dir，使步进电机平滑换向。"
        formulas = [F("相序", "正转 A→AB→…→DA；反转逆序 DA→…→A", "四相八拍"), F("换向", "dir = !dir，K1 翻转方向标志", "平滑换向"), F("转速", "每拍延时固定，n ∝ 1/(8·T_step)", "由节拍延时决定")]
        triggers = [TF("上电运行", "步进电机按正序连续顺时针转动，相序 LED 跟随"), TF("按下 K1", "方向标志翻转，励磁相序逆序输出，电机平滑反转"), TF("再次按下 K1", "恢复顺时针转动")]
    elif cid.startswith("mcu-30-"):
        extra = "固件用档位标志选择两种每拍延时：高速档延时短、低速档延时长，相序表仍为四相八拍；K1 按键在高低速之间切换。"
        formulas = [F("转速", "n ∝ 1/(8·T_step)", "T_step 为每拍延时"), F("双速", "高速 T_high < 低速 T_low", "K1 切换档位"), F("步距", "八拍半步驱动", "ULN2003A 功率放大")]
        triggers = [TF("上电运行", "步进电机以默认档位节奏转动"), TF("按下 K1", "每拍延时改变，电机切换高速/低速，声音与相序 LED 节奏变化"), TF("再次按下 K1", "切回另一档速度")]
    elif cid.startswith("mcu-31-"):
        extra = "INT0/INT1 配置为下降沿触发且高优先级：INT0 中断服务程序置报警标志 alarm=1（红灯亮、绿灯灭），INT1 中断服务程序清 alarm=0 恢复正常绿灯；主循环只根据标志刷新 LED。"
        formulas = [F("锁存", "alarm 标志：INT0 中断置 1，INT1 中断清 0", "双中断置位/复位"), F("输出", "alarm=1 ⇒ 红灯亮；alarm=0 ⇒ 绿灯亮", "互斥指示"), F("触发", "IT0=IT1=1 下降沿触发", "按钮 K1/K2")]
        triggers = [TF("上电初始", "alarm=0，绿灯亮表示正常"), TF("点击 K1（INT0）", "下降沿触发中断，alarm 置 1，红灯亮报警并锁存"), TF("报警期间再触发 K1", "报警保持，不会自行恢复"), TF("点击 K2（INT1）", "中断清零 alarm，红灯灭、绿灯恢复")]
    elif cid.startswith("mcu-32-"):
        extra = "固件将双灯掩码按 FC/F9/F3/E7/CF/9F/3F/7E 循环输出，相邻两灯同步移位形成成对流水。"
        formulas = [F("双灯掩码", "相邻两位为 0（低有效点亮），循环右/左移", "8 拍一周期"), F("循环", "掩码序列 FC→F9→F3→E7→CF→9F→3F→7E→FC", "两灯同步"), F("节拍", "每 T_delay 更新一次", "速度可调")]
        triggers = [TF("上电运行", "相邻两颗 LED 成对循环流动"), TF("一周期 8 拍结束", "回到 FC 起始状态继续"), TF("持续运行", "双灯同步流水持续进行")]
    elif cid.startswith("mcu-33-"):
        extra = "固件以中心两位为起点向两侧对称扩展（0x18→0x3C→0x7E→0xFF）再逆过程收回中心，形成绽放/汇聚脉冲灯。"
        formulas = [F("扩散", "中心 00011000 → 00111100 → 01111110 → 11111111", "向两侧对称扩展"), F("汇聚", "逆序返回中心，循环", "对称收回"), F("周期", "8 拍一周期（4 扩 + 4 收）", "T_delay 控制速度")]
        triggers = [TF("上电运行", "LED 从中心两颗开始向两侧点亮"), TF("达到全亮", "再逐层从两侧熄灭收回中心"), TF("循环运行", "形成中心扩散/汇聚脉冲效果")]
    elif cid.startswith("mcu-34-"):
        extra = "固件用查表输出非连续序列：先显示偶数 0、2、4、6、8，再显示奇数 1、3、5、7、9，循环轮播，展示查表映射的灵活性。"
        formulas = [F("序列", "0,2,4,6,8,1,3,5,7,9 循环", "偶数组 + 奇数组"), F("查表", "P0 = TABLE[idx]", "共阳数码管"), F("节拍", "每 T 秒切下一数字", "延时控制")]
        triggers = [TF("上电运行", "数码管依次显示 0、2、4、6、8"), TF("偶数序列结束", "自动切换到 1、3、5、7、9"), TF("10 个数字轮完", "回到 0 循环")]
    elif cid.startswith("mcu-35-"):
        extra = "主循环计数 0→99 循环，拆成十位/个位后两位共阳数码管动态扫描，提供全量程两位计数显示。"
        formulas = [F("计数", "count = (count+1) mod 100", "00~99"), F("拆位", "十位=count/10，个位=count%10", "动态扫描"), F("刷新", "两位轮流点亮，刷新率 ≥50Hz", "无闪烁")]
        triggers = [TF("上电运行", "两位数码管从 00 开始快速递增"), TF("到 99 后下一拍", "回绕到 00 继续计数"), TF("观察显示", "00~99 全量程循环")]
    else:
        # Generic MCU fallback
        extra = "主程序完成外设初始化后进入循环，按定时/中断节拍更新输出并刷新显示；按键/外部事件通过查询或中断响应。"
        formulas = [F("节拍", "T = N·T_machine（12/f_osc）", "8051 机器周期"), F("输出更新", "端口输出由查表/算法产生", "循环刷新")]
        triggers = [TF("上电运行", "外设初始化并进入主循环"), TF("输入/按键事件", "程序更新对应输出与显示")]

    return {
        "logicAnalysis": base + (" " + extra if extra else ""),
        "formulas": formulas,
        "triggerFeedback": triggers,
    }


CUSTOM_ANALYSIS: dict[str, dict] = {
    "mcu-36-ds1302-rtc-lcd": {
        "logicAnalysis": "AT89C51 通过 P1.0（RST）、P1.1（SCLK）、P1.2（I/O）三线同步串行协议初始化 DS1302（写保护 0x8E 解除后写入 2027-01-03 12:34:50），随后循环读取 0x81~0x8D 的 BCD 时间寄存器，拆解高低半字节为 ASCII 字符并送 LCD1602 实时刷新。",
        "formulas": [
            F("BCD 转 ASCII", "十位 = ((bcd >> 4) & 0x0F) + 0x30；个位 = (bcd & 0x0F) + 0x30", "DS1302 寄存器以压缩 BCD 存储"),
            F("走时基准", "f_osc = 32.768 kHz = 2¹⁵ Hz ⇒ 15 级二分频 = 1 Hz", "X2 晶振提供秒脉冲"),
            F("读写地址", "写地址 = 偶数（如秒 0x80），读地址 = 写地址 + 1（0x81）", "LSB=0 写 / LSB=1 读"),
        ],
        "triggerFeedback": [
            TF("上电初始化", "解除写保护、写入初始日期时间，LCD1602 第一行显示 DATE:2027-01-03"),
            TF("每秒走时进位", "主循环读回新秒寄存器值，第二行 TIME 实时递增刷新"),
            TF("满 59 秒 / 59 分", "DS1302 内部硬件自动完成分/时/日进位"),
        ],
    },
    "mcu-37-ds18b20-temp-alarm": {
        "logicAnalysis": "AT89C51 经 P3.7 单总线驱动 DS18B20（外接 4.7kΩ 上拉电阻），按复位→跳过 ROM（0xCC）→启动转换（0x44）→延时→读暂存器（0xBE）读取 12 位温度补码，换算整数与 0.1℃ 小数后显示在 LCD1602，并在温度 ≥30℃ 时拉低 P2.3 点亮红灯报警。",
        "formulas": [
            F("温度分辨率", "LSB = 0.0625 ℃/bit；T_int = ((TH&0x07)<<4) | (TL>>4)", "默认 12 位转换精度"),
            F("小数换算", "小数首位 ≈ ((TL & 0x0F) × 10) >> 4", "避免浮点运算，节省 8051 ROM"),
            F("报警判据", "T_int ≥ 30℃ ⇒ P2.3 = 0（红灯亮、显示 ALR）", "低于 30℃ 显示 OK"),
        ],
        "triggerFeedback": [
            TF("上电默认 27.0℃", "LCD1602 显示 TEMP: 27.0°C OK，报警红灯熄灭"),
            TF("点击传感器 + 调至 ≥30℃", "下次采样后 P2.3 拉低点亮红灯，末尾切换为 ALR"),
            TF("回落至 <30℃", "报警红灯熄灭，显示恢复 OK"),
        ],
    },
    "mcu-38-24c02-i2c-eeprom": {
        "logicAnalysis": "AT89C51 在 P2.4（SCL）和 P2.5（SDA）上软件模拟标准 I²C 时序，向从地址 0xA0 的 24C02C 内部单元 0x05 写入递增数字 0~9，随后发起复合随机读（0xA0 写地址→重复起始→0xA1 读数据+NACK），把读回值送共阳数码管显示并与写入值比对，一致则拉低 P2.6 点亮绿色 OK 灯。",
        "formulas": [
            F("I²C 器件地址", "写 = 0xA0（1010 000 0），读 = 0xA1（1010 000 1）", "A2A1A0 全接地"),
            F("总线电平", "空闲时 SCL=1、SDA=1；START 为 SCL=1 时 SDA 下降沿", "4.7kΩ 上拉开漏线与"),
            F("校验逻辑", "readback == CNT ⇒ P2.6 = 0（绿灯亮）", "否则熄灭以提示通信异常"),
        ],
        "triggerFeedback": [
            TF("每个周期写入递增数字", "先写 0x05 再延时完成内部写周期（tWR）"),
            TF("随机读回并比对", "数码管同步按 0→1→…→9→0 更新，校验通过绿灯常亮"),
        ],
    },
    "mcu-39-dac0832-waveform": {
        "logicAnalysis": "AT89C51 通过 P1 口以步长 32（0x20）循环输出 8 位无符号数字量，DAC0832 接成直通单缓冲模式（CS/WR1/WR2/XFER 接地、ILE 接 VCC），将数字量转换为比例电流 IOUT1，再经 LM741 电流-电压转换级（内部反馈电阻 RFB）输出阶梯波负电压。",
        "formulas": [
            F("DAC 输出电压", "V_out = −V_ref × (D / 256)", "单缓冲反相 I-V 转换，V_ref=+5V"),
            F("阶梯步长", "ΔD = 32 ⇒ ΔV = −5 × 32 / 256 = −0.625 V", "共 8 级阶梯循环"),
            F("截帧典型值", "D = 0xC0(192) ⇒ V_out ≈ −3.75 V", "与电压表实测接近"),
        ],
        "triggerFeedback": [
            TF("P1 输出每次 +32", "DAC 电流与 LM741 输出电压同步下跳一阶"),
            TF("D 溢出回 0x00", "电压表立即回跳至 0V 附近，开始新一轮阶梯波"),
        ],
    },
    "mcu-40-keypad-lcd-lock": {
        "logicAnalysis": "AT89C51 采用逐行拉低扫描法读取 4×4 矩阵键盘，LCD1602 实时提示 ENTER PIN 并以 * 号掩码回显已输入位数；满 4 位后与预设密码（1234）逐字节比对，正确时点亮绿灯并显示 OPEN! UNLOCKED，错误时维持红灯并提示重试。",
        "formulas": [
            F("行列扫描", "行线 P1.0~P1.3 轮流置 0，读列线 P1.4~P1.7 低位定位键号", "16 键仅需 8 根 I/O"),
            F("状态指示", "密码匹配 ⇒ P2.5=0（绿灯亮）、P2.6=1（红灯灭）", "反之红灯亮、提示错误"),
        ],
        "triggerFeedback": [
            TF("上电待机", "LCD1602 显示 ENTER PIN: / ____ (1234)，红灯处于锁定状态"),
            TF("依次输入 4 个按键", "第二行逐位替换为 * 号掩码，第 4 位后立即触发密码比对"),
            TF("核对完成并延时", "显示 OPEN! 或 ERR! 后自动清屏回到待机输入"),
        ],
    },
    "ana-106-opamp-integrator": {
        "logicAnalysis": "LM741 组成反相积分器：输入电压经 R1=100kΩ 转化为电流向反馈电容 C1=10µF 充电，输出电压按输入时间积分反相爬升；并联 R2=1MΩ 提供直流负反馈路径，避免运放失调电压长时间累积导致输出饱和。",
        "formulas": [
            F("积分公式", "V_out(t) = −1/(R1·C1) ∫ V_in(t) dt", "R1=100kΩ, C1=10µF ⇒ τ=1.0 s"),
            F("直流增益上限", "A_dc = −R2 / R1 = −10", "并联 1MΩ 防止失调积分饱和"),
            F("斜率（Vin=+2V）", "dV_out/dt ≈ −2 V/s", "受 ±12V 电源轨限幅"),
        ],
        "triggerFeedback": [
            TF("SW1 置于 0V", "输入电流为 0，输出电压表稳定在 0V 附近"),
            TF("SW1 切至 +2V", "输出电压表以反相斜坡持续向负压方向爬升"),
            TF("切回 0V", "经并联 R2 泄放缓慢回到 0V"),
        ],
    },
    "ana-107-opamp-differentiator": {
        "logicAnalysis": "LM741 实用微分电路在理想输入电容 C1=10µF 前串联限流电阻 R1=10kΩ 以抑制高频噪声与振荡，配合反馈 R2=100kΩ；只有输入电压发生跳变时电容才有充放电电流，稳态直流时输出保持 0V。",
        "formulas": [
            F("理想微分关系", "V_out(t) = −R2·C1 · dV_in/dt", "R2·C1 = 100k×10µ = 1.0 s"),
            F("限流转折频率", "f_c = 1/(2π·R1·C1) ≈ 1.59 Hz", "高频增益被限制在 −R2/R1 = −10"),
        ],
        "triggerFeedback": [
            TF("SW1 保持稳态（0V 或 3V）", "电容隔直，无持续电流，VOUT 维持 0V"),
            TF("SW1 瞬间由 0V 切至 3V", "产生明显负向尖峰脉冲，随后按 τ=R1·C1=0.1s 指数衰减回 0V"),
        ],
    },
    "ana-108-lm358-active-lpf": {
        "logicAnalysis": "LM358 组成一阶同相有源低通滤波器：输入端 R1=10kΩ 与接地电容 C1=100nF 构成 RC 低通分压决定截止频率，后级由 R2=R3=10kΩ 设定 +2 倍同相通带增益，既滤除高频噪声又提供低阻输出驱动。",
        "formulas": [
            F("截止频率", "f_c = 1 / (2π·R1·C1) ≈ 159.2 Hz", "R1=10kΩ, C1=100nF"),
            F("通带增益", "A_v = 1 + R3/R2 = 1 + 10k/10k = +2", "直流与低频信号无衰减放大 2 倍"),
            F("幅频滚降", "f ≫ f_c 时按 −20 dB/十倍频程衰减", "一阶巴特沃斯特征"),
        ],
        "triggerFeedback": [
            TF("SW1 在 1V 档", "直流信号全通并放大 2 倍，VOUT 稳定在 +2.00V"),
            TF("SW1 切至 3V 档", "经短暂充电过渡后 VOUT 稳定在 +6.00V"),
        ],
    },
    "ana-109-lm358-active-hpf": {
        "logicAnalysis": "LM358 输入端串联 C1=10µF 隔直电容并经 R1=100kΩ 下拉接地，与后级 A_v=+2 同相放大构成一阶有源高通滤波器：稳态直流被完全阻断，而输入阶跃/交流变化量可通过电容耦合到输出端。",
        "formulas": [
            F("下限截止频率", "f_c = 1 / (2π·R1·C1) ≈ 0.159 Hz", "R1=100kΩ, C1=10µF ⇒ τ=1.0 s"),
            F("通带增益", "A_v = 1 + R3/R2 = +2", "变化信号放大 2 倍"),
            F("隔直特性", "f = 0（直流）时 X_C → ∞，V_out = 0V", "有效隔离前级直流偏置"),
        ],
        "triggerFeedback": [
            TF("SW1 维持稳态 0V 或 3V", "电容充电完成，VOUT 最终回到 0.00V"),
            TF("SW1 突然跳变", "输出端出现同向 2× 阶跃脉冲，随后按 τ=1s 指数衰减归零"),
        ],
    },
    "ana-110-lm393-window-comp": {
        "logicAnalysis": "双路开漏电压比较器 LM393 分别设定上限基准 3.5V 与下限基准 1.5V：U1:A 将输入 VIN 与 3.5V 比较控制红灯 D1，U1:B 将 VIN 与 1.5V 比较控制黄灯 D2，实现三区间电压窗口越限监测。",
        "formulas": [
            F("上限支路 U1:A", "VIN > 3.5V ⇒ OP 高阻（D1 灭）；VIN < 3.5V ⇒ OP 拉低（D1 亮）", "反相输入接 3.5V 基准"),
            F("下限支路 U1:B", "VIN > 1.5V ⇒ OP 拉低（D2 亮）；VIN < 1.5V ⇒ OP 高阻（D2 灭）", "同相输入接 1.5V 基准"),
        ],
        "triggerFeedback": [
            TF("SW1 置于 2.5V（窗口内）", "高于 1.5V 且低于 3.5V，比较器输出呈当前双灯区分状态"),
            TF("SW1 切至 4.5V（超上限）", "U1:A 输出翻转，D1 状态改变以提示过压"),
        ],
    },
    "ana-111-lm386-audio-amp": {
        "logicAnalysis": "低电压音频功放 LM386 由单电源 9V 供电，内部偏置网络将静态输出中点自动设为约 VCC/2（≈4.5V）以实现最大不失真摆幅；输出端经 220µF 大电容隔直后耦合到 8Ω 扬声器等效负载。",
        "formulas": [
            F("静态输出中点", "V_DC ≈ VCC / 2 = 9 / 2 = 4.5 V", "实测约 +4.52V"),
            F("默认电压增益", "G1/G8 开路 ⇒ A_v = 20（26 dB）", "加 10µF 跨接可升至 200"),
            F("隔直高通角频", "f_L = 1/(2π·R_L·C1) ≈ 90.4 Hz", "R_L=8Ω, C1=220µF"),
        ],
        "triggerFeedback": [
            TF("上电静态偏置", "隔直前 V_DC ≈ +4.52V，隔直后负载端 V_LOAD = 0.00V"),
            TF("切换 SW1 阶跃输入", "输出先产生放大瞬态脉冲，随后因 C1 隔直回到 0V"),
        ],
    },
    "ana-112-ne556-dual-timer": {
        "logicAnalysis": "NE556 集成两个完全独立的 555 定时单元，本电路将其中一路接成经典无稳态多谐振荡器：C1 经 R1+R2 充电到 2/3 VCC 后翻转放电，经 R2 放电至 1/3 VCC 再次翻转，产生连续方波驱动输出红灯闪烁。",
        "formulas": [
            F("振荡频率", "f ≈ 1.44 / ((R1 + 2R2)·C1)", "10k/47k/10µF ⇒ f ≈ 1.38 Hz"),
            F("高低电平脉宽", "T_H ≈ 0.693(R1+R2)C；T_L ≈ 0.693·R2·C", "T_H≈0.395s，T_L≈0.326s"),
            F("占空比", "D = (R1+R2)/(R1+2R2) ≈ 54.8%", "略大于 50%"),
        ],
        "triggerFeedback": [
            TF("上电自动起振", "Q 输出周期性方波，红灯 D1 以约 1.4Hz 规律亮灭"),
            TF("R 端保持 VCC", "低有效复位端无效，持续稳定振荡"),
        ],
    },
    "dig-246-74ls47-bcd-7seg": {
        "logicAnalysis": "74LS47 是低有效输出的 BCD-七段译码驱动器，直接配接共阳极数码管 7SEG-COM-ANODE（公共端接 VCC）。LT 与 RBI 拉高保持正常译码，输入 4 位 BCD 码（D~A）即点亮对应十进制数字。",
        "formulas": [
            F("BCD 数值", "N = 8D + 4C + 2B + A（0 ≤ N ≤ 9）", "初始 0101₂ = 5"),
            F("驱动极性", "输出低电平（0）点亮共阳数码管对应笔段", "COM 端接 +5V"),
        ],
        "triggerFeedback": [
            TF("初始 DCBA = 0101", "74LS47 拉低 a/c/d/f/g，共阳数码管显示 5"),
            TF("拨动 A/B/C/D 开关", "数码管实时切换显示 0~9 对应字符"),
        ],
    },
    "dig-247-74ls93-mod16": {
        "logicAnalysis": "74LS93 内置独立的 ÷2（CKA→QA）与 ÷8（CKB→QD~QB）两级异步计数器；将外部 QA 接至 CKB 后级联为 4 位纹波二进制计数器，从 0000 递增至 1111 并自然回绕到 0000。",
        "formulas": [
            F("模数与状态", "Mod = 2 × 8 = 16（0000₂ ~ 1111₂）", "R0(1)/R0(2) 全接地不触发清零"),
            F("各级分频", "f_QA = f/2, f_QB = f/4, f_QC = f/8, f_QD = f/16", "下降沿异步触发"),
        ],
        "triggerFeedback": [
            TF("输入时钟每个下降沿", "QA 翻转，并在 QA 下降沿级联驱动 QB~QD 逐级进位"),
            TF("观察探针与数码管", "4 路探针实时显示二进制位，BCD 数码管同步显示十六进制值"),
        ],
    },
    "dig-248-74ls153-dual-mux": {
        "logicAnalysis": "74LS153 内部含两路独立的 4 选 1 数据选择器并共享选择地址 A/B（1E/2E 接地使能）。1X 数据端配置为 (0,1,1,0) 实现两变量异或，2X 配置为 (0,0,0,1) 实现两变量与门，单片即可并行输出两种逻辑。",
        "formulas": [
            F("通道 1（XOR）", "1Y = Σm(1,2) = A⊕B", "1X0=0, 1X1=1, 1X2=1, 1X3=0"),
            F("通道 2（AND）", "2Y = Σm(3) = A·B", "2X0=0, 2X1=0, 2X2=0, 2X3=1"),
        ],
        "triggerFeedback": [
            TF("A=1, B=0（初始）", "选通 X1/X2，XOR 探针输出 1，AND 探针输出 0"),
            TF("切换为 A=1, B=1", "XOR 翻转输出 0，AND 翻转输出 1"),
        ],
    },
    "dig-249-74ls164-sipo": {
        "logicAnalysis": "74LS164 是 8 位串入并出移位寄存器（A 与 B 内部相与，并接 DATA 开关）。MR 接高电平允许工作，每个时钟上升沿将 DATA 采样进 Q0，并把原有 8 位数据整体向 Q7 方向右移一位。",
        "formulas": [
            F("移位递推", "Q0(t+1) = A·B；Qk(t+1) = Q_{k-1}(t)", "k = 1..7，上升沿触发"),
            F("串并转换延迟", "8 位完整装入需 8 个时钟周期", "T_fill = 8 / f_clk"),
        ],
        "triggerFeedback": [
            TF("DATA=1 保持输入", "每来一个上升沿，探针高电平队列自 Q0 向 Q7 推进一格"),
            TF("将 DATA 切换为 0", "新的 0 从 Q0 进入并沿 8 路探针向右流动形成脉冲尾迹"),
        ],
    },
    "dig-250-74ls165-piso": {
        "logicAnalysis": "74LS165 是 8 位并入串出移位寄存器，并行输入端固定预置 10101100₂。SH/LD 为低电平时将并行字节异步装载到内部寄存器；切至高电平后，在 CLK 上升沿依次从串行输出 SO 与反相端 QH' 移出。",
        "formulas": [
            F("模式控制", "SH/LD = 0 异步并行置数；SH/LD = 1 同步串行移位", "INH 接地允许时钟"),
            F("互补输出", "QH' = ~SO", "方便级联或差分观测"),
        ],
        "triggerFeedback": [
            TF("SH/LD = 0（初始）", "内部 8 级触发器保持预置值 10101100₂，SO 与 QH' 互补"),
            TF("点击 SH/LD 切为 1", "随着时钟脉冲逐位从 SO 串行移出预设比特流"),
        ],
    },
    "dig-251-4017-decade-seq": {
        "logicAnalysis": "CMOS 4017 内含 5 级约翰逊扭环计数器与 10 路独热译码门，每个时钟上升沿仅有一路输出（Q0→Q1→…→Q9）为高电平，其余全为低电平，是最经典的十进制流水灯与节拍分配器芯片。",
        "formulas": [
            F("独热编码", "同一时刻 ΣQ_k = 1（k = 0..9）", "循环周期 T_cycle = 10 / f_clk"),
            F("进位输出", "Q0~Q4 时 CO=1，Q5~Q9 时 CO=0", "可用于多片级联扩展"),
        ],
        "triggerFeedback": [
            TF("时钟上升沿到来", "高电平依次在 Q0→Q1→…→Q9→Q0 之间单灯移动"),
            TF("将 MR 拨至 1", "立即异步清零，输出回到 Q0=1"),
        ],
    },
    "dig-252-4511-latch-7seg": {
        "logicAnalysis": "CMOS 4511 集成了 4 位数据锁存器、BCD-七段译码器与高有效拉电流驱动级，可直接驱动共阴极数码管 7SEG-COM-CATHODE。LE=0 时透明跟随输入变化，LE=1 时冻结锁存当前显示数字。",
        "formulas": [
            F("BCD 译码", "N = 8D + 4C + 2B + A（0 ≤ N ≤ 9）", "初始 0111₂ = 7"),
            F("锁存控制", "LE = 0 透明直通；LE = 1 锁存保持", "LT/BI 接高电平正常运行"),
        ],
        "triggerFeedback": [
            TF("LE = 0 且 DCBA = 0111", "共阴数码管实时显示 7"),
            TF("将 LE 切为 1 后拨动 A~D", "输入虽变化但数码管锁存保持 7 不变"),
            TF("将 LE 切回 0", "数码管立即刷新为当前开关对应的数字"),
        ],
    },
}


def analyse(meta: dict) -> dict:
    cid = meta.get("id", "")
    if cid in CUSTOM_ANALYSIS:
        return CUSTOM_ANALYSIS[cid]
    cat = meta.get("category", "")
    if cat == "digital-logic":
        res = digital_analysis(meta)
    elif cat == "analog-555":
        res = analog_analysis(meta)
    elif cat == "power-supply":
        res = power_analysis(meta)
    elif cat == "motor-interface":
        res = interface_analysis(meta)
    elif cat == "mcu-8051":
        res = mcu_analysis(meta)
    else:
        res = None
    if res and res.get("logicAnalysis"):
        return res
    # Last-resort fallback (should be very rare): derive from summary and components.
    return {
        "logicAnalysis": meta.get("summary", "") + " 电路按输入激励、核心器件处理、输出反馈的顺序工作。",
        "formulas": [F("核心关系", "输出 = f(输入, 器件参数)", "按电路拓扑确定")],
        "triggerFeedback": [TF("改变输入开关/上电", "输出与指示器件按电路逻辑响应")],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only verify fields exist")
    ap.add_argument("--only", nargs="*", help="only update given circuit ids")
    args = ap.parse_args(argv)
    changed = 0
    counts = {"logicAnalysis": 0, "formulas": 0, "triggerFeedback": 0}
    missing = []
    for mf in sorted(CIRCUITS.glob("*/circuit.json")):
        meta = json.loads(mf.read_text(encoding="utf-8"))
        cid = meta["id"]
        if args.only and cid not in args.only:
            continue
        data = analyse(meta)
        if args.check:
            ok = bool(meta.get("logicAnalysis")) and bool(meta.get("formulas")) and bool(meta.get("triggerFeedback"))
            if not ok:
                missing.append(cid)
            for k in counts:
                if meta.get(k):
                    counts[k] += 1
            continue
        meta["logicAnalysis"] = data["logicAnalysis"]
        meta["formulas"] = data["formulas"]
        meta["triggerFeedback"] = data["triggerFeedback"]
        meta["updated"] = DATE
        mf.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        changed += 1
    if args.check:
        print("checked:", counts, "missing:", missing[:10], "count", len(missing))
        return 1 if missing else 0
    print(f"enriched {changed} circuit(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
