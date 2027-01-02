# Proteus 9.1 Circuit Library

> 开箱即用的 Proteus 9.1 SP2 实机仿真电路库 · 涵盖 51 单片机、数字逻辑 IC、模拟与 555 定时、电源稳压与电机驱动。

[![Gate & Deploy GitHub Pages](https://github.com/2077fake/proteus9-circuit-library/actions/workflows/pages.yml/badge.svg)](https://github.com/2077fake/proteus9-circuit-library/actions/workflows/pages.yml)

**在线浏览与下载站（GitHub Pages）：** https://2077fake.github.io/proteus9-circuit-library/

站点内置 4 条**学习路径**（数电入门 / 模拟与定时 / 电源与驱动 / 51 单片机，共 24 个精选步骤）、按器件型号的全文搜索（支持空格多词、`/` 快捷键与命中高亮）、门类与器件系列二级筛选、LIVE 实操动画、详情弹窗与 ZIP / `.pdsprj` 直接下载。

## 收录门类（已收录 500 个实机仿真通过电路 · 452 个含 LIVE 实操动画）

| 分类 | 数量 | 代表电路 |
| --- | --- | --- |
| **数字逻辑 IC (`digital-logic`)** | 245 | 基础门与与非/或非转换（74LS00/02/11/27/266）、半加/全加/半减/加一器、二进制↔格雷码转换、可控反相器、74LS48/85/138/139/148/151/157/280/283 译码比较校验、74LS283 常数加法/带进位加法/补码减法器（10 例，数码管+探针双显）、74LS151 组合函数发生器（多例）、74LS138 译码最小项输出、74LS157 总线切换、4 位门级逻辑树（与/或/异或）、74LS160/161/163/192/193/194/74/76/90/112 全系模数/预置/可逆/环形计数与移位、JK 触发器功能演示、序列信号发生器、四路智力抢答器 |
| **模拟与定时电路 (`analog-555`)** | 105 | NE555 多谐振荡（多频段 1Hz–kHz 参数梯度）、单稳态延时（多脉宽）、施密特触发；LM741 反相/同相多增益比例放大（26 组电阻增益梯度）、电压跟随器、等权/均值加法器与多组电阻比例（18 例）、差分减法器、多阈值/反相/同相滞回比较器（10 例）；2N2222 共射与射极跟随器、电阻分压对比、惠斯通电桥、二极管或门、一阶 RC 充放电 |
| **51 单片机应用 (`mcu-8051`)** | 35 | 十字路口交通灯、LCD1602 双页显示、CD4094 串转并扩展与二进制计灯、四相步进电机（正反转/双速）、9600bps 串口通讯、六位数字时钟、PWM 三档调速、4×4 矩阵键盘、ADC0808 电压表、外部中断计数与报警锁存、8 种 LED 花样（二进制/格雷码/Knight Rider/VU/SOS/双灯追逐/中心扩散/按键移位）、单/双位数码管计数与启停控制 |
| **电源与稳压 (`power-supply`)** | 70 | 78xx 全系（7805/06/08/09/12/15/18/24）与 79xx 负压（7905/08/09/12/15）及多档输入电压梯度、78xx/79xx 正负对称双电源、LM317T 可调稳压（多组目标电压输出梯度）、1N4728A–1N4744A 稳压管并联稳压、桥式/半波整流滤波对比、Greinacher 二倍压升压 |
| **电机与驱动接口 (`motor-interface`)** | 45 | L293D H 桥（含 EN1 使能三态控制与正反转/停止状态组合）、2N2222/2N3904 三极管与 TIP122 达林顿管驱动电机/灯泡/蜂鸣器/继电器/LED 阵列、继电器隔离驱动、IRLZ44N 逻辑电平 MOSFET 低边开关、4N25/PC817 光耦隔离（12V/24V/级联 NPN/驱动 MOSFET 电机） |

## 新手快速上手（两条路径任选）

### 路径 A：零配置直接玩（不需要装 Python 依赖）

1. 打开在线站点 https://2077fake.github.io/proteus9-circuit-library/ ，挑一个电路下载 ZIP。
2. 解压 ZIP，用 **Proteus 9.1 SP2 (9.1.42460)** 双击里面的 `.pdsprj`。
3. 点左下角绿色 ▶ 运行；含单片机的工程若提示找不到程序，双击 `U1` 把 `Program File` 指到同目录的 `.hex` 即可。

### 路径 B：全自动化脚本链路（自动部署 + 打开 Proteus + 实战改参）

前置条件：**Windows 10/11**、**Proteus 9.1 SP2（PDS build 9.1.42460）**、**Python 3.10+**。`atelier-51` 自动化引擎与空白母版模板都不需要你另外下载配置。

```powershell
# 1. 克隆仓库并安装 2 个轻量 Python 依赖
git clone https://github.com/2077fake/proteus9-circuit-library.git
cd proteus9-circuit-library
pip install pillow numpy

# 2. 一键体检 + 自动部署（自动下载公开引擎到 .cache/atelier-51，并开启注册表 ProPilot MCP）
python scripts/pipeline.py doctor --fix

# 3. 打开 Proteus 9.1 把 7806 稳压电路跑起来（窗口最大化留在桌面，随便改随便保存，不动仓库原文件）
python scripts/pipeline.py play pwr-08-7806-regulator

# 4. 实战调整：连续修改 BAT1 输入电压，实机跑 3 遍并自动读出电压表数值、生成对比截图
python scripts/pipeline.py adjust pwr-08-7806-regulator --sweep BAT1=12V,8V,6V

# 5. 试一下自动点击逻辑开关（脚本自动点画布上的 LOGICSTATE，观察逻辑探针翻转）
python scripts/pipeline.py play dig-20-nand-to-or --actions --close-after 3
```

**关于 ProPilot MCP（脚本控制 Proteus 的通道）：** Proteus 9.1 默认可能未开启 ProPilot MCP，`doctor --fix` 会写入当前用户注册表 `HKCU\Software\Labcenter Electronics\Proteus 9 Professional\PROPILOT\MCP Configuration`（`enabled=1, port=8001`）帮你开启。MCP 端口只归**第一个**启动的 Proteus 进程占用，所以跑实机脚本前请先关掉多余的旧 Proteus 窗口（`doctor` 会自动检查端口占用并提醒）。若你的 Proteus 不是默认安装路径，设置环境变量 `PROTEUS_PDS=C:\...\PDS.exe` 即可。

## 全自动化链路

「环境体检 → 实机运行 / 改参 → 电路规格 → 原理图 → 实机仿真 → 证据归档 → 站点打包 → 质量门禁」全部收敛到唯一入口 `scripts/pipeline.py`，本地与 GitHub Actions 共用同一道门禁：

| 阶段 | 命令 | 作用 |
| --- | --- | --- |
| 环境体检 | `python scripts/pipeline.py doctor [--fix]` | 检查 Windows/Python 依赖、Proteus 安装路径与 9.1.42460 版本、ProPilot MCP 开关与端口占用、引擎与模板；`--fix` 自动拉引擎并开启 MCP |
| 打开试玩 | `python scripts/pipeline.py play <id或.pdsprj或.zip> [--actions] [--close-after 秒]` | 在 Proteus 9.1 中最大化运行电路；默认把窗口留在桌面交给你实操；`--actions` 自动执行该规格的点击演示；按电路 id 运行时自动复制到 `out/play/` 隔离运行 |
| 实战改参 | `python scripts/pipeline.py adjust <id> --sweep REF=v1,v2,v3` 或 `--set REF=VAL [--set REF2=VAL2]` | 在 `out/adjust/` 隔离副本上同时改写工程 DSN 与 CDB 里的器件值，逐档在实机 Proteus 跑稳后读取真实电压表与工作点电压，输出对比表格、`adjust_report.json` 和各档 `live.png` |
| 离线门禁 | `python scripts/pipeline.py gate` | 逐电路校验 `circuit.json`、`.pdsprj` 容器与 0 斜线、`simulation.log` / `.sdf` 证据、PNG 截图与 LIVE 动画（960×600、多帧、确有画面变化），约 25 秒 |
| 教学解析生成 | `python scripts/enrich_analysis.py [--check]` | 按电路家族与真实参数为每个 `circuit.json` 生成/刷新 `logicAnalysis`（逻辑分析）、`formulas`（计算公式）与 `triggerFeedback`（触发→反馈）；改后需重跑 `catalog` 与门禁 |
| 丝印自动排版 | `python scripts/arrange_labels.py [--check\|--apply] [id ...]` | 扫描 `.pdsprj` 中位号/参数标签，按器件外形与导线/元件/其他标签避让重排，消除标签压线、遮挡符号；`simulate` 重建电路时会自动调用，改后需 `catalog` 重新生成预览与下载包 |
| 站点同步门禁 | `python scripts/pipeline.py gate --with-site` | 追加核对 `site/data/circuits.json`、站点预览资源与 500 个 ZIP 下载包是否与 `circuits/` 逐成员一致（PNG / WebP / `.pdsprj` 逐字节，SDF / 日志 / 源码去 CR 换行后比对） |
| 规格预览 | `python scripts/pipeline.py render [id ...] [--all]` | 不启动 Proteus，把指定或全部 486 条构建规格重建到临时目录并校验 0 斜线，不改动仓库文件 |
| 实机流水线 | `python scripts/pipeline.py simulate [id ...] [--out-dir 目录] [--force] [--keep-open]` | 生成原理图 → Proteus 9.1 归一化 → 实机仿真 → 截图 / LIVE 动画 → 日志 / SDF / `circuit.json`；默认跳过已完整的工件，加 `--out-dir out/try` 可在隔离目录试跑而不改动 `circuits/` |
| 补录证据 | `python scripts/pipeline.py evidence <id> [--all]` | 不重建原理图，只对已有工程打开 Proteus 跑一小段仿真并补录 `simulation.log` 与 `.sdf`（支持全部 500 个电路） |
| 规格清单 | `python scripts/pipeline.py list` | 查看全部 500 个电路的工件状态与 `BLD` 列（486 个有构建规格可用 `render`/`simulate`；其余 14 个精选电路可直接 `play`/`adjust`/`evidence`） |
| 打包发布 | `python scripts/pipeline.py catalog` | 重建站点数据、16:10 纯电路预览、内容哈希与 ZIP 下载包；ZIP 使用固定时间戳与 LF 文本换行（`.gitattributes` 同步约定），内容不变时在 Windows / Linux 上重复构建逐字节一致 |
| 一条龙 | `python scripts/pipeline.py all` | `gate` → `catalog` → `gate --with-site` |

所有实机脚本对引擎的查找顺序为：环境变量 `ATELIER51_ROOT` → 同级目录 `../atelier-51` → 本仓库 `.cache/atelier-51`（缺失时自动从公开 [`2077fake/atelier-51`](https://github.com/2077fake/atelier-51) 下载 ZIP 解压）→ 作者本机开发目录（兼容用）。`.cache/` 与 `out/` 均已加入 `.gitignore`，试跑不会在 `git status` 里留下垃圾。51 单片机电路默认复用仓库随附的预编译 `.hex` 与 `.A51` 源码并自动复制到目标目录，因此**没安装 Keil C51 的电脑也能正常 `render` / `simulate` / `play`**；需要重新汇编时设置环境变量 `MC51_REBUILD_FIRMWARE=1`（要求 Keil 安装在 `C:\Keil_v5\C51`）。

推送 `main` 或提交 PR 时，`.github/workflows/pages.yml` 先在 `windows-latest` 上检出公开的 [`atelier-51`](https://github.com/2077fake/atelier-51) 引擎并运行 `gate --with-site`；只有门禁通过才会打包并部署 GitHub Pages。

## 隐私、安全与维护

- **隐私**：仓库内 500 个电路与站点静态资源不含本机用户名路径、个人邮箱或令牌；Proteus 仿真日志中的网表临时目录统一脱敏为 `%TEMP%\LISAxxxx.SDF`。站点为纯静态页面，无登录、无第三方统计。详见 [`PRIVACY.md`](PRIVACY.md)。
- **门禁内置隐私扫描**：`python scripts/pipeline.py gate --with-site` 同时检查电路文本工件与站点数据/脚本；`python scripts/pipeline.py sanitize` 可一键幂等脱敏（改动日志后需重跑 `catalog` 再跑门禁）。
- **门禁一致性与完整性**：每个站点条目带 `manifestFingerprint`（手动改 `circuit.json` 后未重建站点会直接报错），BOM 里的芯片型号必须真实出现在对应 SDF `*PARTLIST` 中；`logicAnalysis` / `formulas` / `triggerFeedback` 三个教学解析字段纳入清单结构校验、指纹与站点逐字段比对，并写入 ZIP 内 `README.txt` 与详情页弹窗；同时核对 `styles.css?v=` / `app.js?v=` / `circuits.json?v=` 与磁盘内容哈希。隐私规则版本 `RULES_VERSION = "1.0.0"` 与 atelier-51 共用（覆盖 Windows / Linux / WSL / UNC 路径）。
- **提交前扫描**：`git config core.hooksPath .githooks` 启用 `.githooks/pre-commit`，暂存内容含本机用户目录、个人邮箱或令牌时直接拒绝提交。
- **安全策略**：漏洞与隐私问题请走 GitHub Security Advisories 私密报告，见 [`SECURITY.md`](SECURITY.md)。
- **维护与后续计划**：日常改动铁律、备份恢复、泄露应急与路线图见 [`docs/MAINTENANCE.md`](docs/MAINTENANCE.md)、[`docs/ROADMAP.md`](docs/ROADMAP.md)。
- **许可**：[`LICENSE`](LICENSE) 采用 **MIT No-Claude License（MIT 条款 + 禁止 Claude 使用附加条款）**：除禁止将本仓库内容用于 Anthropic Claude 的训练、评测、代码生成/补全、自动代理等用途外，其余仍按 MIT 宽松条款提供（允许商业使用、修改与再分发）；这是自定义许可，不是 OSI 标准 MIT。Proteus 为 Labcenter Electronics Ltd. 商标，本仓库不包含软件本体。

当前门禁基线（2027-01-02）：`circuits=500 components=4604 wires=9291 images=526 animated=452 static=48 sdf_nets=5746`，0 error / 0 warning。48 个没有 LIVE 动画的电路全部是纯直流稳态电路（43 个 78xx/79xx/LM317/稳压管直流稳压、5 个电阻分压/运放/三极管静态工作点），没有随时间变化的观测量，因此保留静态原理图。

## 后续持续扩展电路的流程

本仓库采用**数据驱动架构**，每次新增电路只需：

1. 将新电路的 `.pdsprj`、仿真截图（`images/*.png`）、固件/网表与 `circuit.json` 放入 `circuits/<circuit-id>/`；
2. （可选）对于动态/交互电路，运行实机录屏脚本自动录制去界面、无抖动的 Proteus 9.1 实操动画（`images/demo.webp`）：
   ```bash
   python scripts/record_animations.py <circuit-id>
   ```
3. 若为新电路，运行 `python scripts/enrich_analysis.py`（如属新器件家族，在脚本中补充对应规则）生成逻辑分析、公式与触发反馈，再运行打包脚本自动完成零斜线布线质检、16:10 纯电路裁切、内容哈希防缓存以及 ZIP 下载包更新：
   ```bash
   python scripts/build_catalog.py
   ```
4. 运行离线门禁确认通过（`python scripts/pipeline.py gate --with-site`），再提交并推送至 `main`，GitHub Actions（`.github/workflows/pages.yml`）会先跑同一道门禁、通过后自动部署最新站点至 GitHub Pages。

带构建规格的批量电路（`scripts/build_batch*.py`、`scripts/build_exp_*.py` 导出的 486 条 `SPECS`）可以直接走统一入口：`pipeline.py render --all` 离线验规格，`pipeline.py simulate --all` 增量补跑缺失工件，`pipeline.py evidence <id>` 给已有工程补录日志与网表。

## 说明

- 所有电路均在 **Proteus 9.1 SP2 (Build 42460)** 中实机运行并截屏/录屏验证，且全库执行 **0 斜线正交布线门禁**。
- 全库 500 电路已用 `scripts/arrange_labels.py` 重排位号与参数丝印，标签避开导线、器件符号和其他标签；站点卡片与详情首图默认展示静态原理图，可一键切换查看 **LIVE 实操动画** 与其余截图。
- 含 51 单片机的电路包内均附带 `.A51` 汇编源码与已编译的 `.hex` 文件；打开 `.pdsprj` 后如路径不同，双击 `U1 (AT89C51)` 将 `Program File` 指向压缩包内的 `.hex` 即可运行。
- 本仓库仅供个人学习、教学演示与仿真实验参考；Proteus 为 Labcenter Electronics Ltd. 的商标。
