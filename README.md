# Proteus 9.1 Circuit Library

> 开箱即用的 Proteus 9.1 SP2 实机仿真电路库 · 涵盖 51 单片机、数字逻辑 IC、模拟与 555 定时、电源稳压与电机驱动。

**在线浏览与下载站（GitHub Pages）：** https://2077fake.github.io/proteus9-circuit-library/

## 收录门类（已收录 20 个实机仿真通过电路 · 15 个含 LIVE 实操动画）

| 分类 | 数量 | 代表电路 |
| --- | --- | --- |
| **51 单片机应用 (`mcu-8051`)** | 7 | 十字路口交通灯、LCD1602 双页显示、CD4094 三线扩展 8 路 LED、四相八拍步进电机、9600bps 串口通讯、六位数码管数字时钟、**定时器 PWM 三档直流电机调速** |
| **数字逻辑 IC (`digital-logic`)** | 7 | 74LS00 四与非门构建异或门、74LS138 组合逻辑函数、双片 74LS90 六十进制计数器、74LS175 四路抢答器、**74LS161 同步置数法十二进制计数器**、**74LS194 扭环形八进制计数器**、**74LS151 三人表决器** |
| **模拟与定时电路 (`analog-555`)** | 3 | NE555 多谐振荡器双色 LED 交替闪烁、**NE555 单稳态触发器（1.1s 脉冲延时）**、LM741 反相比例放大器 |
| **电源与稳压 (`power-supply`)** | 2 | 7805 三端线性稳压 12V→5.00V 直流电源、**单相桥式整流与 470µF 电容滤波切换实验** |
| **电机与驱动接口 (`motor-interface`)** | 1 | L293D H 桥 12V 直流电机正反转与制动驱动电路 |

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
4. 提交并推送至 `main`，GitHub Actions（`.github/workflows/pages.yml`）会自动部署最新站点至 GitHub Pages。

## 说明

- 所有电路均在 **Proteus 9.1 SP2 (Build 42460)** 中实机运行并截屏/录屏验证，且全库执行 **0 斜线正交布线门禁**。
- 站点支持一键切换 **LIVE 实操动画**（卡片预览与详情大图均默认播放真实仿真动图，可随时切回静态原理图）。
- 含 51 单片机的电路包内均附带 `.A51` 汇编源码与已编译的 `.hex` 文件；打开 `.pdsprj` 后如路径不同，双击 `U1 (AT89C51)` 将 `Program File` 指向压缩包内的 `.hex` 即可运行。
- 本仓库仅供个人学习、教学演示与仿真实验参考；Proteus 为 Labcenter Electronics Ltd. 的商标。
