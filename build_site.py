# -*- coding: utf-8 -*-
"""每日要闻 · GitHub Pages 静态站点生成器（v1）。

读取 content/issue_<date>.json（不存在时读取 docs/data/<date>/issue.json 快照）与
data/raw_<date>.json（不存在时读取 docs/data/<date>/raw.json 快照），为每个日期生成：

  docs/issues/<date>.html    完整的一期页面（沿用原版式，顶部加站点导航与日期切换，目录模块下方为访问统计）
  docs/index.html            最新一期（根路径版本，内容与 issues/<最新>.html 一致）
  docs/archive.html          往期归档：按月份 / 具体日期 / 关键词筛选，支持排序
  docs/md/<date>.md          该期 Markdown 全文
  docs/data/<date>/issue.json|raw.json|meta.json   按日期归档的内容与抓取快照
  docs/data/<date>/history/  同一日期内容修订前的旧快照（不覆盖历史）
  docs/assets/site.css|site.js|archive.js|archive.json
  docs/favicon.svg|robots.txt|.nojekyll

历史日期互不覆盖：每个日期独立目录与页面；同一日期内容发生变化时，旧快照先移入
data/<date>/history/revNN-<hash8>/ 再写入新版本，并在 meta.json 记录 revision 与 history。

用法：python build_site.py [--out docs]
"""
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import build_auto as B  # 复用版式渲染与数据规范化
import build_daily as T  # 版式模板（CSS / JS / 组件函数）

E = html.escape
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
SEC_ORDER = [("pol", "政治"), ("eco", "经济"), ("aidev", "AI·开发"), ("hum", "人文社科"), ("sci", "科技")]

# 访问统计：目录模块（</nav> 之后、</aside> 之前）下方的独立小板块 + 页面末尾的明细弹层。
# 累计次数与明细同源：TextDB 公共文本库中的单份 JSON 日志，每条记录含 IP 与秒级时间戳；
# 写入与读取逻辑在 site_src/site.js，更换存储键或服务需同步改这里与 site.js 的默认常量。
VISIT_API = "https://textdb.online"
VISIT_STORE = "myw_visits_7K3mX9q2V4nT6zP8wR1s"  # TextDB key：6-60 位，仅字母数字 - _
VISIT_BOX_HTML = (
    '<section class="visit-box" id="visit-box" aria-label="访问统计">\n'
    f'    <button type="button" class="visit-toggle" data-visit-toggle data-visit-store="{VISIT_STORE}" '
    f'data-visit-api="{VISIT_API}" aria-controls="visit-pop" aria-expanded="false" '
    'title="点击查看详细访问记录">\n'
    '      <span class="v-left"><span class="v-k">累计访问</span>'
    '<span class="v-line"><b class="v-n" data-visit-count>—</b><span class="v-u">次</span></span></span>\n'
    '      <span class="v-more">访问明细<span aria-hidden="true"> ›</span></span>\n'
    '    </button>\n'
    '  </section>'
)
VISIT_DIALOG_HTML = (
    '<div class="visit-pop" id="visit-pop" role="dialog" aria-modal="true" '
    'aria-labelledby="visit-pop-title" hidden>\n'
    '  <div class="vp-backdrop" data-visit-close></div>\n'
    '  <div class="vp-box" role="document">\n'
    '    <button type="button" class="vp-close" data-visit-close aria-label="关闭访问记录">×</button>\n'
    '    <div class="vp-kicker">VISIT LOG</div>\n'
    '    <h2 class="vp-title" id="visit-pop-title">详细访问记录</h2>\n'
    '    <p class="vp-sub">累计访问 <b data-visit-total>—</b> 次 · 明细共 '
    '<b data-visit-record-count>0</b> 条，与累计次数逐条对应（每次页面浏览记 1 条，'
    '含公网 IP 与访问时间，时间按北京时间精确到秒）。</p>\n'
    '    <p class="vp-status" data-visit-status role="status" aria-live="polite"></p>\n'
    '    <div class="vp-table-wrap">\n'
    '      <table class="vp-table">\n'
    '        <thead><tr><th scope="col">#</th><th scope="col">IP 地址</th>'
    '<th scope="col">访问时间（北京时间）</th><th scope="col">页面</th></tr></thead>\n'
    '        <tbody data-visit-rows></tbody>\n'
    '      </table>\n'
    '    </div>\n'
    '    <div class="vp-empty" data-visit-empty hidden>暂无访问记录</div>\n'
    '    <p class="vp-foot">每次打开首页或任一期页面计 1 次，最新访问排在最前；'
    'IP 由浏览器向公共 IP 回显服务查询后，与访问时间一并写入公开访问日志。</p>\n'
    '  </div>\n'
    '</div>'
)


# ---------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------
def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def load_json(path, default=None):
    if not os.path.isfile(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_text(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_bytes(path, data):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def sha(data):
    b = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(b).hexdigest()


def valid_date(s):
    if not DATE_RE.match(s or ""):
        return False
    try:
        datetime.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def weekday_of(date):
    return WEEKDAYS[datetime.date.fromisoformat(date).weekday()]


def discover_dates(root, out):
    """收集所有出现过的日期：content/ 稿件、data/ 抓取、docs 内既有归档快照。"""
    dates = set()
    for sub, pre, post in (("content", "issue_", ".json"), ("data", "raw_", ".json")):
        d = os.path.join(root, sub)
        if os.path.isdir(d):
            for n in os.listdir(d):
                if n.startswith(pre) and n.endswith(post):
                    ds = n[len(pre):-len(post)]
                    if valid_date(ds):
                        dates.add(ds)
    snap_root = os.path.join(out, "data")
    if os.path.isdir(snap_root):
        for n in os.listdir(snap_root):
            if valid_date(n) and os.path.isfile(os.path.join(snap_root, n, "issue.json")):
                dates.add(n)
    return sorted(dates)


def normalize_issue(issue, date):
    """深拷贝并规范化板块结构，供渲染器使用（不改动原始快照）。"""
    issue = json.loads(json.dumps(issue, ensure_ascii=False))
    secs = issue.get("sections") or {}
    missing = [k for k, _ in SEC_ORDER if k not in secs]
    if missing:
        raise ValueError(f"{date} 稿件缺少板块：{', '.join(missing)}")
    for k, _ in SEC_ORDER:
        s = secs[k]
        s["cards"] = [B.norm_card(c) for c in s.get("cards", [])]
        s["briefs"] = [B.norm_brief(b) for b in s.get("briefs", [])]
        s["mini"] = [B.norm_obs(o) for o in s.get("mini", [])]
        s["obs"] = [B.norm_obs(o) for o in s.get("obs", [])]
        s["hn"] = [B.norm_obs(o) for o in s.get("hn", [])]
        if s.get("pbc"):
            s["pbc"] = B.norm_pbc(s["pbc"])
        s["cards"] = s["cards"]
    issue.setdefault("no", "")
    issue.setdefault("date_long", date)
    issue["date"] = date
    return issue


def raw_summary(raw):
    if not raw:
        return None
    rss = raw.get("rss") or {}
    if isinstance(rss, dict):
        rss_n = sum(len(v) for v in rss.values())
        feeds = sorted(rss.keys())
    else:
        rss_n = len(rss)
        feeds = []
    mode = raw.get("trending_mode") or ""
    return {
        "fetched_at": raw.get("fetched_at") or "",
        "hot": len(raw.get("hot") or []),
        "trending": len(raw.get("trending") or []),
        "trending_mode": mode,
        "trending_note": raw.get("trending_note") or "",
        "hn": len(raw.get("hn") or []),
        "gov": len(raw.get("gov") or []),
        "mof": len(raw.get("mof") or []),
        "rss": rss_n,
        "rss_feeds": feeds,
        "errors": raw.get("errors") or [],
    }


def trend_mode_label(r):
    mode = r.get("trending_mode") or ""
    if mode == "search":
        return "搜索接口兜底"
    if mode == "trending":
        return "页面直抓"
    return "未标注"


# ---------------------------------------------------------------------
# 页面外壳：站点导航条
# ---------------------------------------------------------------------
def _sbar_html(prefix, date, opts, has_raw, is_index):
    links = []
    cur = ' class="cur"' if is_index else ""
    links.append(f'<a href="{prefix}index.html"{cur}>最新一期</a>')
    links.append(f'<a href="{prefix}archive.html">往期归档</a>')
    links.append(f'<a href="{prefix}data/{date}/issue.json">本期 JSON</a>')
    if has_raw:
        links.append(f'<a href="{prefix}data/{date}/raw.json">抓取快照</a>')
    links.append(f'<a href="{prefix}md/{date}.md">Markdown</a>')
    options = "".join(
        f'<option value="{d}"{" selected" if d == date else ""}>{E(label)}</option>'
        for d, label in opts
    )
    return (
        '<div class="sbar" role="region" aria-label="站点导航与往期归档">\n'
        '  <div class="sbar-in">\n'
        f'    <a class="sbar-brand" href="{prefix}index.html"><span class="sbar-mark" aria-hidden="true">闻</span>'
        '<span>每日要闻</span><em>往期归档</em></a>\n'
        f'    <nav class="sbar-links" aria-label="站点链接">{"".join(links)}</nav>\n'
        f'    <label class="sbar-pick"><span>切换日期</span>'
        f'<select id="sbar-date" data-base="{prefix}issues/" aria-label="切换到其他日期的一期">{options}</select></label>\n'
        '  </div>\n'
        '</div>'
    )


def inject_chrome(html_text, prefix, date, opts, has_raw, is_index=False):
    """把站点样式、脚本与导航条注入到 build_auto 生成的完整页面中。"""
    desc = f"每日要闻 {date}：政治、经济、AI·开发、人文社科、科技与热搜 TOP10，含数据快照与往期归档。"
    head_bits = (
        f'<meta name="description" content="{E(desc)}">\n'
        '<meta name="theme-color" content="#16212b">\n'
        f'<link rel="icon" type="image/svg+xml" href="{prefix}favicon.svg">\n'
        f'<link rel="stylesheet" href="{prefix}assets/site.css">\n'
        f'<script defer src="{prefix}assets/site.js"></script>\n'
    )
    if "</head>" not in html_text:
        raise ValueError("模板缺少 </head>")
    html_text = html_text.replace("</head>", head_bits + "</head>", 1)
    if "<body>" not in html_text:
        raise ValueError("模板缺少 <body>")
    html_text = html_text.replace("<body>", "<body>\n" + _sbar_html(prefix, date, opts, has_raw, is_index), 1)
    # 访问统计：独立小板块紧跟在目录列表（</nav>）之后，仍属于目录模块；不进入 <ol class="toc"> 列表
    if "</ol></nav>" not in html_text:
        raise ValueError("模板缺少目录结束标记 </ol></nav>")
    html_text = html_text.replace("</ol></nav>", "</ol></nav>\n  " + VISIT_BOX_HTML, 1)
    # 访问明细弹层：放在页面末尾，避免被目录栏的滚动容器裁切
    if "</body>" not in html_text:
        raise ValueError("模板缺少 </body>")
    html_text = html_text.replace("</body>", VISIT_DIALOG_HTML + "\n</body>", 1)
    return html_text


# ---------------------------------------------------------------------
# 往期归档页
# ---------------------------------------------------------------------
def _archive_sbar():
    return (
        '<div class="sbar" role="region" aria-label="站点导航">\n'
        '  <div class="sbar-in">\n'
        '    <a class="sbar-brand" href="index.html"><span class="sbar-mark" aria-hidden="true">闻</span>'
        '<span>每日要闻</span><em>往期归档</em></a>\n'
        '    <nav class="sbar-links" aria-label="站点链接">'
        '<a href="index.html">最新一期</a>'
        '<a class="cur" href="archive.html" aria-current="page">往期归档</a>'
        '<a href="assets/archive.json">数据索引</a></nav>\n'
        '  </div>\n'
        '</div>'
    )


def _arch_item(e, idx):
    s = e["stats"]
    date = e["date"]
    y, m, d = date.split("-")
    url = e["url"]

    leads = []
    for sec in e["sections"]:
        if not sec["leads"]:
            continue
        links = "；".join(f'<a href="{url}#{sec["key"]}">{E(t)}</a>' for t in sec["leads"])
        leads.append(
            f'<li><span class="arch-cat cat-{sec["key"]}">{E(sec["name"])}</span>'
            f'<span class="arch-lead">{links}</span></li>'
        )
    if not leads:
        leads.append('<li><span class="arch-cat">要闻</span><span class="arch-lead">本期暂无条目</span></li>')

    groups = []
    n_titles = 0
    for sec in e["sections"]:
        if not sec["items"]:
            continue
        n_titles += len(sec["items"])
        lis = "".join(
            f'<li><span class="k">{E(it["kind"])}</span>{E(it["title"])}</li>' for it in sec["items"]
        )
        groups.append(f'<div><h3>{E(sec["name"])} · {len(sec["items"])} 条</h3><ul>{lis}</ul></div>')
    if e.get("hot"):
        lis = "".join(f"<li>{E(w)}</li>" for w in e["hot"])
        groups.append(f'<div><h3>热搜 · {len(e["hot"])} 条</h3><ol>{lis}</ol></div>')
    if e.get("trending"):
        lis = "".join(
            f'<li>{E(t["repo"])}（{E(t["delta"])} · 总星 {E(t["total"])} · {E(t["lang"])}）</li>'
            for t in e["trending"]
        )
        groups.append(f'<div><h3>GitHub Trending · {len(e["trending"])} 仓</h3><ol>{lis}</ol></div>')
    r = e.get("raw")
    if r:
        rg = [f'<li>抓取时间：{E(r["fetched_at"].replace("T", " "))}</li>',
              f'<li>热搜 {r["hot"]} · Trending {r["trending"]}（{E(trend_mode_label(r))}）· '
              f'政府网 {r["gov"]} · 财政部 {r["mof"]} · Hacker News {r["hn"]} · RSS {r["rss"]}</li>']
        if r.get("errors"):
            rg.append('<li>抓取缺口：' + "；".join(E(x) for x in r["errors"]) + "</li>")
        else:
            rg.append('<li>抓取缺口：无</li>')
        groups.append('<div><h3>抓取快照</h3><ul>' + "".join(rg) + "</ul></div>")

    details = (
        '<details class="arch-more"><summary>查看本期全部标题与数据'
        f'（{n_titles} 条要闻标题 · 热搜 {s["hot"]} · Trending {s["trending"]}）</summary>'
        f'<div class="arch-all">{"".join(groups)}</div></details>'
    )

    meta_bits = [
        f"卡片 {s['cards']}", f"简讯 {s['briefs']}", f"观察 {s['obs']}", f"术语 {s['terms']}",
        f"热搜 {s['hot']}", f"Trending {s['trending']}", f"来源 {s['sources']}",
    ]
    if r:
        meta_bits.append("抓取快照 " + r["fetched_at"].replace("T", " "))
    if e.get("revision", 1) > 1:
        meta_bits.append(f"第 {e['revision']} 版")

    acts = [
        f'<a class="a-btn a-btn-primary" href="{url}">阅读本期</a>',
        f'<a class="a-btn" href="{e["issue_json"]}">稿件 JSON</a>',
    ]
    if e.get("raw_json"):
        acts.append(f'<a class="a-btn" href="{e["raw_json"]}">抓取快照 JSON</a>')
    acts.append(f'<a class="a-btn" href="{e["md"]}">Markdown</a>')
    for h in reversed(e.get("history") or []):
        acts.append(f'<a class="a-btn" href="data/{date}/{h["path"]}issue.json">历史第 {h["revision"]} 版 JSON</a>')

    search = E(e.get("search") or "")
    return (
        f'<li class="arch-item" data-date="{date}" data-month="{e["month"]}" data-index="{idx}" '
        f'data-search="{search}">\n'
        '  <article class="arch-card">\n'
        '    <header class="arch-when">\n'
        f'      <div class="arch-day" aria-hidden="true">{int(d)}</div>\n'
        f'      <div class="arch-ym"><b>{y}-{m}</b><span>{E(e["weekday"])}</span></div>\n'
        f'      <span class="arch-no">{E(e["issue_no"])}</span>\n'
        '    </header>\n'
        '    <div class="arch-body">\n'
        f'      <h2 class="arch-title"><a href="{url}">{y} 年 {int(m)} 月 {int(d)} 日 · {E(e["issue_no"])}</a></h2>\n'
        f'      <ul class="arch-heads">{"".join(leads)}</ul>\n'
        f'      {details}\n'
        f'      <p class="arch-meta">{" · ".join(meta_bits)}</p>\n'
        f'      <div class="arch-actions">{"".join(acts)}</div>\n'
        '    </div>\n'
        '  </article>\n'
        '</li>'
    )


def archive_html(entries, generated_at):
    """entries 按日期倒序（最新在前）。"""
    n = len(entries)
    dates = [e["date"] for e in entries]
    newest, oldest = dates[0], dates[-1]
    raw_count = sum(1 for e in entries if e.get("raw"))
    total_items = sum(
        e["stats"]["cards"] + e["stats"]["briefs"] + e["stats"]["obs"] + e["stats"].get("pbc", 0)
        for e in entries
    )
    total_terms = sum(e["stats"]["terms"] for e in entries)

    months = {}
    for e in entries:
        months[e["month"]] = months.get(e["month"], 0) + 1
    month_opts = "".join(
        f'<option value="{m}">{m[:4]} 年 {int(m[5:7])} 月（{c} 期）</option>'
        for m, c in sorted(months.items(), reverse=True)
    )
    date_opts = "".join(f'<option value="{d}"></option>' for d in sorted(dates))

    if n == 1:
        range_cell = f'<dd class="sm">{E(newest)}</dd>'
    else:
        range_cell = f'<dd class="sm">{E(oldest)} 至 {E(newest)}</dd>'

    chron = {e["date"]: i for i, e in enumerate(sorted(entries, key=lambda x: x["date"]))}
    items_html = "\n".join(_arch_item(e, chron[e["date"]]) for e in entries)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>往期归档 · 每日要闻</title>
<meta name="description" content="《每日要闻》往期归档：按日期留存每日要闻与抓取数据快照，支持按月份、具体日期与关键词筛选查看历史期，历史记录不覆盖。">
<meta name="theme-color" content="#16212b">
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="stylesheet" href="assets/site.css">
</head>
<body class="arch">
{_archive_sbar()}
<main class="a-main" id="top">
  <section class="a-hero">
    <p class="a-kicker">每日要闻 · 静态存档</p>
    <h1>往期归档</h1>
    <p class="a-lead">按日期留存每日内容与抓取数据快照：每期一个独立页面，并附稿件 JSON、原始抓取快照与 Markdown 全文；新一期不会覆盖历史期，同一日期内容修订时旧版也会保留在 history 目录。可按月份、具体日期或关键词筛选查看。</p>
    <dl class="a-stats">
      <div class="a-stat"><dt>收录期数</dt><dd>{n}<small>期</small></dd></div>
      <div class="a-stat"><dt>日期范围</dt>{range_cell}</div>
      <div class="a-stat"><dt>要闻条目</dt><dd>{total_items}<small>条</small></dd></div>
      <div class="a-stat"><dt>术语释义</dt><dd>{total_terms}<small>条</small></dd></div>
      <div class="a-stat"><dt>抓取快照</dt><dd>{raw_count}<small>份</small></dd></div>
    </dl>
  </section>

  <section class="a-filters" aria-label="按日期筛选历史记录">
    <form class="a-filter-form" id="arch-form" role="search" aria-label="按日期或关键词筛选历史期">
      <div class="a-field">
        <label for="f-month">月份</label>
        <select id="f-month"><option value="">全部月份</option>{month_opts}</select>
      </div>
      <div class="a-field">
        <label for="f-date">具体日期</label>
        <input type="date" id="f-date" min="{oldest}" max="{newest}" list="arch-dates" autocomplete="off">
        <datalist id="arch-dates">{date_opts}</datalist>
      </div>
      <div class="a-field a-field-grow">
        <label for="f-q">关键词</label>
        <input type="search" id="f-q" placeholder="搜索标题、板块、期号、热搜或仓库名…" autocomplete="off">
      </div>
      <div class="a-field">
        <label for="f-sort">排序</label>
        <select id="f-sort"><option value="desc">最新在前</option><option value="asc">最早在前</option></select>
      </div>
      <button type="button" class="a-reset" id="f-reset">重置筛选</button>
    </form>
    <p class="a-result" id="arch-result" role="status" aria-live="polite">共 {n} 期（最新在前）</p>
    <noscript><p class="a-noscript">当前浏览器未启用 JavaScript，筛选控件不可用；下方已按日期倒序列出全部 {n} 期，可直接点击查看。</p></noscript>
  </section>

  <ol class="arch-list" id="arch-list">
{items_html}
  </ol>

  <div class="arch-empty" id="arch-empty" hidden>
    <b>没有符合条件的期数</b>
    <p>请调整月份、日期或关键词；也可以重置筛选查看全部 {n} 期。</p>
    <button type="button" class="a-reset" id="f-reset2">重置筛选</button>
  </div>
</main>

<footer class="a-foot">
  <span>每日要闻 · 往期归档 · 共 {n} 期 · 更新于 {E(generated_at)}</span>
  <nav aria-label="页脚链接">
    <a href="index.html">最新一期</a>
    <a href="assets/archive.json">归档数据索引（JSON）</a>
    <a href="#top">回到顶部</a>
  </nav>
</footer>
<script src="assets/archive.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------
def build(root, out):
    root = os.path.abspath(root)
    out = os.path.abspath(out)
    dates = discover_dates(root, out)
    if not dates:
        print("ERROR: 未找到任何 issue_<date>.json、raw_<date>.json 或历史归档快照", file=sys.stderr)
        return 1
    now = now_str()
    bmeta_path = os.path.join(root, "build_meta.json")
    bmeta = load_json(bmeta_path, {}) or {}
    bmeta_mtime = os.path.getmtime(bmeta_path) if os.path.isfile(bmeta_path) else 0
    B.init_sources()
    entries, opts = [], []
    prev_trend, prev_terms = [], None
    seen_dates = []
    last_html = None

    for date in dates:
        src_content = os.path.join(root, "content", f"issue_{date}.json")
        src_snap = os.path.join(out, "data", date, "issue.json")
        iso = load_json(src_content) if os.path.isfile(src_content) else load_json(src_snap)
        if not iso:
            print(f"WARN: {date} 无可用稿件，跳过", file=sys.stderr)
            continue
        opts.append((date, f"{date} · {iso.get('no', '')}".strip(" ·")))

    for date in dates:
        src_content = os.path.join(root, "content", f"issue_{date}.json")
        src_snap = os.path.join(out, "data", date, "issue.json")
        issue_src = src_content if os.path.isfile(src_content) else src_snap
        if not os.path.isfile(issue_src):
            continue
        issue_orig = load_json(issue_src)
        if not issue_orig:
            continue
        try:
            issue_text = json.dumps(issue_orig, ensure_ascii=False, indent=1) + "\n"
            issue_hash = sha(issue_text)

            raw_src = os.path.join(root, "data", f"raw_{date}.json")
            raw_snap = os.path.join(out, "data", date, "raw.json")
            raw_bytes = None
            if os.path.isfile(raw_src):
                with open(raw_src, "rb") as f:
                    raw_bytes = f.read()
            elif os.path.isfile(raw_snap):
                with open(raw_snap, "rb") as f:
                    raw_bytes = f.read()
            raw = None
            if raw_bytes is not None:
                try:
                    raw = json.loads(raw_bytes.decode("utf-8"))
                except Exception as e:
                    print(f"WARN: {date} raw 快照解析失败：{e}", file=sys.stderr)
                    raw = None
            raw_hash = sha(raw_bytes) if raw_bytes is not None else None

            # 术语：稿件未带则沿用上一期（与 WRITING_GUIDE 约定一致），再退回模板默认
            if issue_orig.get("terms"):
                terms_src = "issue"
            elif prev_terms:
                terms_src = "prev"
            else:
                terms_src = "template"
            B.init_terms(issue_orig.get("terms") or prev_terms or T.TERMS)
            issue_live = normalize_issue(issue_orig, date)

            # 生成时间：同内容沿用既有记录；刚跑过 build_auto 则用其时间；否则取当前时间
            prior_meta = load_json(os.path.join(out, "data", date, "meta.json"), {}) or {}
            prior_snap = prior_meta.get("snapshot") if isinstance(prior_meta.get("snapshot"), dict) else {}
            same_content = bool(prior_meta) and prior_snap.get("issue_sha256") == issue_hash \
                and prior_snap.get("raw_sha256") == raw_hash
            newest_src_mtime = max(
                os.path.getmtime(issue_src),
                os.path.getmtime(raw_src) if os.path.isfile(raw_src) else 0,
            )
            fresh_build = bool(
                bmeta.get("date") == date and bmeta.get("generated_at") and bmeta_mtime + 1 >= newest_src_mtime
            )
            if same_content and prior_meta.get("generated_at"):
                gen = prior_meta["generated_at"]
            elif fresh_build:
                gen = bmeta["generated_at"]
            else:
                gen = now
            B.GEN = gen
            # 卡片右下角「抓取于 HH:MM」取 build_daily.GEN_HM：固定为该期出刊时间，保证重复构建结果一致
            T.GEN_HM = gen[11:16] if len(gen) >= 16 else T.GEN_HM

            live = B.build_live(raw, prev_trend or [], date)
            html_raw = B.render_html(issue_live, live, date)
            md_text = B.render_md(issue_live, live, date)
            watch_rows = list(T.WATCH_ROWS)
            trend_rows = list(T.TREND_ROWS)
            used_sources = [u["name"] for u in T.USED_SRC]
            terms_now = list(T.TERMS)

            secs = issue_live["sections"]
            stats = {
                "cards": sum(len(secs[k]["cards"]) for k, _ in SEC_ORDER),
                "briefs": sum(len(secs[k]["briefs"]) for k, _ in SEC_ORDER),
                "obs": sum(len(secs[k]["obs"]) + len(secs[k]["hn"]) + len(secs[k]["mini"]) for k, _ in SEC_ORDER),
                "pbc": sum(1 for k, _ in SEC_ORDER if secs[k].get("pbc")),
                "terms": len(terms_now),
                "hot": len(watch_rows),
                "trending": len(trend_rows),
                "sources": len(used_sources),
                "sections": 6,
            }

            # ---- 归档数据快照（历史保护）----
            data_dir = os.path.join(out, "data", date)
            os.makedirs(data_dir, exist_ok=True)
            prev_issue_file = os.path.join(data_dir, "issue.json")
            prev_raw_file = os.path.join(data_dir, "raw.json")
            changed, old_hash = False, None
            if os.path.isfile(prev_issue_file):
                with open(prev_issue_file, "r", encoding="utf-8") as f:
                    old_hash = sha(f.read())
                old_raw_hash = None
                if os.path.isfile(prev_raw_file):
                    with open(prev_raw_file, "rb") as f:
                        old_raw_hash = sha(f.read())
                changed = (old_hash != issue_hash) or (old_raw_hash != raw_hash)
            history = list(prior_meta.get("history") or [])
            if changed:
                old_rev = int(prior_meta.get("revision") or 1)
                hist_rel = f"history/rev{old_rev:02d}-{(old_hash or '')[:8]}"
                hist_dir = os.path.join(data_dir, hist_rel)
                if not os.path.isdir(hist_dir):
                    os.makedirs(hist_dir, exist_ok=True)
                    for fn in ("issue.json", "raw.json", "meta.json"):
                        fp = os.path.join(data_dir, fn)
                        if os.path.isfile(fp):
                            shutil.copy2(fp, os.path.join(hist_dir, fn))
                if not any(h.get("path") == hist_rel + "/" for h in history):
                    history.append({
                        "revision": old_rev,
                        "issue_sha256": old_hash,
                        "archived_at": prior_meta.get("archived_at", ""),
                        "path": hist_rel + "/",
                    })
                revision = old_rev + 1
                archived_at = now
            elif prior_meta:
                revision = int(prior_meta.get("revision") or 1)
                archived_at = prior_meta.get("archived_at") or now
            else:
                revision = 1
                archived_at = now

            write_text(os.path.join(data_dir, "issue.json"), issue_text)
            if raw_bytes is not None:
                write_bytes(prev_raw_file, raw_bytes)
            has_raw = raw_bytes is not None

            # ---- 页面与 Markdown ----
            issue_html = inject_chrome(html_raw, "../", date, opts, has_raw, is_index=False)
            write_text(os.path.join(out, "issues", f"{date}.html"), issue_html)
            write_text(os.path.join(out, "md", f"{date}.md"), md_text)
            last_html = {"raw": html_raw, "date": date, "has_raw": has_raw}

            rsum = raw_summary(raw)
            meta = {
                "date": date,
                "issue_no": issue_orig.get("no", ""),
                "date_long": issue_orig.get("date_long", ""),
                "weekday": weekday_of(date),
                "generated_at": gen,
                "archived_at": archived_at,
                "revision": revision,
                "snapshot": {
                    "issue_sha256": issue_hash,
                    "raw_sha256": raw_hash,
                    "issue_bytes": len(issue_text.encode("utf-8")),
                    "raw_bytes": len(raw_bytes) if raw_bytes is not None else 0,
                },
                "stats": stats,
                "terms_source": terms_src,
                "sources": used_sources,
                "raw": rsum,
                "files": {
                    "html": f"issues/{date}.html",
                    "md": f"md/{date}.md",
                    "issue": f"data/{date}/issue.json",
                    "raw": f"data/{date}/raw.json" if has_raw else None,
                    "meta": f"data/{date}/meta.json",
                },
                "sizes": {
                    "html_bytes": os.path.getsize(os.path.join(out, "issues", f"{date}.html")),
                    "md_bytes": len(md_text.encode("utf-8")),
                },
                "history": history,
            }
            write_text(os.path.join(data_dir, "meta.json"), json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
            # 历史目录里的 meta.json 保持旧版本信息；当前目录的 meta 已更新
            print(f"  {date}  {issue_orig.get('no', '')}  rev{revision}  cards={stats['cards']} briefs={stats['briefs']} "
                  f"terms={stats['terms']} hot={stats['hot']} trend={stats['trending']}")

            # ---- 归档条目数据 ----
            sec_entries, search_parts = [], [
                date, issue_orig.get("date_long", ""), issue_orig.get("no", ""),
                str(issue_orig.get("no", "")).replace(" ", ""), weekday_of(date),
            ]
            for k, name in SEC_ORDER:
                s = secs[k]
                items = []
                for c in s["cards"]:
                    items.append({"kind": c.get("kind") or "卡片", "type": "card", "title": c.get("title", "")})
                if s.get("pbc"):
                    items.append({"kind": "数据速览", "type": "pbc", "title": s["pbc"].get("title", "")})
                for b in s["briefs"]:
                    items.append({"kind": b.get("tag") or "简讯", "type": "brief", "title": b.get("title", "")})
                for o in s["obs"]:
                    items.append({"kind": o.get("tag") or "观察", "type": "obs", "title": o.get("title", "")})
                for o in s["hn"]:
                    items.append({"kind": o.get("tag") or "观察", "type": "hn", "title": o.get("title", "")})
                for o in s["mini"]:
                    items.append({"kind": o.get("tag") or "观察", "type": "mini", "title": o.get("title", "")})
                leads = [c.get("title", "") for c in s["cards"] if c.get("title")]
                if not leads and items:
                    leads = [items[0]["title"]]
                sec_entries.append({"key": k, "name": name, "leads": leads, "items": items})
                search_parts.append(name)
                for it in items:
                    search_parts.append(it["title"])
                    search_parts.append(it["kind"])
            hot_names = [w for w, _ in watch_rows]
            trend_items = [{"repo": r[0], "delta": r[1], "total": r[2], "lang": r[3]} for r in trend_rows]
            search_parts += hot_names + [t["repo"] for t in trend_items]
            search_text = re.sub(r"\s+", " ", " ".join(search_parts)).strip().lower()

            entries.append({
                "date": date,
                "date_long": issue_orig.get("date_long", ""),
                "weekday": weekday_of(date),
                "issue_no": issue_orig.get("no", ""),
                "month": date[:7], "year": date[:4],
                "url": f"issues/{date}.html",
                "md": f"md/{date}.md",
                "issue_json": f"data/{date}/issue.json",
                "raw_json": f"data/{date}/raw.json" if has_raw else None,
                "meta_json": f"data/{date}/meta.json",
                "revision": revision,
                "generated_at": gen,
                "archived_at": archived_at,
                "stats": stats,
                "sections": sec_entries,
                "hot": hot_names,
                "trending": trend_items,
                "raw": rsum,
                "history": history,
                "search": search_text,
            })
            prev_trend = trend_rows
            prev_terms = terms_now
            seen_dates.append(date)
        except Exception as e:
            print(f"ERROR: 生成 {date} 失败：{type(e).__name__}: {e}", file=sys.stderr)
            return 1

    if not entries:
        print("ERROR: 没有任何可归档的期数", file=sys.stderr)
        return 1

    # 根路径首页 = 最新一期（同样带站点导航条，路径前缀为空）
    if last_html:
        write_text(
            os.path.join(out, "index.html"),
            inject_chrome(last_html["raw"], "", last_html["date"], opts, last_html["has_raw"], is_index=True),
        )

    # ---- 静态资源 ----
    src_assets = os.path.join(root, "site_src")
    os.makedirs(os.path.join(out, "assets"), exist_ok=True)
    for fn in ("site.css", "site.js", "archive.js"):
        shutil.copyfile(os.path.join(src_assets, fn), os.path.join(out, "assets", fn))
    for fn in ("favicon.svg", "robots.txt"):
        shutil.copyfile(os.path.join(src_assets, fn), os.path.join(out, fn))
    write_text(os.path.join(out, ".nojekyll"), "")

    # ---- 归档页与索引 ----
    entries_desc = sorted(entries, key=lambda e: e["date"], reverse=True)
    # 归档页时间取各期 archived_at 的最大值（而非当前时钟），保证同输入重复构建字节一致
    archive_stamp = max((e.get("archived_at") or e.get("generated_at") or "") for e in entries_desc) or now
    write_text(os.path.join(out, "archive.html"), archive_html(entries_desc, archive_stamp))
    manifest = {
        "schema": 1,
        "site": "每日要闻",
        "title": "每日要闻 · 往期归档",
        "generated_at": archive_stamp,
        "latest": entries_desc[0]["date"],
        "count": len(entries_desc),
        "dates": [e["date"] for e in entries_desc],
        "issues": [{k: v for k, v in e.items() if k != "search"} for e in entries_desc],
    }
    write_text(os.path.join(out, "assets", "archive.json"), json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")

    total_bytes = sum(
        os.path.getsize(os.path.join(dp, fn))
        for dp, _, fns in os.walk(out) for fn in fns
    )
    print(f"OK site -> {out} | issues={len(entries_desc)} latest={entries_desc[0]['date']} "
          f"dates={','.join(seen_dates)} | files_bytes={total_bytes}")
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = os.path.join(BASE, "docs")
    if "--out" in argv:
        i = argv.index("--out")
        if i + 1 >= len(argv):
            print("ERROR: --out 需要目录参数", file=sys.stderr)
            return 2
        out = argv[i + 1]
        if not os.path.isabs(out):
            out = os.path.join(os.getcwd(), out)
    return build(BASE, out)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
