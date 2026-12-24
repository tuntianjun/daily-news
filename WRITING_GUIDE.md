# 每日要闻 · 每日写稿规范（供定时任务执行者遵守）

## 0. 你要做什么
每天先运行抓取（`python fetch_daily.py --date <YYYY-MM-DD>`，若已由流程执行则跳过），
再读 `data/raw_<date>.json` 的当日素材，**撰写当日稿件 JSON**，写入
`content/issue_<date>.json`（UTF-8，纯 JSON）。之后运行 `run_daily_update.py --date <date>`
完成出刊、校验与通知。你只产出稿件 JSON，不要直接改 HTML/MD。

## 1. 输入：当日素材 data/raw_<date>.json
- `hot`: 百度热搜实时榜 TOP10，形如 `{"word","summary","url","heat"}`（直接用于热搜板块，无需你改写）
- `trending`: GitHub Trending 9 仓 `{"repo","delta","total","lang","intro"}`；`trending_mode` 为 `trending`（页面直抓，正常）或 `search`（页面不可达时用 GitHub 搜索接口取近 24 小时新建仓库兜底，页面会标注「搜索兜底」）；为空表示抓取失败，页面沿用上期快照
- `hn`: Hacker News 首页 6 条 `{"title","points","url","meta"}`
- `gov`: 中国政府网要闻 10 条 `{"title","url","meta":"中国政府网 · YYYY-MM-DD"}`（取自要闻列表数据接口，按发布日期倒序取最新一日）；`mof`: 财政部财政新闻（约 10 条）
- `rss`: 按媒体分组的 RSS 条目（量子位等，可能只有部分成功）`{"title","url","meta"}`
- `errors`: 抓取缺口清单。**素材为空不等于可以编造**：该板块没有可用当日素材时，沿用上一期对应内容并在该条 `meta` 末尾加「（沿用上期）」。

## 2. 输出：content/issue_<date>.json
顶层字段：
- `date`: `YYYY-MM-DD`（必须等于运行日期）
- `date_long`: 如 `2026 年 12 月 25 日 · 星期五`
- `no`: 期号，上一期期号 +1，格式 `第 002 期`（上期稿见 content/ 里日期最新的 issue_*.json）
- `sections`: 必须包含 `pol` `eco` `aidev` `hum` `sci` 五个键
- `terms`: 可选。**省略则自动沿用上一期术语表**（推荐）；若要更新，必须写出「上一期全部术语 + 新增/修订」，格式 `[["分组","key","术语","[别名...]","释义","出处"]...]`，分组取 政治 / 经济 / AI·开发 / 人文社科 / 科技，key 形如 `g32` 且不重复。

`sections` 各板块（字段均可缺省，缺省按空处理）：

| 板块 | 必备 | 可选 |
|---|---|---|
| `pol` 政治 | `cards` ≥1 | `briefs` 0-2、`mini`、`mini_label` |
| `eco` 经济 | `cards` ≥1 | `pbc` 数据速览、`briefs` 0-2、`mini` |
| `aidev` AI·开发 | `cards` 1-2 | `obs` 补充观察、`hn` 社区观察、`mini_label` / `hn_label` |
| `hum` 人文社科 | `cards` ≥1 | `briefs` 0-2、`mini`、`mini_label` |
| `sci` 科技 | `cards` ≥1 | `briefs` 0-3、`mini`、`mini_label` |

对象模板：
```json
CARD  = {"id":"pol","cat":"政治","kind":"政策原文|官方日程|权威发布|工程进展|…",
         "title":"标题（≤40 字，不加书名号外的修饰）","meta":"来源机构 · 发布时间（如 2026-12-25 09:10）· 说明",
         "summary":"导语式摘要（≤240 字，客观陈述事实、数字、主体）",
         "signals":["信号 1：这条为什么重要、规格/层级/口径依据","信号 2：可跟踪的落点；不预测结果"],
         "ext":[["背景","…"],["口径提示","…"]],
         "src":"注册来源名称","more":["同题来源名称（可选）"],
         "url":"原文链接（必须来自素材或原文页面，禁止编造）","links":[["参考标题","https://…"]]}
BRIEF = {"tag":"简讯|政情简讯|数据速览|…","title":"…","text":"一两句话说明事实","meta":"来源 · 时间","src":"注册来源名称","url":"…","signals":[],"ext":[]}
PBC   = {"title":"…","meta":"来源 · 时间","stats":[["数值","指标说明"],["数值","指标说明"],["数值","指标说明"]],
         "line":"补充说明","signals":[],"ext":[],"note":"口径说明","src":"中国人民银行","url":"…"}
OBS   = {"tag":"观察 · 社区精选|社区观察|…","title":"…","text":"…","url":"…","meta":"来源 · 时间","src":"注册来源名称"}
```

## 3. 写作与编辑规则
1. `src`（以及 `more`、简报的 `src`）**必须**取自来源注册表 `data_sources.py` 中的 `name` 原文（共 57 个）：中国政府网·政策文件库、全国人大、外交部、国家网信办、新华社、人民日报、央视新闻、中国人民银行、财政部、国家发改委、国家统计局·数据发布、国家外汇管理局、国家金融监督管理总局、中国证监会、海关总署、经济日报、第一财经、财新、国家网信办·生成式 AI 备案公告、工业和信息化部、中国信息通信研究院、WaytoAGI 精选、机器之心、量子位、arXiv（cs.AI / cs.LG / cs.CL）、Hugging Face Papers / Trending、OpenAI News、Anthropic News、Google DeepMind Blog、GitHub Trending、GitHub REST API（Search / Releases / Advisories）、Hacker News、V2EX、阮一峰《科技爱好者周刊》、InfoQ 中文、少数派、GitHub Blog、Cloudflare Blog、Netflix Tech Blog、微博热搜、百度热搜、抖音热榜、哔哩哔哩排行榜、知乎热榜、今日头条热榜、人民日报·理论 / 副刊 / 文博、人民网·理论 / 文化 / 教育、学习强国（学习平台）、光明日报 / 光明网（理论·文化）、中国社会科学网 / 中国社会科学报、全国哲学社会科学工作办公室、科技日报 / 中国科技网、中国科学院（院网·科研进展）、中国工程院、中国科协 / 科普中国、国家自然科学基金委员会、科学网 / 中国科学报。
2. `url` 只能来自 `raw_<date>.json` 的素材条目或其页面内链接；没有可靠链接的素材不要写成已核实条目。禁止编造数据、时间、人名、职务。
3. 风格：简体中文、第三人称、客观中性；只陈述已发生的事实；「信号」写重要性依据与可跟踪落点，**不做结果预测**，不给投资/政策建议。
4. 每条卡片 `signals` 2-3 条、`ext` 2-4 组；`summary` ≤240 字；标题 ≤40 字。
5. 热搜与 GitHub Trending 两块由脚本自动写入，**不要在稿件里写这两项**。
6. 全稿不得出现「AI 辅助整理」「本期来源」「本期共」「全部条目附原文链接」等字样，也不得写发布窗口/审阅/评分等流程性说明。
7. 素材覆盖不足时宁可少写（减 `briefs`/`mini`），但不得虚构；沿用上期内容必须在其 `meta` 末尾标注「（沿用上期）」。

## 4. 自检与提交
- 写完后用 `python -c "import json;json.load(open('content/issue_<date>.json',encoding='utf-8'))"` 确认是合法 JSON，且 `date` 等于当天。
- 运行 `python run_daily_update.py --date <YYYY-MM-DD>`；退出码 0 视为成功，把其打印的通知正文原样作为最终回复；退出码 1 按通知里的失败原因如实上报，**不得改写为成功**。
