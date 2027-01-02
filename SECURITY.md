# 安全策略（Security Policy）

## 支持的版本

本仓库是数据 + 脚本型公开仓库，只对 `main` 分支的最新提交提供安全维护。

## 报告漏洞或隐私问题

请**不要**在公开 Issue 中粘贴任何敏感信息（本机路径、邮箱、令牌、序列号）。
请通过 GitHub 的私密渠道报告：

- 仓库页面 → **Security** → **Advisories** → **Report a vulnerability**
  （<https://github.com/2077fake/proteus9-circuit-library/security/advisories/new>）

报告中可包含：受影响的文件/提交、复现步骤、影响面与建议修复方式。
维护者会在确认后尽快修复并在公告中致谢（如你希望署名）。

## 我们在仓库层面做的防护

| 措施 | 说明 |
| --- | --- |
| 隐私门禁 | `scripts/pipeline.py gate` 内置隐私扫描，电路文本工件、站点数据与页面脚本中不得出现本机用户目录、个人邮箱或令牌；CI 在 `windows-latest` 上强制执行 |
| 脱敏命令 | `python scripts/pipeline.py sanitize` / `python scripts/privacy.py --fix` 可把 `C:\Users\<用户名>\...\Temp\` 等路径幂等替换为 `%TEMP%` / `%USERPROFILE%` |
| 写入即脱敏 | `pipeline.py evidence` 与各批量构建脚本写 `simulation.log` 时统一经过 `privacy.redact_text` |
| 本地钩子 | `.githooks/pre-commit` 在提交前扫描暂存文件，可通过 `git config core.hooksPath .githooks` 启用 |
| 密钥扫描 | 仓库已开启 GitHub Secret Scanning 与 Push Protection |
| 分支保护 | `main` 禁止强制推送与删除，必需检查通过后才能合并 |
| 最小权限 CI | 工作流默认 `contents: read`，仅部署 job 临时获取 `pages: write` + `id-token: write` |
| 不收集数据 | 站点为纯静态页面，无登录、无 Cookie、无第三方统计脚本 |

## 给贡献者 / 使用者

- 不要把你的 `simulation.log`、`*.workspace`、`.env`、Keil 工程中间文件直接提交；
  提交前先跑 `python scripts/pipeline.py gate`。
- 从压缩包下载的 `.pdsprj` 来自社区维护的公开资料，打开前请自行确认来源可信；
  本仓库不包含任何可执行安装程序。
- 使用 `play` / `adjust` 时脚本会复制工程到 `out/` 下隔离目录，不会改动 `circuits/` 原文件。
