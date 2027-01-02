"""Seed all 14 curated Proteus 9.1 circuits and their circuit.json manifests."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import repo_env

REPO_ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"

ATELIER_ROOT = repo_env.ensure_engine(fetch=False)
MCU_WORK = Path(os.environ["MC51_WORK_DIR"]) if os.environ.get("MC51_WORK_DIR") else ATELIER_ROOT / "experiments"
DIG_WORK = Path(os.environ["DIG_WORK_DIR"]) if os.environ.get("DIG_WORK_DIR") else ATELIER_ROOT / "数字电子技术实验"

TODAY = "2026-12-29"


def _copy_if_exists(src: Path, dst: Path) -> None:
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def _write_manifest(cid: str, data: dict) -> None:
    folder = CIRCUITS_DIR / cid
    folder.mkdir(parents=True, exist_ok=True)
    payload = {"id": cid, "proteusVersion": "Proteus 9.1 SP2 (Build 42460)", "updated": TODAY, **data}
    (folder / "circuit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def seed_all() -> None:
    # ------------------------------------------------------------------
    # 1. Four brand-new extended 8051 MCU circuits from atelier-51/examples
    # ------------------------------------------------------------------
    ex_specs = [
        {
            "id": "mcu-01-traffic-light",
            "src": ATELIER_ROOT / "examples" / "01_traffic_light",
            "pdsprj": "traffic_light.pdsprj",
            "source": "TRAFFIC.A51",
            "hex": "traffic.hex",
            "sdf": "traffic_light.sdf",
            "imgs": [
                ("01-原理图.png", "原理图总览"),
                ("02-东西绿南北红.png", "东西绿/南北红（倒计时运行）"),
                ("03-东西红南北绿.png", "相位切换：东西红/南北绿"),
            ],
            "meta": {
                "title": "十字路口智能交通灯控制器",
                "subtitle": "AT89C51 + 双向红黄绿 LED + 两位数码管倒计时 + INT0 应急",
                "category": "mcu-8051",
                "difficulty": "进阶",
                "summary": "采用 AT89C51 定时器 Timer0 方式 1 产生 50 ms 精准中断节拍，实现东西/南北四相位交通灯自动切换、两位共阳数码管实时倒计时动态扫描，以及 P3.2 (INT0) 一键切换双红应急模式。",
                "highlights": [
                    "6 路红黄绿 LED 与 AT89C51 P1 口采用 90° 正交无交叉总线连接",
                    "7SEG-MPX2-CA 两位数码管动态扫描倒计时，清晰无鬼影",
                    "支持运行中点击 K1 按钮实时切换全红应急状态与正常通行",
                ],
                "components": ["AT89C51", "7SEG-MPX2-CA", "LED-RED ×2", "LED-YELLOW ×2", "LED-GREEN ×2", "BUTTON (K1)", "11.0592MHz CRYSTAL", "330Ω ×6 / 1kΩ / 10µF"],
                "tags": ["AT89C51", "交通灯", "数码管", "定时器中断", "红绿灯"],
                "usageNote": "打开 traffic_light.pdsprj 后，双击 U1 将 Program File 指向压缩包内的 traffic.hex 即可运行。",
            },
        },
        {
            "id": "mcu-02-lcd1602",
            "src": ATELIER_ROOT / "examples" / "02_lcd1602_display",
            "pdsprj": "lcd1602_display.pdsprj",
            "source": "LCD1602.A51",
            "hex": "lcd1602.hex",
            "sdf": "lcd1602_display.sdf",
            "imgs": [
                ("01-原理图.png", "原理图总览"),
                ("02-LCD第一页显示.png", "上电显示第 1 页字符"),
                ("03-LCD按键翻页.png", "按下 K1 切换第 2 页"),
            ],
            "meta": {
                "title": "LCD1602 字符液晶双页显示",
                "subtitle": "AT89C51 + LM016L 16×2 字符液晶 + 上拉排阻 + 翻页按键",
                "category": "mcu-8051",
                "difficulty": "中级",
                "summary": "演示 8051 单片机通过 P0 口（配 RESPACK-8 10k 上拉排阻）8 位并行总线驱动经典 HD44780 控制器 LM016L 16×2 字符液晶，完成初始化、双行字符串写入与 K1 按键实时翻页。",
                "highlights": [
                    "完整遵循 8051 P0 开漏口外接上拉排阻的规范硬件设计",
                    "包含标准 HD44780 8 位初始化与命令/数据写时序汇编代码",
                    "仿真运行时点击 K1 按键即可在两页液晶内容间即时切换",
                ],
                "components": ["AT89C51", "LM016L (16×2 LCD)", "RESPACK-8", "BUTTON (K1)", "11.0592MHz CRYSTAL"],
                "tags": ["AT89C51", "LCD1602", "LM016L", "字符液晶", "HD44780"],
                "usageNote": "打开 lcd1602_display.pdsprj 后，将 U1 的 Program File 指向压缩包内的 lcd1602.hex。",
            },
        },
        {
            "id": "mcu-03-shift4094",
            "src": ATELIER_ROOT / "examples" / "03_shift4094_leds",
            "pdsprj": "shift4094_leds.pdsprj",
            "source": "SHIFT4094.A51",
            "hex": "shift4094.hex",
            "sdf": "shift4094_leds.sdf",
            "imgs": [
                ("01-原理图.png", "原理图总览"),
                ("02-移位花样阶段1.png", "双向对撞花样（0x81）"),
                ("03-移位花样阶段2.png", "单灯移位流水花样"),
            ],
            "meta": {
                "title": "CD4094 三线串转并扩展 8 路多色 LED",
                "subtitle": "AT89C51 + CMOS 4094 移位锁存器 + 8 路红黄绿蓝 LED",
                "category": "mcu-8051",
                "difficulty": "中级",
                "summary": "仅占用单片机 P2.0~P2.2（D、CLK、STB）三根 I/O 口线，通过 CMOS 4094 8 位串入并出锁存寄存器扩展出 8 路独立并行输出，驱动红黄绿蓝 8 路 LED 演示交替闪烁、双向对撞与单灯流水。",
                "highlights": [
                    "经典 I/O 口扩展范式：3 根控制线扩展 8 路带锁存并行输出",
                    "软件模拟同步串行移位 + STB 锁存输出，零闪烁毛刺",
                    "实测通过 Proteus 9.1 CMOS 4094+5V 时序仿真模型",
                ],
                "components": ["AT89C51", "4094 (CD4094)", "LED-RED/YELLOW/GREEN/BLUE ×2", "330Ω ×8", "11.0592MHz CRYSTAL"],
                "tags": ["AT89C51", "CD4094", "串转并", "IO扩展", "流水灯"],
                "usageNote": "打开 shift4094_leds.pdsprj 后，将 U1 的 Program File 指向 shift4094.hex。",
            },
        },
        {
            "id": "mcu-04-stepper-motor",
            "src": ATELIER_ROOT / "examples" / "04_stepper_motor",
            "pdsprj": "stepper_motor.pdsprj",
            "source": "STEPPER.A51",
            "hex": "stepper.hex",
            "sdf": "stepper_motor.sdf",
            "imgs": [
                ("01-原理图.png", "原理图总览"),
                ("02-顺时针步进初始.png", "四相八拍步进运行中"),
                ("03-顺时针持续转动.png", "持续转动与相序 LED 同步"),
            ],
            "meta": {
                "title": "四相八拍步进电机驱动电路",
                "subtitle": "AT89C51 + ULN2003A 达林顿阵列 + MOTOR-STEPPER + 相序灯",
                "category": "mcu-8051",
                "difficulty": "进阶",
                "summary": "使用 AT89C51 输出四相八拍（半步）励磁脉冲，经 ULN2003A 达林顿管功率放大后驱动四相步进电机平滑转动；P1 口同步挂载 4 路相序状态 LED，P3.2 按键支持实时正反转切换。",
                "highlights": [
                    "四相八拍励磁表（01H→03H→02H→06H→04H→0CH→08H→09H），步距角减半更平稳",
                    "ULN2003A 内置续流二极管，直接隔离单片机与感性电机绕组",
                    "Proteus 实时显示转子指针与旋转角度度数，配合 4 色相序灯直观可读",
                ],
                "components": ["AT89C51", "ULN2003A", "MOTOR-STEPPER (5V/45°)", "LED-RED/YELLOW/GREEN/BLUE", "BUTTON (K1)"],
                "tags": ["AT89C51", "步进电机", "ULN2003A", "四相八拍", "电机驱动"],
                "usageNote": "打开 stepper_motor.pdsprj 后，将 U1 的 Program File 指向 stepper.hex。",
            },
        },
    ]

    for spec in ex_specs:
        cid = spec["id"]
        dst = CIRCUITS_DIR / cid
        src = spec["src"]
        _copy_if_exists(src / "Proteus工程" / spec["pdsprj"], dst / spec["pdsprj"])
        _copy_if_exists(src / "Keil工程" / spec["source"], dst / spec["source"])
        _copy_if_exists(src / "实验数据" / spec["hex"], dst / spec["hex"])
        _copy_if_exists(src / "实验数据" / spec["sdf"], dst / spec["sdf"])
        _copy_if_exists(src / "实验数据" / "仿真日志.txt", dst / "simulation.log")
        imgs_meta = []
        for fname, label in spec["imgs"]:
            _copy_if_exists(src / "实验图片" / fname, dst / "images" / fname)
            imgs_meta.append({"file": fname, "label": label})
        _write_manifest(cid, {**spec["meta"], "images": imgs_meta})

    # ------------------------------------------------------------------
    # 2. Classic 8051 UART & Digital Clock from verified course labs
    # ------------------------------------------------------------------
    classic_mcu = [
        {
            "id": "mcu-05-uart-terminal",
            "pdsprj_src": MCU_WORK / "实验八 串行口通讯" / "Proteus工程" / "实验八.pdsprj",
            "pdsprj_name": "uart_terminal.pdsprj",
            "repo_exp": ATELIER_ROOT / "experiments" / "实验八 串行口通讯",
            "source": "EXP08.A51",
            "hex": "exp08.hex",
            "sdf": "实验八.sdf",
            "imgs": [
                ("01-原理图.png", "原理图总览"),
                ("02-上电自检.png", "虚拟终端上电自检输出"),
                ("03-命令1点亮LED.png", "串口发送指令 '1' 控制 LED"),
            ],
            "meta": {
                "title": "8051 串行口通讯与终端控制",
                "subtitle": "AT89C51 + Virtual Terminal (9600bps) + 命令解析与 LED 控制",
                "category": "mcu-8051",
                "difficulty": "进阶",
                "summary": "Timer1 方式 2 波特率发生器（11.0592 MHz 晶振，9600 bit/s 零误差），AT89C51 与 Proteus 虚拟终端全双工通信，支持指令表帮助（?）、串口控制 LED 开关（1/0）与任意字符回显。",
                "highlights": [
                    "11.0592 MHz 晶振配合 TH1=0FDH 实现精确 9600 bps 异步串口通信",
                    "内置命令解析交互协议，可在虚拟终端直接键入命令控制硬件 LED",
                    "附完整串口收发汇编源码与 Proteus 仿真日志",
                ],
                "components": ["AT89C51", "VIRTUAL TERMINAL (9600bps)", "LED-RED", "330Ω", "11.0592MHz CRYSTAL"],
                "tags": ["AT89C51", "UART", "串口通信", "虚拟终端", "9600bps"],
                "usageNote": "打开 uart_terminal.pdsprj 后，将 U1 的 Program File 指向 exp08.hex，运行后在 Virtual Terminal 窗口键入 1 / 0 / ?。",
                "coverIndex": 0,
            },
        },
        {
            "id": "mcu-06-digital-clock",
            "pdsprj_src": MCU_WORK / "实验九 多功能数字时钟" / "Proteus工程" / "实验九.pdsprj",
            "pdsprj_name": "digital_clock.pdsprj",
            "repo_exp": ATELIER_ROOT / "experiments" / "实验九 多功能数字时钟",
            "source": "EXP09.A51",
            "hex": "exp09.hex",
            "sdf": "实验九.sdf",
            "imgs": [
                ("01-原理图.png", "原理图总览"),
                ("02-上电显示.png", "上电显示 12.00.02 走时"),
                ("08-确认后走时.png", "调时完成并正常进位走时"),
            ],
            "meta": {
                "title": "六位数码管多功能数字时钟",
                "subtitle": "AT89C51 + 7SEG-MPX6-CA + 四键调时 + 秒点闪烁",
                "category": "mcu-8051",
                "difficulty": "综合",
                "summary": "完整的 24 小时制数字电子时钟：Timer0 定时中断计时与 0.5 s 秒点闪烁，6 位共阳数码管动态扫描显示 HH.MM.SS，配备选择/加/减/确认四按键实现选中位闪烁调时与边界回绕。",
                "highlights": [
                    "6 位共阳数码管无交叉并行扇出布线，画面清爽易读",
                    "支持时/分/秒独立选中闪烁编辑与 00↔59 回绕",
                    "第 2 位小数点常亮分隔时分，第 4 位小数点 1 Hz 闪烁指示秒拍",
                ],
                "components": ["AT89C51", "7SEG-MPX6-CA", "BUTTON ×4 (选择/加/减/确认)", "11.0592MHz CRYSTAL"],
                "tags": ["AT89C51", "数字时钟", "六位数码管", "定时器中断", "动态扫描"],
                "usageNote": "打开 digital_clock.pdsprj 后，将 U1 的 Program File 指向 exp09.hex 即可仿真运行。",
                "coverIndex": 0,
            },
        },
    ]

    for spec in classic_mcu:
        cid = spec["id"]
        dst = CIRCUITS_DIR / cid
        exp = spec["repo_exp"]
        _copy_if_exists(spec["pdsprj_src"], dst / spec["pdsprj_name"])
        _copy_if_exists(exp / "Keil工程" / spec["source"], dst / spec["source"])
        _copy_if_exists(exp / "实验数据" / spec["hex"], dst / spec["hex"])
        _copy_if_exists(exp / "实验数据" / spec["sdf"], dst / spec["sdf"])
        _copy_if_exists(exp / "实验数据" / "仿真日志.txt", dst / "simulation.log")
        imgs_meta = []
        for fname, label in spec["imgs"]:
            _copy_if_exists(exp / "实验图片" / fname, dst / "images" / fname)
            imgs_meta.append({"file": fname, "label": label})
        _write_manifest(cid, {**spec["meta"], "images": imgs_meta})

    # ------------------------------------------------------------------
    # 3. Four Digital Logic IC circuits from verified digital-electronics labs
    # ------------------------------------------------------------------
    dig_specs = [
        {
            "id": "dig-01-nand-to-xor",
            "pdsprj_src": DIG_WORK / "实验一 门电路逻辑功能及测试" / "Proteus工程" / "图1-6_与非门组成异或门.pdsprj",
            "pdsprj_name": "nand_to_xor_74ls00.pdsprj",
            "img_dir": ATELIER_ROOT / "数字电子技术实验" / "实验一 门电路逻辑功能及测试" / "实验图片",
            "imgs": [("图1-6_与非门组成异或门.png", "74LS00 四与非门构建异或门仿真")],
            "meta": {
                "title": "74LS00 四与非门构建异或门",
                "subtitle": "纯硬件 TTL 数字逻辑变换 + LOGICSTATE 开关 + LOGICPROBE 探针",
                "category": "digital-logic",
                "difficulty": "入门",
                "summary": "利用单颗 74LS00 芯片内部的 4 个二输入与非门，通过摩根定律等价变换实现标准异或门 Y = A ⊕ B，配备交互式逻辑开关与电平探针，点击即可验证全部真值表。",
                "highlights": [
                    "纯硬件免代码，双击打开即玩",
                    "交互式 LOGICSTATE 输入开关，直观验证 00/01/10/11 四组状态",
                    "经典数电教材必考电路：仅用 4 个 NAND 门实现 XOR",
                ],
                "components": ["74LS00 (四2输入与非门)", "LOGICSTATE ×2", "LOGICPROBE"],
                "tags": ["74LS00", "与非门", "异或门", "数字逻辑", "TTL"],
                "usageNote": "纯硬件电路，直接运行仿真后点击 A/B 逻辑电平开关即可切换输入。",
            },
        },
        {
            "id": "dig-02-decoder-74ls138",
            "pdsprj_src": DIG_WORK / "实验二 译码器及其应用" / "Proteus工程" / "图2-2_74LS138实现函数Z.pdsprj",
            "pdsprj_name": "decoder_74ls138_func_z.pdsprj",
            "img_dir": ATELIER_ROOT / "数字电子技术实验" / "实验二 译码器及其应用" / "实验图片",
            "imgs": [("图2-2_74LS138实现函数Z.png", "74LS138 + 74LS20 实现逻辑函数 Z")],
            "meta": {
                "title": "74LS138 译码器实现组合逻辑函数",
                "subtitle": "3-8 线译码器 74LS138 + 四输入与非门 74LS20 实现 Z=Σm(1,4,6,7)",
                "category": "digital-logic",
                "difficulty": "入门",
                "summary": "采用中规模集成 3-8 译码器 74LS138 配合四输入与非门 74LS20 实现任意三变量最小项之和逻辑函数 Z = Σm(1, 4, 6, 7)，直观演示中规模 MSI 组合逻辑综合方法。",
                "highlights": [
                    "覆盖全部 8 组最小项真值验证（m1/m4/m6/m7 输出高电平）",
                    "展示 74LS138 使能端 E1/E2/E3 正确接法与低有效输出汇聚技巧",
                    "纯硬件免代码，适合数字电路课程课堂演示与作业参考",
                ],
                "components": ["74LS138 (3-8 译码器)", "74LS20 (四输入与非门)", "LOGICSTATE ×3", "LOGICPROBE"],
                "tags": ["74LS138", "74LS20", "译码器", "组合逻辑", "最小项"],
                "usageNote": "纯硬件电路，直接点击运行后切换 C、B、A 三个输入位观察 Z 输出。",
            },
        },
        {
            "id": "dig-03-counter-mod60",
            "pdsprj_src": DIG_WORK / "实验三 集成计数器及其应用" / "Proteus工程" / "图3-5_六十进制计数器.pdsprj",
            "pdsprj_name": "counter_mod60_74ls90.pdsprj",
            "img_dir": ATELIER_ROOT / "数字电子技术实验" / "实验三 集成计数器及其应用" / "实验图片",
            "imgs": [
                ("图3-5_六十进制计数器_总图_00.png", "初态归零 00"),
                ("图3-5_六十进制计数器_总图_59.png", "计数至 59 后下一脉冲自动回零"),
            ],
            "meta": {
                "title": "双片 74LS90 级联六十进制计数器",
                "subtitle": "十进制 + 六进制反馈清零级联 + 双 BCD 七段数码管显示（00~59）",
                "category": "digital-logic",
                "difficulty": "中级",
                "summary": "两片 74LS90 异步计数器级联构成 00~59 六十进制计数器：个位接成 8421 BCD 十进制，个位 Q3 下降沿作为十位时钟脉冲，十位通过反馈清零接成 8421 六进制，并由 BCD 数码管实时显示。",
                "highlights": [
                    "经典电子表秒/分 60 进制计数核心模块，完整验证 00→59→00 循环",
                    "无需单片机编程，纯硬件级联 + BCD 译码直显",
                    "可作为数字钟、秒表、频率计等大型仿真项目的子电路模块",
                ],
                "components": ["74LS90 ×2", "7SEG-BCD ×2", "DCLOCK 时钟脉冲源", "LOGICPROBE"],
                "tags": ["74LS90", "六十进制", "计数器", "BCD数码管", "时序逻辑"],
                "usageNote": "纯硬件电路，直接点击 Play 运行即可观看 00~59 自动递增循环。",
            },
        },
        {
            "id": "dig-04-quiz-buzzer",
            "pdsprj_src": DIG_WORK / "实验四 智力竞赛抢答器" / "Proteus工程" / "图4-1_智力竞赛抢答器.pdsprj",
            "pdsprj_name": "quiz_buzzer_74ls175.pdsprj",
            "img_dir": ATELIER_ROOT / "数字电子技术实验" / "实验四 智力竞赛抢答器" / "实验图片",
            "imgs": [
                ("图4-1_智力竞赛抢答器_总图.png", "抢答器总图"),
                ("图4-1_K2抢答_LED2亮.png", "2 号选手率先抢答：LED2 锁存点亮"),
                ("图4-1_再按K1被封锁.png", "1 号再按被门控逻辑封锁"),
            ],
            "meta": {
                "title": "四路智力竞赛抢答器（带优先封锁）",
                "subtitle": "74LS175 四 D 触发器 + 门控封锁逻辑 + 主持人一键清零",
                "category": "digital-logic",
                "difficulty": "综合",
                "summary": "以 74LS175 四 D 触发器为核心锁存单元，配 74LS20 与非门反馈封锁时钟通道：主持人置 S=1 后首位按下按钮的选手对应 LED 点亮并立刻封锁其余三路按键，直到主持人置 S=0 清零开启下一轮。",
                "highlights": [
                    "真实复现第一抢答锁存、后续按键封锁与主持人清零全流程",
                    "包含清晰门控反馈回路，适合课程设计与综合数电实验",
                    "纯硬件交互仿真，直接点击 K1~K4 与 S 开关即可体验多轮抢答",
                ],
                "components": ["74LS175", "74LS20", "74LS00", "74LS04", "LED ×4", "交互按键开关"],
                "tags": ["74LS175", "抢答器", "D触发器", "门控封锁", "数电综合"],
                "usageNote": "纯硬件电路，运行后先将 S 置 0 清零，再置 1 允许抢答，点击 K1~K4 测试封锁效果。",
                "coverIndex": 0,
            },
        },
    ]

    for spec in dig_specs:
        cid = spec["id"]
        dst = CIRCUITS_DIR / cid
        _copy_if_exists(spec["pdsprj_src"], dst / spec["pdsprj_name"])
        imgs_meta = []
        for fname, label in spec["imgs"]:
            _copy_if_exists(spec["img_dir"] / fname, dst / "images" / fname)
            imgs_meta.append({"file": fname, "label": label})
        _write_manifest(cid, {**spec["meta"], "images": imgs_meta})

    # ------------------------------------------------------------------
    # 4. Manifests for the 4 newly simulated Analog / Power / Motor circuits
    # ------------------------------------------------------------------
    hw_manifests = {
        "ana-01-ne555-astable": {
            "title": "NE555 多谐振荡器双色 LED 交替闪烁",
            "subtitle": "经典 555 无稳态振荡电路（R1=10k / R2=47k / C1=10µF，f≈1.38 Hz）",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "最经典的 NE555 无稳态多谐振荡器：输出端 Q（Pin 3）以约 1.38 Hz 周期输出方波，互补驱动上拉红灯 D1 与下拉绿灯 D2 交替闪烁，直观演示充放电周期公式 f ≈ 1.44 / ((R1 + 2R2)C1)。",
            "highlights": [
                "纯硬件模拟/数字混合电路，开箱运行即可看到红绿双灯交替闪烁",
                "标准 5 脚 CV 端 10 nF 抗干扰退耦电容规范接法",
                "更改 R1/R2/C1 参数即可实时观察振荡频率与占空比变化",
            ],
            "components": ["NE555", "RESISTOR 10k / 47k / 330Ω ×2", "CAPACITOR 10µF / 10nF", "LED-RED", "LED-GREEN"],
            "tags": ["NE555", "多谐振荡器", "双色闪烁", "模拟电路", "定时器"],
            "usageNote": "纯硬件电路，双击 ne555_astable.pdsprj 后点击 Play 即可观看红绿 LED 交替闪烁。",
            "images": [
                {"file": "01-原理图.png", "label": "原理图总览"},
                {"file": "02-仿真运行-阶段1.png", "label": "振荡相位 1（输出状态 A）"},
                {"file": "03-仿真运行-阶段2.png", "label": "振荡相位 2（输出状态 B）"},
            ],
        },
        "ana-02-opamp-inverting": {
            "title": "LM741 运算放大器反相比例放大电路",
            "subtitle": "双电源 ±12V 供电，Rin=10k / Rf=30k（Av = -3.0，双 DC 电压表实时读数）",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "经典 LM741 集成运放反相比例放大电路：输入电压 Vin = +2.00 V 经 10 kΩ 输入电阻送入反相端，30 kΩ 反馈电阻构成深度负反馈，实现精确增益 Av = -Rf/Rin = -3.0，输出 Vout = -6.00 V。",
            "highlights": [
                "双路 DC 电压表（VIN / VOUT）直接在图纸上实时显示 +2.00 V 与 -6.00 V",
                "采用标准 ±12 V 双电源供电与 10 kΩ 负载电阻，真实体现运放虚短虚断特性",
                "修改反馈电阻 R2 阻值即可快速验证不同反相放大倍数",
            ],
            "components": ["LM741 (NATOA SPICE)", "RESISTOR 10k ×2 / 30k", "CELL 2V / ±12V", "DC VOLTMETER ×2"],
            "tags": ["LM741", "运算放大器", "反相放大", "模拟电路", "负反馈"],
            "usageNote": "纯硬件模拟电路，直接运行即可在两块 DC 电压表上读取输入输出电压对比。",
            "images": [
                {"file": "01-原理图.png", "label": "原理图总览"},
                {"file": "02-仿真读数.png", "label": "实时仿真电压表读数（+2.00V → -6.00V）"},
            ],
        },
        "pwr-01-7805-regulator": {
            "title": "7805 三端线性稳压 5V 直流电源",
            "subtitle": "12V 输入 → 5.00V 稳压输出 + 双 100µF 滤波 + 电源指示灯 + 双电压表",
            "category": "power-supply",
            "difficulty": "入门",
            "summary": "嵌入式系统最常用的 7805 三端线性稳压电源参考电路：12 V 直流输入经输入滤波电容 C1 与 7805 稳压芯片输出稳定 +5.00 V 直流电压，配合输出滤波 C2、绿色电源指示灯及双路电压表实时监测。",
            "highlights": [
                "输入/输出双路 DC 电压表直观显示 12.0 V → +5.00 V 线性稳压过程",
                "完整配置前后级 100 µF 滤波电容与 330 Ω 限流电源 LED",
                "可直接复制该电源子模块用于各类 5V 单片机与 74LS 逻辑电路供电",
            ],
            "components": ["7805 三端稳压器", "CELL 12V", "CAPACITOR 100µF ×2", "RESISTOR 330Ω", "LED-GREEN", "DC VOLTMETER ×2"],
            "tags": ["7805", "线性稳压", "5V电源", "电源管理", "LDO"],
            "usageNote": "纯硬件电源电路，运行后直接查看 VIN 与 VOUT 电压表及电源指示灯。",
            "images": [
                {"file": "01-原理图.png", "label": "原理图总览"},
                {"file": "02-稳压输出5V.png", "label": "仿真稳压输出 +5.00V 与电源灯点亮"},
            ],
        },
        "ifc-01-l293d-dc-motor": {
            "title": "L293D H 桥直流电机正反转与制动驱动",
            "subtitle": "L293D 集成双 H 桥 + 12V 直流电机 + 逻辑/功率双电源 + 交互换向开关",
            "category": "motor-interface",
            "difficulty": "中级",
            "summary": "采用 L293D 集成 H 桥功率驱动芯片（5V 逻辑供电 VSS + 12V 电机供电 VS），通过两只交互式单刀双掷开关 SW1/SW2 控制 IN1/IN2 电平组合，一键实现 12V 直流电机的正转、反转与能耗制动。",
            "highlights": [
                "分离 5V 逻辑供电与 12V 电机功率供电，可直接无缝对接单片机 PWM/IO 口",
                "开关默认设置为 IN1=H, IN2=L，点击运行即刻正转；拨动开关实时反转或刹车",
                "纯硬件交互免代码，快速验证 H 桥真值表与电机转向关系",
            ],
            "components": ["L293D (H 桥驱动)", "MOTOR-DC (12V)", "SW-SPDT ×2", "CELL 12V", "VCC (5V)"],
            "tags": ["L293D", "H桥", "直流电机", "正反转", "电机驱动"],
            "usageNote": "纯硬件交互电路，运行后点击 SW1 / SW2 开关箭头可切换正转、反转与制动。",
            "images": [
                {"file": "01-原理图.png", "label": "原理图总览"},
                {"file": "02-正转驱动.png", "label": "L293D H 桥正向驱动 12V 直流电机旋转"},
            ],
        },
    }
    for cid, meta in hw_manifests.items():
        _write_manifest(cid, meta)

    print("Seeded all 14 circuit manifests into", CIRCUITS_DIR)


if __name__ == "__main__":
    seed_all()
