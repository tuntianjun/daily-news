# 每日要闻 · GitHub Pages 静态站点

把《每日要闻》做成可直接部署到 GitHub Pages 的静态站点：首页展示最新一期完整内容；每一期按日期独立归档（页面 + 稿件 JSON + 抓取快照 JSON + Markdown 全文 + 元数据），历史期互不覆盖；归档页支持按月份、具体日期、关键词筛选与排序查看历史记录。

站点全部是静态文件，不需要数据库、后端或构建依赖（生成器只用 Python 标准库）。

## 目录结构

```
site_src/                     静态资源源文件（构建时复制到 docs/）
  site.css                    站点导航条 + 归档页样式（沿用正文页纸色/字体）
  site.js                     正文页日期切换
  archive.js                  归档页筛选/排序（纯前端，无依赖）
  favicon.svg  robots.txt
build_site.py                 站点生成器：扫描全部日期 → 输出 docs/
docs/                         生成产物，直接作为 GitHub Pages 发布目录
  index.html                  最新一期完整页面（带站点导航条与日期下拉）
  archive.html                往期归档：月份 / 具体日期 / 关键词筛选 + 排序
  issues/<date>.html          每期独立页面（历史版本不会互相覆盖）
  md/<date>.md                每期 Markdown 全文
  data/<date>/issue.json      该期稿件快照
  data/<date>/raw.json        该期原始抓取快照（热搜/Trending/政府网/财政部/HN/RSS）
  data/<date>/meta.json       快照元数据（哈希、版本、统计、文件清单、历史版本）
  data/<date>/history/…       同一日期内容修订前的旧快照（若有修订）
  assets/archive.json         机器可读的归档索引（供外部程序/页面读取）
  .nojekyll                   告诉 GitHub Pages 不要用 Jekyll 处理
content/issue_<date>.json     每日稿件（写作源文件）
data/raw_<date>.json          每日抓取素材（抓取源文件）
.github/workflows/pages.yml   GitHub Actions 部署工作流（方案 B，可选）
```

`docs/` 是生成目录，**不要手工修改**；要改内容请改 `content/`、`data/`、`site_src/` 或脚本后重新生成。

## 本地生成与预览

```bash
# 1) 重新生成站点（读取 content/、data/ 与 docs/ 内已有快照，输出到 docs/）
python build_site.py            # 可用 --out <目录> 指定输出目录

# 2) 本地预览（http://127.0.0.1:8000/）
python -m http.server 8000 --directory docs
```

要求 Python 3.9+（标准库即可，无需 `pip install`）。Windows 下本机可使用 `D:/miniconda/python.exe`。

> 直接双击 `docs/index.html`（file://）也能看正文，但浏览器可能限制归档页的地址栏参数同步；预览请用 `http.server`。

> 当前仓库已部署：<https://tuntianjun.github.io/daily-news/>（方案 B，推送到 `main` 自动构建部署）。

## 发布到 GitHub Pages

先把仓库推到 GitHub（默认分支 `main`；若是 `master` 也可，工作流已同时监听）：

```bash
git init
git add .
git commit -m "Publish 每日要闻 static site"
git branch -M main
git remote add origin https://github.com/<用户名>/<仓库名>.git
git push -u origin main
```

然后二选一：

### 方案 A：分支 + `/docs` 目录（最简单，无需 Actions）

1. 仓库 **Settings → Pages → Build and deployment**。
2. **Source** 选 `Deploy from a branch`。
3. **Branch** 选 `main`、目录选 `/docs`，点 **Save**。
4. 等 1–2 分钟，访问 `https://<用户名>.github.io/<仓库名>/`。

以后每次本地重新 `python build_site.py` 后，提交并推送 `docs/` 即可自动更新。选此方案时建议删除（或不再启用）`.github/workflows/pages.yml`，避免工作流按“GitHub Actions 来源”去部署而报错。

### 方案 B：GitHub Actions 自动构建并部署

1. 仓库 **Settings → Pages → Build and deployment → Source** 选 `GitHub Actions`。
2. 推送 `main` 即可触发 `.github/workflows/pages.yml`：检出代码 → `python build_site.py --out docs` → 上传 `docs/` → 部署；也可在 **Actions** 页手动 `Run workflow`。
3. 部署完成后在 Actions 的 `deploy` 作业里可看到页面地址，通常为 `https://<用户名>.github.io/<仓库名>/`。

两种方案只能选一种（Pages 的 Source 互斥）。站点所有链接均为相对路径，放在 `https://<用户名>.github.io/<仓库名>/` 这种子路径下可以正常访问。

## 每日更新流程（归档不覆盖）

```bash
# ① 抓取当天素材 → data/raw_<date>.json
python fetch_daily.py --date 2026-12-25

# ② 写稿（人工或由助手按 WRITING_GUIDE.md 完成）→ content/issue_2026-12-25.json

# ③ 出刊 + 校验（沿用原流程，按日期分文件）
python run_daily_update.py --date 2026-12-25

# ④ 归档进静态站点（重建全部日期的页面与索引）
python build_site.py

# ⑤ 提交并推送（方案 A 由 docs/ 直接发布；方案 B 推送后 Actions 重新生成并部署）
git add docs content data site_src build_site.py
git commit -m "Add issue 2026-12-25"
git push
```

`build_site.py` 每次都扫描所有日期，不会删除或覆盖其他日期：

- **按日期隔离**：每期一个 `issues/<date>.html`、`data/<date>/`，新增日期只追加，不改动旧日期。
- **同日期修订保护**：同一日期稿件或抓取快照发生变化时，先把它旧版 `issue.json / raw.json / meta.json` 复制到 `data/<date>/history/revNN-<哈希前 8 位>/`，再写入新版本；`meta.json` 的 `revision` 递增并记录 `history`，归档页会显示“历史第 N 版 JSON”入口。
- **自包含归档**：即使 `content/`、`data/` 里的源文件被清理，只要 `docs/data/<date>/issue.json` 还在，`build_site.py` 仍能用快照重新生成该期页面并保留在归档里。
- **缺稿不覆盖**：某天没有写稿时，不会生成该天空页面，也不会动已有历史期。

## 归档页筛选说明

- **月份**：下拉选择某年某月（显示期数），只看该月。
- **具体日期**：日期选择器（带已有日期提示），只看某一天；选定后与月份冲突会自动放宽月份。
- **关键词**：匹配日期、期号、板块名、全部标题（含简讯/观察标题）、热搜词、Trending 仓库名，多词用空格分隔按“且”匹配。
- **排序**：最新在前 / 最早在前。
- **重置筛选**：清空全部条件。
- 筛选条件会写入地址栏查询参数（`?month=&date=&q=&sort=`），可直接分享筛选结果；无 JavaScript 时仍可按日期倒序浏览全部期数。
- 每期条目下“查看本期全部标题与数据”会展开全部标题、热搜 10 条、Trending 9 仓和抓取快照摘要（含抓取缺口），不截断内容。

## 关键数据与快照字段

- `data/<date>/issue.json`：当日稿件全文（板块卡片、简讯、观察、术语表）。
- `data/<date>/raw.json`：当日原始抓取（`hot` 10 条、`trending` 9 仓、`trending_mode`、`gov`、`mof`、`hn`、`rss`、`errors`）。
- `data/<date>/meta.json`：`generated_at`（出刊时间）、`archived_at`、`revision`、`snapshot` 哈希与字节数、`stats` 统计、`sources` 来源清单、`raw` 抓取概要、`files` / `sizes`、`history`。
- `assets/archive.json`：全部期数的索引（`latest`、`count`、`dates`、每期 `stats`、`sections` 标题、`hot`、`trending`、`raw`、`history` 等），可用于外部页面或脚本读取。

## 常见问题

- **Pages 404**：确认仓库是 Public（私有仓库需 Pro 才能用 Pages）；方案 A 确认目录选的是 `/docs`；部署后等 1–2 分钟并强制刷新。
- **样式/脚本 404**：`docs/assets/`、`docs/favicon.svg` 是否一起提交；不要单独移动 `docs/issues/` 里的文件。
- **归档页筛选无反应**：确认 `docs/assets/archive.js` 已上传且未被浏览器拦截；`file://` 下部分浏览器限制脚本，请用 `http.server` 或部署后访问。
- **修改站点外观**：改 `site_src/site.css` 后重新 `python build_site.py`，不要只改 `docs/`。
- **正文页样式**：来自 `build_daily.py` / `build_auto.py`，站点只在其上叠加 `.sbar` 导航条，正文版式未改动。
