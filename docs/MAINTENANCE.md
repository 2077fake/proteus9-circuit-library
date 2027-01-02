# 维护手册（Maintenance）

本仓库是「Proteus 9.1 实机仿真电路库 + 静态站点」，维护重点在于**内容一致性、门禁可复现与隐私保护**。

## 1. 日常改动流程（铁律）

1. 改电路 / 改站点 / 改脚本；
2. 本地跑质量门禁，必须 0 error 0 warning：
   ```powershell
   python scripts/pipeline.py gate --with-site
   ```
3. 若改动涉及 `circuits/`（新增、改图、改日志）或 `scripts/build_catalog.py`：
   ```powershell
   python scripts/arrange_labels.py --check            # 丝印标签是否仍有压线/重叠（0 moved 为通过）
   python scripts/enrich_analysis.py                   # 同步刷新 500 条逻辑分析/公式/触发反馈，并做结构自检
   python scripts/pipeline.py catalog                  # 重建 circuits.json、预览图、ZIP 与哈希（约 3 分钟）
   python scripts/pipeline.py gate --with-site
   ```
   若新增或 `simulate --force` 重建电路后仍有标签贴线，先 `python scripts/arrange_labels.py --apply`，再重新截图/打包。
4. 涉及页面脚本时另跑 `node --check site/app.js`；
5. 提交前确认隐私扫描通过（见下节），提交并推送 `main`；
6. CI（`.github/workflows/pages.yml`）在 `windows-latest` 上先跑同一道门禁，通过后才部署 Pages：
   ```powershell
   gh run list --repo 2077fake/proteus9-circuit-library --limit 3
   gh run watch <run-id> --repo 2077fake/proteus9-circuit-library --exit-status --interval 15
   ```
7. **绝不"试错 push"**：推送前在仓库外做一次全新克隆验证（清掉 `ATELIER51_ROOT` 等环境变量）：
   ```powershell
   git clone <本地仓库或远端> F:\temp_pcl_verify
   Set-Location F:\temp_pcl_verify
   Remove-Item Env:ATELIER51_ROOT -ErrorAction SilentlyContinue
   python -m pip install pillow numpy
   python scripts/pipeline.py gate --with-site
   git status --porcelain    # 必须为空
   Set-Location F:\相关项目\数字IC设计\proteus9-circuit-library   # 切出后才能删除临时克隆
   ```

## 2. 隐私与安全门禁

| 命令 | 作用 |
| --- | --- |
| `python scripts/pipeline.py gate --with-site` | 包含隐私扫描：`circuits/` 下文本工件与站点数据/脚本中不得出现本机用户目录、个人邮箱、令牌 |
| `python scripts/pipeline.py sanitize` | 把 `C:\Users\<用户名>\...\Temp\` 等路径原地替换为 `%TEMP%` / `%USERPROFILE%`（幂等）；随后必须重跑 `catalog` 与 `gate --with-site`，因为 ZIP 一致性门禁会逐字节校验日志 |
| `python scripts/privacy.py --check [路径...]` | 只扫描不改动；命中返回非零退出码 |
| `python scripts/privacy.py --fix [路径...]` | 只脱敏路径类，不处理令牌/邮箱（令牌/邮箱必须手动删除） |
| `.githooks/pre-commit` | 提交前自动扫描暂存文本；启用一次即可：`git config core.hooksPath .githooks` |

**泄露应急处理：**

1. 立即轮换泄露的令牌/密钥（撤销并重新生成），再清理仓库——GitHub 历史里的旧提交可被任意人拉取；
2. 当前树：`sanitize` → `catalog` → `gate --with-site` → 提交；
3. 历史提交：
   ```powershell
   python -m pip install git-filter-repo
   git bundle create F:\backups\<repo>-before-scrub.bundle --all   # 本地备份，切勿公开
   git filter-repo --replace-text replace.txt --mailmap mailmap.txt
   git remote add origin git@github.com:2077fake/<repo>.git         # filter-repo 会移除远端
   git push --force-with-lease origin main
   ```
   `replace.txt` 每行形如 `C:\Users\<旧用户名>\AppData\Local\Temp\==>%TEMP%\`；
   `mailmap.txt` 把旧邮箱映射到 `<id>+2077fake@users.noreply.github.com`。
   重写历史会改变所有 commit SHA，必须在本地备份 + 全新克隆验证后再强推；
   已分叉的公开克隆/旧 SHA 可能被 GitHub 缓存一段时间，敏感凭证仍以轮换为准。
4. 强制推送后确认 CI 绿、Pages 正常、旧链接内容已更新。

## 3. 备份与恢复

- 每季度或大改前做一次本地镜像备份（放仓库外的私有目录，不要提交到公开仓库）：
  ```powershell
  git clone --mirror git@github.com:2077fake/proteus9-circuit-library.git F:\backups\pcl-mirror.git
  ```
- 恢复：`git clone F:\backups\pcl-mirror.git proteus9-circuit-library` 后按需 `git push --mirror`。
- 站点为可重建产物：`python scripts/pipeline.py catalog` 能从 `circuits/` 完整复现 `site/data/circuits.json`、预览图与 500 个 ZIP。
- 引擎 `.cache/atelier-51` 可随时删除，`doctor --fix` 会自动重新下载。

## 4. 仓库设置基线（GitHub）

- 分支保护 `main`：禁止 force push、禁止删除、要求 `Offline pipeline gate` 检查通过、管理员同样适用；
- Secret Scanning + Push Protection：开启；
- Actions：仅允许 GitHub 官方 action；工作流默认 `contents: read`，只有 deploy job 有 `pages: write` + `id-token: write`；
- Dependabot：`.github/dependabot.yml` 每月检查 actions 版本；
- 本地 git 身份使用 GitHub noreply 邮箱，禁止使用真实邮箱提交：
  ```powershell
  git config user.name "2077fake"
  git config user.email "134833765+2077fake@users.noreply.github.com"
  ```

## 5. 依赖与工具链

- 本地脚本依赖：Python 3.10+、`pillow`、`numpy`；站点校验用 Node（可选，仅 `node --check site/app.js`）。
- 引擎版本以 `2077fake/atelier-51` 的 `main` 为准；大版本升级后先本地 `gate --with-site` 再更新 `README.md` 基线数字。
- 门禁基线（2027-01-02）：`circuits=500 components=4604 wires=9291 images=526 animated=452 static=48 sdf_nets=5746`，0 error / 0 warning。

## 6. 故障速查

| 症状 | 处理 |
| --- | --- |
| `gate --with-site` 报 ZIP 与 `circuits/` 不一致 | 运行 `pipeline.py catalog` 重建，再跑 `gate --with-site` |
| 报 `privacy` 错误 | 运行 `pipeline.py sanitize`，再 `catalog` 与 `gate --with-site` |
| `catalog` 后 `index.html`/`app.js` 哈希变化 | 正常现象：`catalog` 会回写 `?v=` 缓存哈希，一并提交 |
| Windows 上 `git commit` 报 multi-pack-index 权限错误 | 后台 git maintenance 瞬时冲突，检查 `git log -1` 确认是否已提交成功即可 |
| CI 失败在 `catalog` 哈希比对 | 确认 `.gitattributes` 文本统一 LF、ZIP 使用固定时间戳，重新 `catalog` 后全新克隆复核 |
