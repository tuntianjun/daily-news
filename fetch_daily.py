# -*- coding: utf-8 -*-
"""每日要闻 · 每日抓取（素材采集器）。

抓取当日实时与权威信源原始素材，写入 data/raw_<date>.json，供「写稿」步骤使用。
单个来源失败不影响其他来源；全部失败才返回非 0。
用法：python fetch_daily.py [--date YYYY-MM-DD]
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.parse

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

RSS_FEEDS = {
    "量子位": "https://www.qbitai.com/feed",
    "机器之心": "https://www.jiqizhixin.com/rss",
    "科技日报": "https://www.stdaily.com/web/rss.xml",
    "光明日报": "https://news.gmw.cn/rss.xml",
}


def session():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    return s


def direct_session():
    """绕过环境代理的会话（GitHub 等站点直连更稳）。"""
    s = session()
    s.trust_env = False
    return s


def clean(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    return re.sub(r"\s+", " ", s).strip()


def fetch_hot(s, date=None):
    r = s.get("https://top.baidu.com/board?tab=realtime", timeout=10)
    r.raise_for_status()
    m = re.search(r"<!--s-data:(\{.*?\})-->", r.text, re.S)
    if not m:
        raise ValueError("未找到 s-data")
    data = json.loads(m.group(1))
    items = data["data"]["cards"][0]["content"]
    out = []
    for it in items[:10]:
        word = (it.get("word") or "").strip()
        if not word:
            continue
        desc = clean(it.get("desc", ""))
        summary = desc if desc else f"百度热搜实时榜第 {len(out) + 1} 位（热度 {it.get('hotScore', '—')}）"
        out.append({"word": word, "summary": summary[:120], "url": it.get("rawUrl") or it.get("url") or "",
                    "heat": it.get("hotScore", "")})
    if len(out) < 10:
        raise ValueError(f"热搜条目不足 10（{len(out)}）")
    return out


def _parse_trending_html(text):
    arts = re.findall(r'<article class="Box-row">(.*?)</article>', text, re.S)
    out = []
    for a in arts:
        m = re.search(r'<h2[^>]*>.*?href="/([^"/]+)/([^"/]+)"', a, re.S)
        if not m:
            continue
        repo = f"{m.group(1)}/{m.group(2)}"
        lang = re.search(r'<span itemprop="programmingLanguage">([^<]+)</span>', a)
        today = re.search(r'([\d,]+)\s+stars today', a) or re.search(r'([\d,]+)\s+今日新增', a)
        total = re.search(r'stargazers[^>]*>\s*(?:<[^>]+>\s*)*([\d,\.]+k?)', a)
        desc = re.search(r'<p class="col-9[^"]*"[^>]*>(.*?)</p>', a, re.S)
        if not (today and total):
            continue
        out.append({"repo": repo, "delta": "+" + today.group(1),
                    "total": total.group(1).strip(),
                    "lang": clean(lang.group(1)) if lang else "—",
                    "intro": clean(desc.group(1))[:140] if desc else ""})
    return out


def fetch_trending(s, date):
    """GitHub Trending 9 仓，返回 (rows, mode, note)。

    主路径：github.com/trending?since=daily，直连/默认会话交替、单次 25s 超时、最多 3 轮；
    兜底：GitHub 搜索接口取近 24 小时新建仓库按星数排序（mode="search"，在页面标注兜底）。
    """
    errs = []
    d = direct_session()
    for attempt in range(2):
        for tag, ss in (("直连", d), ("默认", s)):
            try:
                r = ss.get("https://github.com/trending?since=daily", timeout=25)
                r.raise_for_status()
                rows = _parse_trending_html(r.text)
                if len(rows) >= 9:
                    return rows[:9], "trending", ""
                raise ValueError(f"解析条目不足 9（{len(rows)}）")
            except Exception as e:
                errs.append(f"{tag}:{type(e).__name__}")
        if attempt == 0:
            time.sleep(2)
    # 兜底：搜索接口（24 小时内新建仓库，其星数即近 24 小时新增）
    try:
        since = (datetime.date.fromisoformat(date) - datetime.timedelta(days=1)).isoformat()
        for tag, ss in (("默认", s), ("直连", d)):
            try:
                r = ss.get("https://api.github.com/search/repositories",
                           params={"q": f"created:>={since}", "sort": "stars",
                                   "order": "desc", "per_page": 10},
                           headers={"Accept": "application/vnd.github+json"}, timeout=15)
                r.raise_for_status()
                items = r.json().get("items", [])
                rows = []
                for it in items:
                    stars = int(it.get("stargazers_count") or 0)
                    rows.append({"repo": it.get("full_name", ""), "delta": f"+{stars:,}",
                                 "total": f"{stars:,}", "lang": it.get("language") or "—",
                                 "intro": clean(it.get("description") or "")[:140]})
                rows = [x for x in rows if x["repo"]]
                if len(rows) >= 9:
                    return rows[:9], "search", "Trending 页面不可达，已用 GitHub 搜索接口（近 24 小时新建仓库）兜底"
                raise ValueError(f"兜底条目不足 9（{len(rows)}）")
            except Exception as e:
                errs.append(f"搜索-{tag}:{type(e).__name__}:{str(e)[:40]}")
    except Exception as e:
        errs.append(f"搜索日期: {type(e).__name__}")
    raise RuntimeError("Trending 抓取失败（" + "；".join(errs[-5:]) + "）")


def fetch_hn(s, date=None):
    r = s.get("https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=8", timeout=10)
    r.raise_for_status()
    hits = r.json().get("hits", [])
    out = []
    for h in hits[:6]:
        t = h.get("title") or ""
        u = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
        pts = h.get("points") or 0
        when = (h.get("created_at") or "")[:16].replace("T", " ")
        out.append({"title": t, "points": pts, "url": u, "meta": f"Hacker News · {pts} 分 · {when} UTC"})
    if not out:
        raise ValueError("HN 返回为空")
    return out


def _parse_gov_html(text):
    out, seen = [], set()
    for m in re.finditer(r"\{[^{}]*?\}", text):
        blk = m.group(0)
        u = re.search(r"URL\s*:\s*['\"]([^'\"]+)['\"]", blk)
        t = re.search(r"TITLE\s*:\s*['\"]([^'\"]+)['\"]", blk)
        d = re.search(r"DOCRELPUBTIME\s*:\s*['\"]([^'\"]+)['\"]", blk)
        if u and t and t.group(1).strip() and u.group(1).startswith("http"):
            key = t.group(1).strip()
            if key in seen:
                continue
            seen.add(key)
            out.append({"title": clean(key), "url": u.group(1), "meta": (d.group(1) if d else "")})
    return out


def fetch_gov(s, date):
    """中国政府网要闻：主用列表页的数据接口 YAOWENLIEBIAO.json（400 条、含日期），
    失败回退解析列表页 HTML；按发布日期倒序取最新一日的 10 条，不足补前一日。"""
    out, seen = [], set()

    def add(title, url, d):
        title = clean(title)
        if not title or not url.startswith("http") or title in seen:
            return
        seen.add(title)
        out.append({"title": title, "url": url, "meta": d})

    err = None
    try:
        r = s.get("https://www.gov.cn/yaowen/liebiao/YAOWENLIEBIAO.json", timeout=15)
        r.raise_for_status()
        data = r.json()
        rows = []
        for it in (data if isinstance(data, list) else []):
            title = it.get("TITLE") or ""
            url = it.get("URL") or ""
            d = (it.get("DOCRELPUBTIME") or "").strip()
            if title and url:
                rows.append((d, title, url))
        if not rows:
            raise ValueError("列表 JSON 为空")
        rows.sort(key=lambda x: x[0], reverse=True)
        latest = rows[0][0]
        picked = [x for x in rows if x[0] == latest][:10]
        if len(picked) < 10:
            picked += [x for x in rows if x[0] != latest][:10 - len(picked)]
        for d, t, u in picked:
            add(t, u, f"中国政府网 · {d}" if d else "中国政府网")
    except Exception as e:
        err = f"{type(e).__name__}: {str(e)[:80]}"
    if not out:
        try:
            r = s.get("https://www.gov.cn/yaowen/liebiao/", timeout=15)
            r.raise_for_status()
            for it in _parse_gov_html(r.text):
                add(it["title"], it["url"], it["meta"] or "中国政府网")
        except Exception as e:
            err = (err + " / " if err else "") + f"HTML 回退 {type(e).__name__}: {str(e)[:80]}"
    if not out:
        raise ValueError("未解析到要闻列表" + (f"（{err}）" if err else ""))
    return out[:10]


def fetch_mof(s, date=None):
    r = s.get("https://www.mof.gov.cn/zhengwuxinxi/caizhengxinwen/", timeout=10)
    r.encoding = r.apparent_encoding or "utf-8"
    r.raise_for_status()
    out, seen = [], set()
    for href, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>([^<]{8,80})</a>', r.text):
        title = clean(text)
        if len(title) < 8 or title in seen or "ICP" in title:
            continue
        if not re.search(r"t\d{8}_\d+\.(htm|shtml)", href):
            continue
        seen.add(title)
        out.append({"title": title, "url": urllib.parse.urljoin("https://www.mof.gov.cn/", href),
                    "meta": "财政部 · 财政新闻"})
    if not out:
        raise ValueError("未解析到财政新闻")
    return out[:10]


def fetch_rss(name, url, s):
    r = s.get(url, timeout=8)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or "utf-8"
    import xml.etree.ElementTree as ET
    root = ET.fromstring(r.content)
    out = []
    for it in root.iter():
        if not it.tag.lower().endswith("item") and not it.tag.lower().endswith("entry"):
            continue
        title = ""
        link = ""
        pub = ""
        for ch in it:
            tag = ch.tag.lower().split("}")[-1]
            if tag == "title":
                title = clean(ch.text or "")
            elif tag == "link":
                link = (ch.text or "").strip() or ch.attrib.get("href", "")
            elif tag in ("pubdate", "published", "updated"):
                pub = clean(ch.text or "")
        if title and link:
            out.append({"title": title, "url": link, "meta": f"{name} · {pub}"[:120]})
    if not out:
        raise ValueError("RSS 无条目")
    return out[:8]


def main():
    date = datetime.date.today().isoformat()
    if "--date" in sys.argv:
        date = sys.argv[sys.argv.index("--date") + 1]
    s = session()
    raw = {"date": date, "fetched_at": datetime.datetime.now().isoformat(timespec="seconds"),
           "hot": [], "trending": [], "trending_mode": "", "trending_note": "",
           "hn": [], "gov": [], "mof": [], "rss": {}, "errors": []}
    ok_any = False
    try:
        rows, mode, note = fetch_trending(s, date)
        raw["trending"], raw["trending_mode"], raw["trending_note"] = rows, mode, note
        ok_any = True
        if note:
            raw["errors"].append("trending: " + note)
    except Exception as e:
        raw["errors"].append(f"trending: {type(e).__name__}: {str(e)[:160]}")
    jobs = [("hot", fetch_hot, (date,)), ("hn", fetch_hn, (date,)),
            ("gov", fetch_gov, (date,)), ("mof", fetch_mof, (date,))]
    for key, fn, extra in jobs:
        try:
            val = fn(s, *extra)
            raw[key] = val
            ok_any = True
        except Exception as e:
            raw["errors"].append(f"{key}: {type(e).__name__}: {str(e)[:120]}")
    for name, url in RSS_FEEDS.items():
        try:
            raw["rss"][name] = fetch_rss(name, url, s)
            ok_any = True
        except Exception as e:
            raw["errors"].append(f"rss[{name}]: {type(e).__name__}: {str(e)[:100]}")

    os.makedirs(os.path.join(BASE, "data"), exist_ok=True)
    out_path = os.path.join(BASE, "data", f"raw_{date}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=1)

    print(f"抓取完成 {raw['fetched_at']} → data/raw_{date}.json")
    print(f"· 百度热搜 {len(raw['hot'])} 条 | GitHub Trending {len(raw['trending'])} 条" + ("（搜索兜底）" if raw.get("trending_mode") == "search" else "") + " | "
          f"HN {len(raw['hn'])} 条 | 政府网 {len(raw['gov'])} 条 | 财政部 {len(raw['mof'])} 条 | "
          f"RSS {sum(len(v) for v in raw['rss'].values())} 条")
    for e in raw["errors"]:
        print("· 抓取缺口:", e)
    print("\n[热搜 TOP10]")
    for i, h in enumerate(raw["hot"], 1):
        print(f"{i}. {h['word']} — {h['summary'][:70]}")
    print("\n[政府网要闻]")
    for g in raw["gov"][:6]:
        print(f"- {g['title']} | {g['meta']} | {g['url']}")
    print("\n[财政部新闻]")
    for g in raw["mof"][:6]:
        print(f"- {g['title']} | {g['url']}")
    print("\n[GitHub Trending]")
    for t in raw["trending"][:9]:
        print(f"- {t['repo']} {t['delta']} ({t['lang']}) {t['intro'][:50]}")
    print("\n[Hacker News]")
    for h in raw["hn"]:
        print(f"- {h['title']} ({h['points']} 分) {h['url']}")
    for name, items in raw["rss"].items():
        print(f"\n[RSS {name}]")
        for it in items[:5]:
            print(f"- {it['title']} | {it['url']}")
    return 0 if ok_any else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
