# 后续计划（Roadmap）

更新时间：2027-01-02 · 当前版本：500 电路 / 226+ 预览图 / 452 个 LIVE 动画 / 0 error 门禁 / 隐私规则 v1.0.0

## 已完成（近期）

- [x] 电路库规模：200 → 500，覆盖数字逻辑 IC、模拟与 555、51 单片机、电源稳压、电机与接口五大类
- [x] 站点移动端修复：顶栏单行、横滑分类条、徽标不折行、全屏详情弹窗、横滑缩略图、Lightbox 缩放与拖动
- [x] 桌面端 UI 重构：Hero/KPI、两步器件系列分类、列表视图、组合筛选与深浅主题
- [x] 全链路收敛到 `scripts/pipeline.py`（gate / catalog / doctor / play / adjust / sanitize）
- [x] 隐私加固：498 份仿真日志脱敏为 `%TEMP%`、gate 内置隐私扫描、写入即脱敏、pre-commit 钩子、许可证（由 MIT 切换为 PolyForm Noncommercial 1.0.0 + No-AI 附加条款，禁止商业与 AI 训练）、SECURITY/PRIVACY/MAINTENANCE 文档、最小权限 CI、分支保护基线
- [x] 学习路径导览：新增「数字电路实验入门 / 模拟电路与定时 / 电源与驱动实战 / 51 单片机实训」4 条路径共 24 个精选步骤，逐步直达详情弹窗并可进入对应门类
- [x] 站点全文搜索：按名称/型号/标签/ BOM 匹配，支持空格多词 AND、`/` 快捷键聚焦、`<mark>` 命中高亮与空结果引导
- [x] `gate` 增加电路清单指纹（`manifestFingerprint`）与器件类型一致性检查：`circuit.json` 改动后未重建站点、BOM 芯片未出现在 SDF `*PARTLIST` 都会报错；顺带修正 `dig-04-quiz-buzzer` 清单里多余的 74LS04
- [x] 站点完整性摘要校验：`gate --with-site` 校对 `styles.css?v=` / `app.js?v=` / `circuits.json?v=` 与磁盘内容哈希
- [x] 隐私规则与 atelier-51 对齐：共用 `RULES_VERSION = "1.0.0"`，补充 WSL 挂载路径与 UNC 共享路径脱敏/检测
- [x] 全库 500 电路元器件几何重叠审查（pin 包围盒 + 最小体宽两两相交扫描），修复 `ifc-19` / `ifc-41` 中 R3 与 LED 的实体遮挡并重新实机仿真截图
- [x] 全库 500 电路教学解析：`circuit.json` 新增 `logicAnalysis` / `formulas` / `triggerFeedback`，由 `scripts/enrich_analysis.py` 按家族和真实参数生成；详情弹窗新增「逻辑分析 / 计算公式 / 行为触发与反馈」三区块（桌面双栏、手机单栏），同步写入 ZIP `README.txt` 并纳入指纹、站点比对与门禁校验
- [x] 详情页主题化解析组件：新增 SVG 图标与 CSS 变量样式，深浅主题、桌面与 360/375 手机端无横向溢出
- [x] 丝印自动排版：新增 `scripts/arrange_labels.py`，按器件外形（IC 边框、电容极板、LED 圆圈、电阻框等）与导线/元件/其他标签避让重排位号与参数，全库 500 个 `.pdsprj` 重排并刷新静态预览；`simulate` 重建时自动调用，站点默认展示新静态原理图（LIVE 动画改为可切换项）

## 下一阶段（Q2 2027）

### 内容与教学体验
- [ ] 电路库向 600+ 扩充：优先补齐 74 系列触发器/计数器/译码器剩余型号与运算放大器典型应用
- [ ] 为每个电路增加 1–2 行「实验现象 / 可观察结论」摘要，便于课堂直接引用
- [ ] 学习路径支持按路径一键筛选与进度标记（localStorage 记住已看过步骤）

### 工程质量
- [ ] 站点离线可用：Service Worker 缓存 `circuits.json` 与最近浏览的预览图
- [ ] 无障碍与性能：图片懒加载尺寸声明、焦点可见、颜色对比度审计
- [ ] 自动化截图回归（Playwright 移动端 360/375/390 与桌面 1280/1440）纳入 CI 或定期任务

### 安全与隐私
- [ ] 季度依赖巡检与备份演练（见 `docs/MAINTENANCE.md`）
- [ ] 规则版本升级流程：任一仓库新增脱敏规则时同步提升 `RULES_VERSION` 并互跑回归样例
- [ ] 发布签名校验摘要（SHA-256 清单）供下载包完整性核验

### 与 atelier-51 的协同
- [ ] `pipeline.py` 的子命令与 atelier-51 CLI 进一步对齐（verify / privacy-check）
- [ ] 发布一次「从零到跑通」的端到端演示脚本与录屏，放进文档
