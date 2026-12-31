---
name: github-pages-release
description: 将静态站点项目构建、迁移并发布到 GitHub Pages 的可复用流程：项目迁移与清单校验、站点构建、归档/链接/结构验收、Git 提交推送与 Pages 配置、发布后复验。适用于“构建网站”“迁移项目到新目录”“推送到 GitHub Pages”“发布检查/上线前校验”“Pages 打不开/资源 404”等请求。
---

# GitHub Pages 静态站点构建、迁移与发布

一套可重复执行的发布流程：**迁移校验 → 构建 → 验收 → 推送 → 发布后检查**。目标是让任何一台机器、任何一个新目录都能用同一条命令得到相同结果，并且推送后页面可访问、历史归档不丢。

## 1. 适用场景

- 把已有的静态站点项目迁移到新的工作目录（如 `D:\workspace\VsCodeWorkspace\开源项目\<项目>`），且不覆盖目标目录已有内容。
- 从源码/归档快照重新生成 `docs/`（或其它发布目录），并确认生成幂等。
- 首次或日常推送到 GitHub Pages：`git init` / `remote add` / `push`，配置 Pages 来源（分支 `/docs` 或 GitHub Actions）。
- 上线前检查：站内死链、归档索引与快照是否一致、关键结构数量、敏感/禁用文案、工作流 YAML 是否可用。
- 发布后排查：页面 404、CSS/JS 未加载、子路径资源失败、归档页空白。

## 2. 输入参数

| 参数 | 必填 | 默认 | 说明 |
|---|---|---|---|
| `project_dir` | 是 | 当前工作目录 | 项目根目录（含 `build_site.py`、`site_src/`、`content/`、`data/`、`docs/`） |
| `out_dir` | 否 | `docs` | 站点输出目录，相对 `project_dir`；GitHub Pages 分支部署时目录名需与 Pages 设置一致 |
| `python` | 否 | `python`（本项目用 `D:/miniconda/python.exe` 或承担构建的 `python3`） | 构建脚本解释器；生成器只用标准库，Python 3.9+ 即可 |
| `target_dir` | 迁移时必填 | — | 迁移目标父目录，如 `D:\workspace\VsCodeWorkspace\开源项目` |
| `project_name` | 迁移时必填 | — | 新项目文件夹名（ASCII、与仓库名一致，如 `meiri-yaowen-pages`）；已存在则中止，不覆盖 |
| `repo_url` | 推送时必填 | — | GitHub 仓库地址，如 `https://github.com/<user>/<repo>.git` |
| `branch` | 否 | `main` | 发布分支；已存在远程仓库时沿用其默认分支 |
| `pages_mode` | 否 | `branch` | `branch`（Deploy from a branch，目录 `/docs`）或 `actions`（GitHub Actions 工作流） |
| `commit_message` | 否 | 自动生成 | 提交信息 |
| `dry_run` | 否 | `false` | 只做构建/检查，不执行 `git add/commit/push` |

## 3. 迁移流程（目标目录必须为空且不覆盖）

```bash
# 1) 检查目标不存在，再创建
test ! -e "$TARGET_DIR/$PROJECT_NAME" || { echo "目标已存在，中止"; exit 1; }
mkdir -p "$TARGET_DIR/$PROJECT_NAME"

# 2) 保留时间戳复制；排除缓存与探测目录（不要复制 .git 之外的临时产物）
cp -a "$SRC"/. "$TARGET_DIR/$PROJECT_NAME"/
find "$TARGET_DIR/$PROJECT_NAME" -name "__pycache__" -type d -prune -exec rm -rf {} +
find "$TARGET_DIR/$PROJECT_NAME" -name "_probe" -type d -prune -exec rm -rf {} +

# 3) 清单比对（排除 .git、缓存、测试目录）
diff <(cd "$SRC" && find . -type f ! -path './.git/*' ! -name '*.pyc' | sort) \
     <(cd "$DEST" && find . -type f ! -path './.git/*' ! -name '*.pyc' | sort)
# 两边都输出 42 个文件、逐文件 sha256 一致才继续
```

Git 处理：

```bash
cd "$DEST"
# 源目录不是 Git 仓库：初始化基线
git init -b main
git config core.autocrlf false && git config core.eol lf
printf '* text=auto eol=lf\n*.png binary\n*.jpg binary\n*.gif binary\n*.ico binary\n*.zip binary\n' > .gitattributes
git add -A && git commit -m "chore: import site baseline"

# 源目录是 Git 仓库：保留历史与远程
# git clone --no-hardlinks "$SRC" "$DEST"（或 cp -a 时保留 .git）
git remote -v   # 确认 origin 仍在；缺失时 git remote add origin "$REPO_URL"
```

> 源目录没有 `.git` 时，不存在可保留的历史/远程：如实说明，并新建 `main` 分支基线提交；不要伪造远程地址，等拿到 `repo_url` 再 `git remote add origin`。

## 4. 构建

```bash
cd "$DEST"
"$PYTHON" build_site.py --out "$OUT_DIR"
```

生成器约定：
- 读取 `content/issue_<date>.json`、`data/raw_<date>.json` 与 `docs/data/<date>/` 既有快照，合并扫描出全部日期。
- 每期输出 `issues/<date>.html`、`md/<date>.md`、`data/<date>/{issue,raw,meta}.json`；
  `archive.html` 列全部期数并支持月份/日期/关键词筛选与排序；`assets/archive.json` 为机器可读索引。
- 历史保护：日期目录隔离；同日修订把旧快照复制到 `data/<date>/history/revNN-<hash8>/`，`meta.json.revision` 递增。
- 访问统计（目录下方独立板块 + 明细弹层）：每期页面（`index.html` 与 `issues/<date>.html`）在目录模块 `<aside class="toc-col">` 内、目录列表 `<nav><ol class="toc">…</ol></nav>` 之后，注入独立的 `<section class="visit-box">`（不进入目录列表、无 `data-cat`，原有目录内容与顺序不变）；弹层 `#visit-pop` 位于 `</body>` 前。`build_site.py` 定义 `VISIT_API` / `VISIT_STORE`，`site_src/site.js` 以 TextDB 公共文本库（`https://textdb.online/<key>` 读取、`POST /update/?key=<key>` 写入单份 JSON 日志）记录每次页面浏览：每条 `{i: 公网 IP, t: 秒级时间戳, p: 页面, k: 记录标识}`，写入后回读校验并在被并发覆盖时重试追加；累计访问次数 = 合法明细条数（同源计算，始终一致），写入 `[data-visit-count]` / `[data-visit-total]` / `[data-visit-record-count]` 并渲染 `[data-visit-rows]`。点击板块打开弹层（Esc / 遮罩 / 关闭按钮可关，打开只刷新不新增访问），逐条展示 IP 与北京时间（UTC+8，精确到秒）。本地预览（`file://`、`localhost`、`127.0.0.1`）只读不新增；接口失败回退 `localStorage` 缓存并提示，仍失败显示 `—`。
- 幂等：同一份输入重复构建，`index.html`、`issues/<date>.html` 字节应完全一致（生成时间等取自 `meta.json.archived_at`，不取当前时钟）。

## 5. 验收（发布检查）

运行随附脚本（退出码 0 为通过，非 0 直接阻断推送）：

```bash
"$PYTHON" "<skill_dir>/scripts/check_site.py" --project "$DEST" --site "$OUT_DIR" --require-git
```

脚本检查项：
1. 必备文件：`index.html`、`archive.html`、`.nojekyll`、`assets/archive.json`、`assets/site.css`、`assets/site.js`、`assets/archive.js`。
2. 归档索引：`archive.json` 的 `dates` 与 `issues` 一致，`latest` 在列表中，每个日期都有页面、MD、`issue/raw/meta` 三个 JSON。
3. 归档页：`arch-item` 数量 ≥ 期数，存在筛选/排序/空态节点，无 JS 时仍列出全部期数。
4. 每期页面结构：6 个板块 `<section class="sec">`、6 个目录项、热搜 10 行、Trending 9 项、术语释义成对（`gitem == term × 2`）。
5. 链接：所有相对 `href/src` 解析到站内真实文件；禁止以 `/` 开头的站内绝对路径（Pages 子路径下会 404）。
6. 禁用文案：`AI 辅助整理`、`本期来源`、`本期共`、`全部条目附原文链接` 计数为 0。
7. 工作流（若存在）：YAML 可解析，包含 `checkout`、`setup-python`、`build_site.py --out`、`upload-pages-artifact`、`deploy-pages`，且 `permissions` 含 `pages: write` / `id-token: write`。
8. Git（`--require-git`）：在仓库内、当前分支为 `main`/`master`、工作区干净（构建不得产生未提交差异）。
9. 语法：`python -m py_compile` 全部 `.py`；`node --check` 全部 `.js`（有 Node 时）。
10. 访问统计：`index.html` 与全部 `issues/*.html` 的 `<ol class="toc">` 目录列表内不得含任何 `visit` 节点（`toc-visit` 全站清零）；目录列表之后、`</aside>` 之前必须是独立的 `<section class="visit-box">`（带 `data-visit-toggle` / `data-visit-store` / `data-visit-api` / `aria-controls="visit-pop"`），每页 `data-visit-count`、`data-visit-total`、`data-visit-rows` 各恰好 1 个，且存在 `#visit-pop` 弹层与 `data-visit-close` / `data-visit-record-count` / `data-visit-status`；`assets/site.js` 含 `data-visit-toggle`、`data-visit-rows`、`textdb.online` 逻辑，`assets/site.css` 含 `.visit-box` / `.visit-pop` 样式，且与 `site_src/` 源码逐字节一致。

手动补充（有浏览器/Node 时）：
- `python -m http.server 8000 --directory docs` 后以 `http://127.0.0.1:8000/` 预览，不要只看 `file://`。
- 子路径模拟：把 `docs/` 放到 `/repo/` 下访问 `http://127.0.0.1:8000/repo/index.html`，检查 CSS/JS/归档筛选正常。
- 窄屏（320/360/390/414）无横向溢出；术语弹窗、日期下拉、筛选重置可用。

## 6. 推送与 GitHub Pages 配置

```bash
cd "$DEST"
git add -A
git commit -m "$COMMIT_MESSAGE" || true
git remote add origin "$REPO_URL" 2>/dev/null || git remote set-url origin "$REPO_URL"
git push -u origin "$BRANCH"
```

GitHub 仓库 **Settings → Pages → Build and deployment** 二选一（互斥，不要同时启用）：

| 方案 | Source | 操作 | 适用 |
|---|---|---|---|
| A 分支部署 | `Deploy from a branch` | Branch=`main`，目录=`/docs`，Save | 最简单，无需 Actions；推到 `docs/` 即生效 |
| B Actions | `GitHub Actions` | 推 `main` 触发 `.github/workflows/pages.yml`，或在 Actions 页 `Run workflow` | 需要每次推送自动重跑 `build_site.py` |

- 选方案 A 时删除或禁用 `pages.yml`（或将其触发条件改为仅 `workflow_dispatch`），避免 Actions 与分支部署互相覆盖。
- 发布后复验：`https://<user>.github.io/<repo>/`、`.../archive.html`、`.../issues/<date>.html`、`.../assets/archive.json` 返回 200；页面顶部站点导航条、CSS、筛选脚本正常。
- 若 404：确认仓库名大小写、Pages 来源目录、`.nojekyll` 是否存在、部署是否完成（Actions 日志 / Pages 构建状态）。
- 若样式或脚本 404：检查资源路径是否误用绝对路径 `/assets/...`（本项目全部相对路径）。

## 7. 验收标准（Definition of Done）

- [ ] 目标目录仅新增 `<project_name>`，未改动同目录其他项目；源目录保持原样（未被移动/删除）。
- [ ] 文件清单与 sha256 与源一致（排除 `.git`、缓存）；`docs/` 未丢期、未截断。
- [ ] `python build_site.py` 成功且重复运行后 `git status` 干净（幂等）。
- [ ] `check_site.py` 退出码 0：链接 0 死链、归档索引与快照一致、结构数量正确、禁用文案 0。
- [ ] Git：分支为 `main`（或沿用原分支），基线/历史提交存在，`git status` 干净；有 `repo_url` 时 `git remote -v` 指向目标仓库；无 `repo_url` 时明确说明未配置远程。
- [ ] 工作流 YAML 合法；Pages 方案 A/B 与仓库设置一致（不冲突）。
- [ ] 上线后：首页、归档页、历史期、静态资源、`archive.json` 均可访问，子路径部署资源不 404。

## 8. 注意事项

- **不覆盖**：目标文件夹已存在立即中止；不要对目标目录执行 `rm -rf`/清空操作。
- **不要重写已发布历史**：已推送仓库不要 `push --force`；迁移优先用 `git clone` 保留历史与 `origin`，仅源目录无 `.git` 时新建基线。
- **换行符**：仓库放 `.gitattributes`（`eol=lf`）并设本地 `core.autocrlf=false`，防止 Windows 检出变 CRLF 导致生成文件 diff 或校验差异。
- **路径含中文**：Windows Git Bash 下输出重定向/zip/Chrome 截图可能受中文路径影响，必要时用 ASCII 临时目录做探测；提交信息中的中文在日志里可能以八进制转义显示，属正常。
- **不提交密钥**：`.env`、token、`ghp_*` 不入库；远程认证用本机 credential helper 或 `gh auth login`，不要把凭据写进 URL。
- **归档只追加**：新增日期、修订同日内容不要删除旧日期目录；同日修订必须走 `history/revNN-<hash>` 迁移。
- **生成物与源分离**：`docs/` 是生成产物，改内容请改 `content/`、`data/`、`site_src/` 或脚本再重建，不手改 `docs/`。访问统计板块与明细弹层由 `build_site.py` 注入，次数与明细由前端脚本按同一份日志实时计算，不写进 `docs/` 的静态数字里，也不参与历史归档快照。
- **外链访问日志**：累计次数与明细依赖 TextDB 公共文本库（`assets/site.js` 读取 `GET https://textdb.online/<key>`、写入 `POST https://textdb.online/update/?key=<key>`，无 Cookie、无密钥；每次浏览先用公共 IP 回显服务取公网 IP，再追加记录）；更换服务或存储键只改 `build_site.py` 的 `VISIT_API` / `VISIT_STORE` 与 `site_src/site.js` 默认常量并重跑构建。该服务无鉴权且 30 天无访问自动清理，属公开日志，告知用户不要把敏感信息写入日志。
- **定时/自动流程**：`run_daily_update.py` 负责抓取→写稿→出刊，不负责 git 推送；每日发布按 `run_daily_update.py --date <date>` → `build_site.py` → `check_site.py` → `git add/commit/push` 顺序执行。
- **权限**：Actions 部署需要仓库 Pages 权限（`pages: write`、`id-token: write`）与 `github-pages` 环境；第一次部署可能需在仓库确认环境。

## 9. 本项目（每日要闻）快速命令

```bash
cd "D:/workspace/VsCodeWorkspace/开源项目/meiri-yaowen-pages"
D:/miniconda/python.exe build_site.py
D:/miniconda/python.exe .workbuddy/skills/github-pages-release/scripts/check_site.py --project . --site docs --require-git
# 推送（填入你的仓库地址后）
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```
