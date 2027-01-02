# 隐私说明（Privacy）

本仓库与配套站点（<https://2077fake.github.io/proteus9-circuit-library/>）面向教学与个人学习，
尽量减少数据接触面。

## 站点收集什么

**什么都不收集。** 站点是纯静态的 GitHub Pages 页面：

- 没有账号登录、没有评论、没有表单提交；
- 不使用 Cookie、localStorage 仅保存界面偏好（主题、视图模式、筛选条件），不上传服务器；
- 不加载第三方统计、广告或跟踪脚本；字体与图标全部随站点静态资源自带；
- 访问日志由 GitHub Pages 按其隐私声明处理，与本仓库无关。

## 仓库里可能出现的信息

- 电路工程的 `simulation.log` 中，Proteus 会记录网表临时文件路径。入库前统一脱敏为
  `%TEMP%\LISAxxxx.SDF` 这类中性占位，不包含任何本机用户名或真实目录结构。
- 仓库内所有截图与动画为 Proteus 9.1 画布窗口裁切，不含桌面、任务栏与个人信息。
- 提交身份使用 GitHub noreply 邮箱，不公开个人邮箱。
- `circuits/mcu-*` 附带的 8051 汇编/HEX 为示例代码，不含作者或学校身份信息。

## 你在本地运行脚本时会碰到什么

- `pipeline.py doctor --fix` 会写入当前用户注册表
  `HKCU\Software\Labcenter Electronics\Proteus 9 Professional\PROPILOT\MCP Configuration`
  来开启 Proteus 9.1 的本地 ProPilot MCP 端口（`127.0.0.1:8001`）。这只影响本机、可随时关闭；
  脚本不会把注册表内容或任何本机信息上传到网络。
- `play` / `adjust` 会把电路复制到 `out/play/`、`out/adjust/` 隔离目录运行，原 `circuits/` 不被修改。
- 自动下载引擎只访问公开的 GitHub 仓库 `2077fake/atelier-51` 与 PyPI，不包含遥测。

## 门禁里的隐私与完整性检查

- 隐私规则版本 `RULES_VERSION = "1.0.0"`（`scripts/privacy.py`），与配套引擎仓库 atelier-51 的
  `pds9_automatic_api/redact.py` 共用同一版本号；覆盖 Windows 用户目录、Linux/WSL 挂载路径
  （`/mnt/<盘符>/Users/<用户>/...`）、UNC 共享路径（`\\server\Users\<用户>\...`）、个人邮箱与令牌形态。
- `pipeline.py gate` 会检查敏感信息，并核对 `site/` 资源版本哈希、每个电路的
  `manifestFingerprint`（`circuit.json` 改动后未重建站点即报错）以及 BOM 芯片型号是否真的出现在 SDF 网表里。

## 清理你自己本地的隐私痕迹

如果你基于本仓库改造并准备公开自己的副本，建议按顺序执行：

```powershell
python scripts/pipeline.py sanitize        # 脱敏 circuits/ 下的日志文本
git config user.email "<你的GitHub noreply>"  # 不要用真实邮箱提交
git config core.hooksPath .githooks        # 启用预提交隐私扫描
python scripts/pipeline.py gate --with-site
```

如果曾经推送过含个人路径/邮箱的提交，请参考 `docs/MAINTENANCE.md` 中的历史清洗步骤。
