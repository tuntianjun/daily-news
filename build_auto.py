# -*- coding: utf-8 -*-
"""每日要闻 · 自动出刊渲染器（v1）。

读取当日稿件 content/issue_<date>.json 与抓取素材 data/raw_<date>.json，
套用 build_daily.py 的版式（CSS/JS/渲染函数）输出：
  日推送_<date>_初稿.html / .md  +  build_meta.json
用法：python build_auto.py [--date YYYY-MM-DD]
"""
import datetime
import html as _html
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import build_daily as T  # 版式模板（CSS / JS / 渲染函数）
import data_sources as ds  # 来源注册表

E = T.E
GEN = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
GEN_HM = datetime.datetime.now().strftime("%H:%M")


# ---------------------------------------------------------------------
# 术语表初始化（重建 build_daily 里的正则与索引）
# ---------------------------------------------------------------------
def init_terms(terms):
    T.TERMS = [tuple(t) for t in terms]
    T.TERM_BY_KEY = {t[1]: t for t in T.TERMS}
    a2k = {}
    for _g, k, _term, aliases, _d, _s in T.TERMS:
        for a in aliases:
            a2k[a.lower()] = k
    T.ALIAS2KEY = a2k
    T._ALL_ALIASES = sorted(a2k.keys(), key=len, reverse=True)
    T.TERM_RE = re.compile("|".join(T._alias_pat(a) for a in T._ALL_ALIASES), re.IGNORECASE)
    T._USED.clear()


def init_sources():
    """把 57 个注册来源并入 SRC_MAP，供 smeta / 徽标使用。"""
    for s in ds.SOURCES:
        T.BY_ID[s["id"]] = s
        T.SRC_MAP.setdefault(s["name"], s["id"])


# ---------------------------------------------------------------------
# 数据装载与规范化
# ---------------------------------------------------------------------
def load_json(path, default=None):
    if not os.path.isfile(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def latest(paths, prefix):
    cands = sorted(p for p in paths if os.path.basename(p).startswith(prefix))
    return cands[-1] if cands else None


def norm_card(c):
    c = dict(c or {})
    c.setdefault("id", "card")
    c.setdefault("cat", "政治")
    c.setdefault("kind", "要闻")
    c.setdefault("title", "")
    c.setdefault("meta", "")
    c.setdefault("summary", "")
    c.setdefault("signals", [])
    c.setdefault("ext", [])
    c.setdefault("links", [])
    c.setdefault("src", "")
    c.setdefault("more", [])
    c.setdefault("url", "")
    if isinstance(c.get("ext"), list):
        c["ext"] = [tuple(x) if isinstance(x, list) else x for x in c["ext"]]
    if isinstance(c.get("links"), list):
        c["links"] = [tuple(x) if isinstance(x, list) else x for x in c["links"]]
    return c


def norm_brief(b):
    b = dict(b or {})
    b.setdefault("tag", "简讯")
    b.setdefault("title", "")
    b.setdefault("text", "")
    b.setdefault("meta", "")
    b.setdefault("url", "")
    b.setdefault("src", "")
    b.setdefault("more", [])
    b.setdefault("signals", [])
    b.setdefault("ext", [])
    if isinstance(b.get("ext"), list):
        b["ext"] = [tuple(x) if isinstance(x, list) else x for x in b["ext"]]
    return b


def norm_obs(o):
    o = dict(o or {})
    o.setdefault("tag", "观察")
    o.setdefault("title", "")
    o.setdefault("text", "")
    o.setdefault("url", "")
    o.setdefault("meta", "")
    o.setdefault("src", "")
    return o


def norm_pbc(p):
    p = dict(p or {})
    p.setdefault("title", "")
    p.setdefault("meta", "")
    p.setdefault("stats", [])
    p.setdefault("line", "")
    p.setdefault("signals", [])
    p.setdefault("ext", [])
    p.setdefault("note", "")
    p.setdefault("src", "")
    p.setdefault("url", "")
    if isinstance(p.get("ext"), list):
        p["ext"] = [tuple(x) if isinstance(x, list) else x for x in p["ext"]]
    return p


def build_live(raw, prev_trend, date_short):
    """当日实时模块：热搜 TOP10 / GitHub Trending 9 仓；抓取失败沿用上期快照。"""
    live = {"hot": [], "trend": [], "hot_time": "", "trend_time": "", "trend_mode": "", "notes": []}
    hot = (raw or {}).get("hot") or []
    if len(hot) >= 10:
        live["hot"] = [(h["word"], h.get("summary") or h["word"]) for h in hot[:10]]
        live["hot_time"] = (raw.get("fetched_at") or "")[11:16]
    else:
        live["notes"].append("热搜实时抓取失败，沿用上期快照")
    tr = (raw or {}).get("trending") or []
    ok_tr = [x for x in tr if x.get("repo") and x.get("delta") and x.get("total")]
    if len(ok_tr) >= 9:
        live["trend"] = [
            (x["repo"], x["delta"], x["total"], x.get("lang") or "—", x.get("intro") or "")
            for x in ok_tr[:9]
        ]
        live["trend_time"] = (raw.get("fetched_at") or "")[11:16]
        live["trend_mode"] = (raw or {}).get("trending_mode") or "trending"
        if live["trend_mode"] == "search":
            live["notes"].append("GitHub Trending 页面不可达，本期为搜索接口兜底（近 24 小时新建仓库按星数）")
    else:
        live["trend"] = list(prev_trend or [])
        live["notes"].append("GitHub Trending 抓取失败，沿用上期快照")
    return live


# ---------------------------------------------------------------------
# HTML 渲染（沿用 build_daily 的 CSS / JS / 组件函数）
# ---------------------------------------------------------------------
def render_html(issue, live, date_short):
    T._USED.clear()
    ISSUE = {
        "name": "每日要闻", "no": issue.get("no", "第 001 期"),
        "date": issue.get("date_long", ""), "date_short": date_short,
    }
    T.ISSUE = ISSUE
    T.WATCH_ROWS = live["hot"] if live["hot"] else list(T.WATCH_ROWS)
    T.TREND_ROWS = live["trend"] if live["trend"] else list(T.TREND_ROWS)

    secs = issue["sections"]
    pad = secs["pol"]["cards"] + secs["eco"]["cards"] + secs["aidev"]["cards"] + \
        secs["hum"]["cards"] + secs["sci"]["cards"] + secs["hum"].get("briefs", []) + \
        secs["sci"].get("briefs", []) + secs["pol"].get("briefs", []) + secs["eco"].get("briefs", []) + \
        secs["aidev"].get("obs", []) + secs["hum"].get("mini", []) + secs["sci"].get("mini", [])
    used = []
    for c in pad:
        for n in [c.get("src")] + list(c.get("more") or []):
            if n and n in T.SRC_MAP and n not in used:
                used.append(n)
    if not used:
        used = [u["name"] for u in T.USED_SRC]
    T.USED_SRC = [{"name": n, "cats": [], "items": "", "org": T.BY_ID[T.SRC_MAP[n]]["org"],
                   "tier": T.BY_ID[T.SRC_MAP[n]]["tier"], "label": T.BY_ID[T.SRC_MAP[n]]["label"]} for n in used]
    T.SECTIONS = [
        ("pol", "01", "政治", "政治", len(secs["pol"]["cards"]) + len(secs["pol"].get("briefs", []))),
        ("eco", "02", "经济", "经济", len(secs["eco"]["cards"]) + len(secs["eco"].get("briefs", []))),
        ("aidev", "03", "AI·开发", "AI·开发", len(secs["aidev"]["cards"])),
        ("hum", "04", "人文社科", "人文社科", len(secs["hum"]["cards"]) + len(secs["hum"].get("briefs", []))),
        ("sci", "05", "科技", "科技", len(secs["sci"]["cards"]) + len(secs["sci"].get("briefs", []))),
        ("hot", "06", "热搜", "热搜", len(T.WATCH_ROWS)),
    ]

    def cards_html(lst):
        return "".join(T.card_html(c) for c in lst)

    def briefs_html(lst):
        return "".join(T.brief_html(b) for b in lst)

    def mini_html(label, items):
        if not items:
            return ""
        return f'<div class="mini"><p class="mini-label">{E(label)}</p>{T.obs_html(items)}</div>'

    pol, eco, aidev, hum, sci = (secs[k] for k in ("pol", "eco", "aidev", "hum", "sci"))
    trend_label = (f"GitHub Trending · 按今日新增排序（{date_short} {live['trend_time']} 抓取"
                   + (" · 搜索兜底" if live.get("trend_mode") == "search" else "") + "）"
                   if live["trend_time"] else f"GitHub Trending · 按今日新增排序（{date_short} 快照）")
    hot_label = f"百度热搜榜 TOP {len(T.WATCH_ROWS)} · {date_short} {live['hot_time'] or '快照'} 抓取"

    gloss = T.glossary_inner()
    body = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>每日要闻 · {E(date_short)}</title>
<style>{T.CSS}</style>
</head>
<body>
<div class="topbar">
  <div class="brand"><div class="brand-mark">闻</div><div><b>每日要闻</b><span>{E(date_short)}</span></div></div>
  <button class="btn" id="btn-copy">复制正文</button>
  <button class="btn primary" id="btn-print">打印 / 导出 PDF</button>
</div>
<div class="wrap">
{T.toc_html()}
  <main class="sheet" id="top">
    <div class="masthead">
      <h1>每日要闻</h1>
      <div class="dateline"><b>{E(ISSUE['date'])}</b><span>{E(ISSUE['no'])}</span></div>
      <div class="meta-strip">
        {T.pill('<b>覆盖</b> 政治 · 经济 · AI·开发 · 人文社科 · 科技 · 热搜')}
        {T.pill(f'<b>来源</b> {len(T.USED_SRC)} 个')}
        {T.pill(f'<b>术语</b> {len(T.TERMS)} 条')}
      </div>
    </div>

    <section class="sec" id="pol" data-cat="政治">
      <div class="sec-head"><span class="sec-num">01</span><h2>政治</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{T.src_chips(T.SEC_SRC['政治'])}</p>
      {cards_html(pol["cards"])}
      {briefs_html(pol.get("briefs", []))}
      {mini_html(pol.get("mini_label", "补充观察"), pol.get("mini", []))}
    </section>

    <section class="sec" id="eco" data-cat="经济">
      <div class="sec-head"><span class="sec-num">02</span><h2>经济</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{T.src_chips(T.SEC_SRC['经济'])}</p>
      {cards_html(eco["cards"])}
      {T.pbc_html(eco["pbc"]) if eco.get("pbc") else ""}
      {briefs_html(eco.get("briefs", []))}
      {mini_html(eco.get("mini_label", "补充观察"), eco.get("mini", []))}
    </section>

    <section class="sec" id="aidev" data-cat="AI·开发">
      <div class="sec-head"><span class="sec-num">03</span><h2>AI·开发</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{T.src_chips(T.SEC_SRC['AI·开发'])}</p>
      {cards_html(aidev["cards"])}
      <div class="mini">
        <p class="mini-label">{E(trend_label)}</p>
        {T.trend_list()}
      </div>
      {mini_html(aidev.get("mini_label", "补充观察"), aidev.get("obs", []))}
      {mini_html(aidev.get("hn_label", "社区观察"), aidev.get("hn", []))}
    </section>

    <section class="sec" id="hum" data-cat="人文社科">
      <div class="sec-head"><span class="sec-num">04</span><h2>人文社科</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{T.src_chips(T.SEC_SRC['人文社科'])}</p>
      {cards_html(hum["cards"])}
      {briefs_html(hum.get("briefs", []))}
      {mini_html(hum.get("mini_label", "补充观察"), hum.get("mini", []))}
    </section>

    <section class="sec" id="sci" data-cat="科技">
      <div class="sec-head"><span class="sec-num">05</span><h2>科技</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{T.src_chips(T.SEC_SRC['科技'])}</p>
      {cards_html(sci["cards"])}
      {briefs_html(sci.get("briefs", []))}
      {mini_html(sci.get("mini_label", "补充观察"), sci.get("mini", []))}
    </section>

    <section class="sec" id="hot" data-cat="热搜">
      <div class="sec-head"><span class="sec-num">06</span><h2>热搜</h2></div>
      <p class="sec-src"><span class="s-label">板块来源</span>{T.src_chips(T.SEC_SRC['热搜'])}</p>
      <div class="card watch">
        <p class="mini-label" style="margin-bottom:4px">{E(hot_label)}</p>
        {T.hot_table()}
      </div>
    </section>

    <section class="print-gloss" aria-hidden="true">
      <h2>名词与要点释义（附）</h2>
      {T.glossary_inner(True)}
    </section>

    <footer class="footer">
      <div class="colophon"><span>{E(ISSUE['name'])} · {E(ISSUE['no'])} · 生成于 {E(GEN)}</span></div>
    </footer>
  </main>

  <aside class="glossary-col" aria-label="名词与要点释义">
    <div class="g-head">
      <h2>名词与要点释义</h2>
      <p>共 {len(T.TERMS)} 条 · 点击正文术语标记可查看</p>
    </div>
    {gloss}
  </aside>
</div>
<div class="term-pop" id="term-pop" role="dialog" aria-modal="true" aria-labelledby="tp-term" hidden>
  <div class="tp-backdrop" data-tp-close="1"></div>
  <div class="tp-box" role="document">
    <button class="tp-close" type="button" data-tp-close="1" aria-label="关闭释义">&times;</button>
    <div class="tp-cat" id="tp-cat"></div>
    <h3 class="tp-term" id="tp-term"></h3>
    <p class="tp-def" id="tp-def"></p>
    <p class="tp-src" id="tp-src"></p>
  </div>
</div>
<script>{T.JS}</script>
</body>
</html>"""
    # 统一修正 build_daily 组件里残留的旧日期
    body = body.replace("抓取于 2026-12-24", f"抓取于 {date_short}")
    return body


# ---------------------------------------------------------------------
# Markdown 渲染
# ---------------------------------------------------------------------
def _md_blocks(signals, ext, links=None):
    out = ""
    if signals:
        out += "**信号**\n\n" + "\n".join(f"- {s}" for s in signals) + "\n\n"
    if ext:
        out += "**延伸**\n\n" + "\n".join(f"- **{k}**：{v}" for k, v in ext) + "\n\n"
    if links:
        out += "参考：" + " · ".join(f"[{t}]({u})" for t, u in links) + "\n\n"
    return out


def render_md(issue, live, date_short):
    secs = issue["sections"]
    names = [("pol", "01", "政治"), ("eco", "02", "经济"), ("aidev", "03", "AI·开发"),
             ("hum", "04", "人文社科"), ("sci", "05", "科技")]
    parts = [f"# 每日要闻 · {date_short}\n",
             f"> {issue.get('no', '')}　|　{issue.get('date_long', '')}\n"
             f"> 覆盖：政治 / 经济 / AI·开发 / 人文社科 / 科技 / 热搜\n"]
    for key, num, name in names:
        s = secs[key]
        parts.append(f"\n## {num} {name}\n")
        for c in s["cards"]:
            parts.append(f"\n### {c['title']}\n\n`{c['cat']} · {c['kind']}`\n\n{c['meta']}\n\n{c['summary']}\n")
            parts.append(_md_blocks(c.get("signals"), c.get("ext"), c.get("links")) or "\n")
            parts.append(f"来源：{c['src']} · [原文]({c['url']})\n")
        if s.get("pbc"):
            p = s["pbc"]
            parts.append(f"\n### {p['title']}\n\n`数据速览`\n\n{p['meta']}\n\n"
                         + "\n".join(f"- **{n}**：{l}" for n, l in p["stats"]) + f"\n\n{p['line']}\n\n{p['note']} · 来源：{p['src']} · [原文]({p['url']})\n")
        for b in s.get("briefs", []):
            parts.append(f"\n### {b['tag']}｜{b['title']}\n\n{b['text']}\n\n{b['meta']} · 来源：{b.get('src', '')} · [原文]({b['url']})\n")
        for o in s.get("obs", []) + s.get("hn", []) + s.get("mini", []):
            parts.append(f"\n- **{o.get('tag', '观察')}**｜{o.get('title', '')}：{o.get('text', '')}（{o.get('meta', '')} · {o.get('src', '')}）\n")
    parts.append("\n## 06 热搜\n\n")
    parts.append(f"百度热搜榜 TOP {len(T.WATCH_ROWS)} · {date_short} 抓取\n\n| 热搜名称 | 热搜简要总结 |\n| --- | --- |\n")
    parts += [f"| {t} | {st} |\n" for t, st in T.WATCH_ROWS]
    parts.append("\n### GitHub Trending（按今日新增排序" + (" · 搜索兜底" if live.get("trend_mode") == "search" else "") + "）\n\n")
    parts += [f"{i}. **{n}**（{l} · 今日 {d} · 总星 {st}）：{intro}\n"
              for i, (n, d, st, l, intro) in enumerate(T.TREND_ROWS, 1)]
    parts.append("\n## 名词与要点释义\n\n")
    for label, cats in T.GLOSS_GROUPS:
        items = [t for t in T.TERMS if t[0] in cats]
        if items:
            parts.append(f"**{label}**\n\n" + "\n".join(f"- **{term}**：{d}（出处：{s}）" for _g, _k, term, _a, d, s in items) + "\n\n")
    return "".join(parts)


# ---------------------------------------------------------------------
def main():
    date = datetime.date.today().isoformat()
    if "--date" in sys.argv:
        date = sys.argv[sys.argv.index("--date") + 1]
    content_dir = os.path.join(BASE, "content")
    raw_dir = os.path.join(BASE, "data")
    os.makedirs(content_dir, exist_ok=True)

    tpath = os.path.join(content_dir, f"issue_{date}.json")
    if os.path.isfile(tpath):
        issue = load_json(tpath)
        from_today = True
    else:
        allp = [os.path.join(content_dir, n) for n in os.listdir(content_dir) if n.startswith("issue_")]
        pick = latest(allp, "issue_")
        if not pick:
            print("ERROR: 无任何稿件 issue_*.json", file=sys.stderr)
            return 1
        issue = load_json(pick)
        from_today = False

    raw = load_json(os.path.join(raw_dir, f"raw_{date}.json"))
    if raw is None:
        rawp = [os.path.join(raw_dir, n) for n in os.listdir(raw_dir)] if os.path.isdir(raw_dir) else []
        pick = latest(rawp, "raw_")
        raw = load_json(pick) if pick else None

    date_short = issue.get("date", date)
    init_sources()
    init_terms(issue.get("terms") or T.TERMS)
    prev_trend = issue.get("trend_rows") or []
    live = build_live(raw, prev_trend, date_short)

    # 规范化板块数据
    secs = issue["sections"]
    for k in ("pol", "eco", "aidev", "hum", "sci"):
        s = secs[k]
        s["cards"] = [norm_card(c) for c in s.get("cards", [])]
        s["briefs"] = [norm_brief(b) for b in s.get("briefs", [])]
        s["mini"] = [norm_obs(o) for o in s.get("mini", [])]
        s["obs"] = [norm_obs(o) for o in s.get("obs", [])]
        s["hn"] = [norm_obs(o) for o in s.get("hn", [])]
        if s.get("pbc"):
            s["pbc"] = norm_pbc(s["pbc"])

    hpath = os.path.join(BASE, f"日推送_{date_short}_初稿.html")
    mpath = os.path.join(BASE, f"日推送_{date_short}_初稿.md")
    html_out = render_html(issue, live, date_short)
    with open(hpath, "w", encoding="utf-8") as f:
        f.write(html_out)
    with open(mpath, "w", encoding="utf-8") as f:
        f.write(render_md(issue, live, date_short))

    meta = {
        "date": date_short,
        "issue_no": issue.get("no", ""),
        "content_from_today": from_today,
        "live_hot_from_raw": bool(live["hot_time"]),
        "live_trend_from_raw": bool(live["trend_time"]),
        "live_trend_mode": live.get("trend_mode", ""),
        "live_notes": live["notes"],
        "terms": len(T.TERMS),
        "sections": 6,
        "hot_rows": len(T.WATCH_ROWS),
        "trend_items": len(T.TREND_ROWS),
        "cards": sum(len(secs[k]["cards"]) for k in ("pol", "eco", "aidev", "hum", "sci")),
        "briefs": sum(len(secs[k]["briefs"]) for k in ("pol", "eco", "aidev", "hum", "sci")),
        "html": os.path.basename(hpath),
        "md": os.path.basename(mpath),
        "html_bytes": os.path.getsize(hpath),
        "md_bytes": os.path.getsize(mpath),
        "generated_at": GEN,
    }
    with open(os.path.join(BASE, "build_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"OK {meta['html']} {meta['html_bytes']}B | {meta['md']} {meta['md_bytes']}B | "
          f"cards={meta['cards']} briefs={meta['briefs']} terms={meta['terms']} "
          f"hot={meta['hot_rows']} trend={meta['trend_items']} today={from_today}")
    for n in live["notes"]:
        print("NOTE", n)
    return 0 if from_today else 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
