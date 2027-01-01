# Proteus 9.1 Circuit Library

> 开箱即用的 Proteus 9.1 SP2 实机仿真电路库 · 涵盖 51 单片机、数字逻辑 IC、模拟与 555 定时、电源稳压与电机驱动。

[![Gate & Deploy GitHub Pages](https://github.com/2077fake/proteus9-circuit-library/actions/workflows/pages.yml/badge.svg)](https://github.com/2077fake/proteus9-circuit-library/actions/workflows/pages.yml)

**在线浏览与下载站（GitHub Pages）：** https://2077fake.github.io/proteus9-circuit-library/

## 收录门类（已收录 200 个实机仿真通过电路 · 180 个含 LIVE 实操动画）

| 分类 | 数量 | 代表电路 |
| --- | --- | --- |
| **数字逻辑 IC (`digital-logic`)** | 70 | 基础门与与非/或非转换（74LS00/02/11/27/266）、半加/全加/半减/加一器、二进制↔格雷码转换、可控反相器、74LS48/85/138/139/148/151/157/280/283 译码比较校验、74LS151 组合函数发生器（10 例）、74LS160/161/163/192/193/194/74/76/90/112 全系模数/预置/可逆/环形计数器、序列信号发生器、四路智力抢答器 |
| **模拟与定时电路 (`analog-555`)** | 45 | NE555 多谐振荡（多频段）、单稳态延时（多脉宽）、施密特触发；LM741 反相/同相多增益比例放大、电压跟随器、等权/均值加法器、差分减法器、多阈值/反相/同相滞回比较器；2N2222 共射与射极跟随器、电阻分压对比、惠斯通电桥、二极管或门、一阶 RC 充放电 |
| **51 单片机应用 (`mcu-8051`)** | 35 | 十字路口交通灯、LCD1602 双页显示、CD4094 串转并扩展与二进制计灯、四相步进电机（正反转/双速）、9600bps 串口通讯、六位数字时钟、PWM 三档调速、4×4 矩阵键盘、ADC0808 电压表、外部中断计数与报警锁存、8 种 LED 花样（二进制/格雷码/Knight Rider/VU/SOS/双灯追逐/中心扩散/按键移位）、单/双位数码管计数与启停控制 |
| **电源与稳压 (`power-supply`)** | 30 | 78xx 全系（7805/06/08/09/12/15/18/24）与 79xx 负压（7905/08/09/12/15）、78xx/79xx 正负对称双电源、LM317T 可调稳压、1N4728A–1N4744A 稳压管并联稳压、桥式/半波整流滤波对比、Greinacher 二倍压升压 |
| **电机与驱动接口 (`motor-interface`)** | 20 | L293D H 桥（含 EN1 使能三态控制）、2N2222/2N3904 三极管与 TIP122 达林顿管驱动电机/灯泡/蜂鸣器/继电器/LED 阵列、IRLZ44N 逻辑电平 MOSFET 低边开关、4N25/PC817 光耦隔离（12V/24V/级联 NPN/驱动 MOSFET 电机） |

## 全自动化链路

「电路规格 → 原理图 → 实机仿真 → 证据归档 → 站点打包 → 质量门禁」收敛到唯一入口 `scripts/pipeline.py`，本地与 GitHub Actions 共用同一道门禁：

| 阶段 | 命令 | 作用 |
| --- | --- | --- |
| 离线门禁 | `python scripts/pipeline.py gate` | 逐电路校验 `circuit.json`、`.pdsprj` 容器与 0 斜线、`simulation.log` / `.sdf` 证据、PNG 截图与 LIVE 动画（960×600、多帧、确有画面变化），约 25 秒 |
| 站点同步门禁 | `python scripts/pipeline.py gate --with-site` | 追加核对 `site/data/circuits.json`、站点预览资源与 200 个 ZIP 下载包是否与 `circuits/` 逐成员一致（PNG / WebP / `.pdsprj` 逐字节，SDF / 日志 / 源码统一换行后比对） |
| 规格预览 | `python scripts/pipeline.py render --all` | 不启动 Proteus，把 186 条构建规格重建到临时目录并校验 0 斜线，不改动仓库文件 |
| 实机流水线 | `python scripts/pipeline.py simulate <id> [--force]` | 生成原理图 → Proteus 9.1 归一化 → 实机仿真 → 截图 / LIVE 动画 → 日志 / SDF / `circuit.json` |
| 补录证据 | `python scripts/pipeline.py evidence <id>` | 不重建原理图，只对已有工程打开 Proteus 跑一小段仿真并补录 `simulation.log` 与 `.sdf` |
| 打包发布 | `python scripts/pipeline.py catalog` | 重建站点数据、16:10 纯电路预览、内容哈希与 ZIP 下载包；ZIP 使用固定时间戳与 LF 文本换行（`.gitattributes` 同步约定），内容不变时在 Windows / Linux 上重复构建逐字节一致 |
| 一条龙 | `python scripts/pipeline.py all` | `gate` → `catalog` → `gate --with-site` |

推送 `main` 或提交 PR 时，`.github/workflows/pages.yml` 先在 `windows-latest` 上检出公开的 [`atelier-51`](https://github.com/2077fake/atelier-51) 引擎并运行 `gate --with-site`；只有门禁通过才会打包并部署 GitHub Pages。

当前门禁基线（2027-01-01）：`circuits=200 components=1894 wires=3989 images=226 animated=180 static=20 sdf_nets=2898`，0 error / 0 warning。20 个没有 LIVE 动画的电路全部是纯直流稳态电路（78xx/79xx 线性稳压、电阻分压、运放/三极管静态工作点），没有随时间变化的观测量，因此保留静态原理图。

## 后续持续扩展电路的流程

本仓库采用**数据驱动架构**，每次新增电路只需：

1. 将新电路的 `.pdsprj`、仿真截图（`images/*.png`）、固件/网表与 `circuit.json` 放入 `circuits/<circuit-id>/`；
2. （可选）对于动态/交互电路，运行实机录屏脚本自动录制去界面、无抖动的 Proteus 9.1 实操动画（`images/demo.webp`）：
   ```bash
   python scripts/record_animations.py <circuit-id>
   ```
3. 运行打包脚本自动完成零斜线布线质检、16:10 纯电路裁切、内容哈希防缓存以及 ZIP 下载包更新：
   ```bash
   python scripts/build_catalog.py
   ```
4. 运行离线门禁确认通过（`python scripts/pipeline.py gate --with-site`），再提交并推送至 `main`，GitHub Actions（`.github/workflows/pages.yml`）会先跑同一道门禁、通过后自动部署最新站点至 GitHub Pages。

带构建规格的批量电路（`scripts/build_batch*.py`、`scripts/build_exp_*.py` 导出的 186 条 `SPECS`）可以直接走统一入口：`pipeline.py render --all` 离线验规格，`pipeline.py simulate --all` 增量补跑缺失工件，`pipeline.py evidence <id>` 给已有工程补录日志与网表。

## 说明

- 所有电路均在 **Proteus 9.1 SP2 (Build 42460)** 中实机运行并截屏/录屏验证，且全库执行 **0 斜线正交布线门禁**。
- 站点支持一键切换 **LIVE 实操动画**（卡片预览与详情大图均默认播放真实仿真动图，可随时切回静态原理图）。
- 含 51 单片机的电路包内均附带 `.A51` 汇编源码与已编译的 `.hex` 文件；打开 `.pdsprj` 后如路径不同，双击 `U1 (AT89C51)` 将 `Program File` 指向压缩包内的 `.hex` 即可运行。
- 本仓库仅供个人学习、教学演示与仿真实验参考；Proteus 为 Labcenter Electronics Ltd. 的商标。
