# -*- coding: utf-8 -*-
"""每日要闻 · 定时更新执行器（v3：抓取 → 写稿 → 出刊 → 校验 → 通知）。

无人值守流程：
  1. 调用 fetch_daily.py 抓取当日素材（data/raw_<date>.json）
  2. 检查今日稿件 content/issue_<date>.json（由写稿步骤产出，本脚本不代写）
  3. 调用 build_auto.py 渲染 HTML / Markdown
  4. 结构与内容校验；失败重试、回滚上一版产物
  5. 打印手机端通知正文（含最新一期实际内容摘要）
退出码：0 成功，1 失败。全部可配置项见 automation_config.json。
"""
import datetime
import html as _html
import json
import os
import re
import shutil
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(BASE, "automation_config.json")


def load_cfg():
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def now_local(tz_name):
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo(tz_name))
    except Exception:
        return datetime.datetime.now()


def resolve_python(cfg):
    py = cfg.get("python") or ""
    if py and os.path.isfile(py):
        return py
    return sys.executable or "python3"


def resolve_workdir(cfg):
    wd = cfg.get("workdir") or "."
    if not os.path.isabs(wd):
        wd = os.path.join(BASE, wd)
    if os.path.isdir(wd) and (os.path.isfile(os.path.join(wd, "build_auto.py")) or
                              os.path.isfile(os.path.join(wd, cfg.get("build_script", "build_auto.py")))):
        return wd
    return BASE


def run_script(cfg, wd, script, args, timeout):
    cmd = [resolve_python(cfg), script] + args
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    return subprocess.run(cmd, cwd=wd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, env=env)


def tail_reason(text, limit):
    lines = [ln.strip() for ln in (text or "").replace("\r", "\n").split("\n") if ln.strip()]
    pick = ""
    for pat in (r"Error|Exception|Traceback|失败|未找到|超时|缺失", r"assert|SystemExit"):
        for ln in reversed(lines):
            if re.search(pat, ln):
                pick = ln
                break
        if pick:
            break
    if not pick:
        pick = lines[-1] if lines else "无输出"
    return pick[:limit]


def outputs_of(cfg, date):
    return [p.format(date=date) for p in cfg["outputs_pattern"]]


def backup_outputs(cfg, wd, names, stamp):
    bdir = os.path.join(wd, cfg["backup_dir"], stamp)
    saved = []
    for name in names:
        src = os.path.join(wd, name)
        if os.path.exists(src):
            os.makedirs(bdir, exist_ok=True)
            shutil.copy2(src, os.path.join(bdir, name))
            saved.append(name)
    return saved, bdir


def restore_outputs(wd, bdir, saved):
    for name in saved:
        shutil.copy2(os.path.join(bdir, name), os.path.join(wd, name))


def validate(cfg, wd, names):
    chk = cfg["checks"]
    results = []

    def add(name, ok, detail):
        results.append((name, bool(ok), detail))

    meta_path = os.path.join(wd, "build_meta.json")
    meta = {}
    if os.path.isfile(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
    add("出刊元数据", bool(meta) and meta.get("content_from_today") is True,
        "今日稿件已出刊" if meta.get("content_from_today") else "构建未使用今日稿件")

    texts = {}
    for name in names:
        path = os.path.join(wd, name)
        ok = os.path.isfile(path)
        size = os.path.getsize(path) if ok else 0
        need = cfg["min_bytes"]["html"] if name.endswith(".html") else cfg["min_bytes"]["md"]
        add(f"产物存在 {name}", ok and size >= need, f"{size} 字节")
        if ok:
            with open(path, "r", encoding="utf-8") as f:
                texts[name] = f.read()

    html_name = next((n for n in names if n.endswith(".html")), None)
    html_text = texts.get(html_name)
    if html_text is None:
        add("HTML 结构校验", False, "缺少 HTML 产物")
        return False, results, meta

    def cnt(pat):
        return len(re.findall(pat, html_text))

    add("板块数量", cnt(r'<section class="sec"') == chk["sections"],
        f'{cnt(r"<section class=\"sec\"")}/{chk["sections"]}')
    add("目录项数量", cnt(r"<li data-cat=") == chk["toc_items"],
        f'{cnt(r"<li data-cat=")}/{chk["toc_items"]}')
    add("热搜 TOP10 行数", cnt(r"<td data-label='热搜名称'>") == chk["hot_rows"],
        f'{cnt(r"<td data-label=.热搜名称.>")}/{chk["hot_rows"]}')
    add("GitHub Trending 条目", cnt(r'<div class="trend-item"') == chk["trend_items"],
        f'{cnt(r"<div class=\"trend-item\"")}/{chk["trend_items"]}')
    tm = cnt(r'<a class="term"')
    add("术语正文标记", tm >= chk["min_terms"], f"{tm} 处（≥{chk['min_terms']}）")
    gi = cnt(r'class="gitem"')
    add("术语释义条目", gi == tm * 2, f"{gi}（正文标记 {tm} × 侧栏+打印 2）")

    miss = [m for m in chk["required_html"] if m not in html_text]
    add("关键模块存在", not miss, "缺失：" + "、".join(miss) if miss else "全部存在")

    bad = []
    for name, text in texts.items():
        for s in chk["forbidden"]:
            n = text.count(s)
            if n:
                bad.append(f"{name} 含「{s}」×{n}")
    add("禁用文案为 0", not bad, "；".join(bad) if bad else "0 处")

    ok = all(r[1] for r in results)
    return ok, results, meta


def clean_text(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = _html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def clip(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


def extract_digest(html_text, cfg):
    n_head = cfg["notify"].get("headline_max_chars", 44)
    hot_top = cfg["notify"].get("hot_top", 3)
    digest = []
    m = re.search(r'<div class="dateline"><b>(.*?)</b><span>(.*?)</span>', html_text, re.S)
    if m:
        digest.append(("_issue", f"{clean_text(m.group(1))} · {clean_text(m.group(2))}"))
    heads = []
    for sm in re.finditer(r'<section class="sec" id="(\w+)" data-cat="([^"]+)">(.*?)(?=<section class="sec"|</main>)',
                          html_text, re.S):
        cat = _html.unescape(sm.group(2))
        if sm.group(1) == "hot":
            continue
        h3 = re.search(r"<h3>(.*?)</h3>", sm.group(3), re.S)
        if h3:
            heads.append((cat, clip(clean_text(h3.group(1)), n_head)))
    hot = []
    hm = re.search(r'<section class="sec" id="hot".*?</section>', html_text, re.S)
    if hm:
        hot = [clean_text(x) for x in re.findall(r"<td data-label='热搜名称'><b>(.*?)</b></td>", hm.group(0), re.S)]
        hot = hot[:hot_top]
    tr = re.search(r'<div class="trend-item">.*?<span class="r-owner">(.*?)</span><span class="r-name">(.*?)</span>'
                   r'.*?<span class="ti-delta">(.*?)</span>', html_text, re.S)
    trend_top = f"{clean_text(tr.group(1))}{clean_text(tr.group(2))}（{clean_text(tr.group(3))} 星）" if tr else ""
    return digest, heads, hot, trend_top


def append_log(cfg, wd, rec):
    path = os.path.join(wd, cfg["status_log"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def consecutive_failures(cfg, wd):
    path = os.path.join(wd, cfg["status_log"])
    n = 0
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                n = 0 if rec.get("status") == "success" else n + 1
    return n


def summarize_raw(raw, cfg):
    total_rss = sum(len(v) for v in (raw or {}).get("rss", {}).values())
    return {
        "hot": len((raw or {}).get("hot", [])),
        "trending": len((raw or {}).get("trending", [])),
        "trend_mode": (raw or {}).get("trending_mode", ""),
        "hn": len((raw or {}).get("hn", [])),
        "gov": len((raw or {}).get("gov", [])),
        "mof": len((raw or {}).get("mof", [])),
        "rss": total_rss,
        "errors": (raw or {}).get("errors", []),
    }


def main():
    cfg = load_cfg()
    tz = cfg["timezone"]
    wd = resolve_workdir(cfg)
    date = datetime.date.today().isoformat()
    if "--date" in sys.argv:
        date = sys.argv[sys.argv.index("--date") + 1]
    started = now_local(tz)
    stamp = started.strftime("%Y%m%d-%H%M%S")
    wall = time.time()
    names = outputs_of(cfg, date)
    retries = int(cfg.get("retries", 0)) + 1

    stage = "抓取"
    attempts = 0
    saved, bdir = [], ""
    results, reason, ok = [], "", False
    raw = {}
    fetch_err = ""
    content_path = os.path.join(wd, "content", f"issue_{date}.json")

    # 1) 抓取素材（失败不致命，转入降级并记录）
    try:
        p = run_script(cfg, wd, "fetch_daily.py", ["--date", date], cfg.get("fetch_timeout_sec", 180))
        rawp = os.path.join(wd, "data", f"raw_{date}.json")
        if os.path.isfile(rawp):
            with open(rawp, "r", encoding="utf-8") as f:
                raw = json.load(f)
        if p.returncode != 0 and not raw:
            fetch_err = tail_reason(p.stderr or p.stdout, cfg["notify"]["max_reason_chars"])
    except Exception as e:
        fetch_err = f"{type(e).__name__}: {e}"

    # 2) 写稿成品检查
    stage = "写稿稿件检查"
    if not os.path.isfile(content_path):
        ok, reason = False, (f"今日稿件缺失：content/issue_{date}.json 尚未生成（写稿步骤未完成）；"
                             "上一期产物未改动，请重新执行写稿后再运行")
    elif fetch_err and not raw:
        ok, reason = False, f"抓取全部失败且无当日素材：{fetch_err[:200]}"

    # 3) 出刊 + 4) 校验（可重试）
    if reason == "" and os.path.isfile(content_path):
        try:
            saved, bdir = backup_outputs(cfg, wd, names, stamp)
        except Exception as e:
            results, reason = [], f"备份日产物失败：{type(e).__name__}: {e}"
        for attempts in range(1, retries + 1):
            stage = "生成"
            try:
                p = run_script(cfg, wd, "build_auto.py", ["--date", date], cfg["timeout_sec"])
            except subprocess.TimeoutExpired:
                ok, reason, results = False, f"build_auto.py 执行超时（>{cfg['timeout_sec']} 秒）", []
            except Exception as e:
                ok, reason, results = False, f"无法启动构建脚本：{type(e).__name__}: {e}", []
            else:
                if p.returncode != 0:
                    ok = False
                    results = []
                    reason = f"build_auto.py 退出码 {p.returncode}：{tail_reason(p.stderr or p.stdout, cfg['notify']['max_reason_chars'])}"
                else:
                    stage = "校验"
                    ok, results, meta = validate(cfg, wd, names)
                    if not ok:
                        bad = [f"{n}（{d}）" for n, g, d in results if not g]
                        reason = "校验未通过：" + "；".join(bad)[: cfg["notify"]["max_reason_chars"]]
                    else:
                        reason = ""
            if ok:
                break
            if attempts < retries:
                time.sleep(cfg["retry_wait_sec"])
    if not ok and saved:
        try:
            restore_outputs(wd, bdir, saved)
            restored = True
        except Exception:
            restored = False
            ok, reason = False, "失败后回滚上一版产物也失败，请人工检查"
    else:
        restored = False

    elapsed = round(time.time() - wall, 1)
    finished = now_local(tz)
    rawsum = summarize_raw(raw, cfg)
    rec = {
        "time": finished.isoformat(timespec="seconds"),
        "date": date,
        "status": "success" if ok else "failure",
        "stage": "done" if ok else stage,
        "attempts": attempts or 1,
        "elapsed_sec": elapsed,
        "workdir": wd,
        "backup": os.path.relpath(bdir, wd) if bdir else "",
        "fetch": rawsum,
        "checks": [{"name": n, "ok": g, "detail": d} for n, g, d in results],
        "reason": reason,
    }
    try:
        append_log(cfg, wd, rec)
    except Exception:
        pass

    maxr = cfg["notify"]["max_reason_chars"]
    title = cfg["notify"]["title"]
    lines = []
    if ok:
        html_name, md_name = names[0], names[1]
        with open(os.path.join(wd, html_name), "r", encoding="utf-8") as f:
            html_text = f.read()
        digest, heads, hot, trend_top = extract_digest(html_text, cfg)
        hs = os.path.getsize(os.path.join(wd, html_name))
        ms = os.path.getsize(os.path.join(wd, md_name))
        notes = list(meta.get("live_notes", []))
        lines.append(f"【{title}】成功")
        lines.append(f"执行时间：{started.strftime('%Y-%m-%d %H:%M')}（{tz}）· 耗时 {elapsed} 秒")
        issue = digest[0][1] if digest else ""
        lines.append(f"本期内容（{issue}）" if issue else "本期内容")
        for cat, t in heads:
            lines.append(f"· {cat}｜{t}")
        if hot:
            lines.append(f"· 热搜 TOP{len(hot)}｜" + "；".join(hot))
        if trend_top:
            lines.append(f"· GitHub Trending 榜首｜{trend_top}")
        hot_state = f"{rawsum['hot']} 条（{raw.get('fetched_at', '')[11:16]} 实时）" if rawsum["hot"] >= 10 else "沿用上期快照"
        tr_state = (f"{rawsum['trending']} 仓" + ("（搜索兜底）" if rawsum.get("trend_mode") == "search" else "")
                    + (f"（{(raw.get('fetched_at') or '')[11:16]} 实时）" if rawsum.get("trend_mode") != "search" else "")
                    if rawsum["trending"] >= 9 else "沿用上期快照")
        lines.append(f"抓取概要：热搜 {hot_state}｜Trending {tr_state}｜政府网 {rawsum['gov']} 条｜"
                     f"HN {rawsum['hn']} 条｜财政部 {rawsum['mof']} 条｜RSS {rawsum['rss']} 条")
        lines.append(f"校验 {sum(1 for _, g, _ in results if g)}/{len(results)} 通过；产物：{html_name}（{hs / 1024:.1f} KB）、{md_name}（{ms / 1024:.1f} KB）")
        if notes:
            lines.append("提示：" + "；".join(notes))
    else:
        lines.append(f"【{title}】失败")
        lines.append(f"执行时间：{started.strftime('%Y-%m-%d %H:%M')}（{tz}）· 耗时 {elapsed} 秒（共尝试 {attempts or 1} 次）")
        lines.append(f"失败环节：{stage}")
        lines.append(f"失败原因：{reason[:maxr]}")
        if saved:
            lines.append("已采取措施：当日已有产物的旧版本已保留" + ("并回滚成功" if restored else "（回滚异常，请人工核对）") +
                         f"；备份目录 {os.path.relpath(bdir, wd)}")
        else:
            lines.append("已采取措施：上一期产物未被改动（按日期分文件，不覆盖历史期）")
        fails = consecutive_failures(cfg, wd)
        lines.append(f"连续失败：{fails} 次（运行日志 {cfg['status_log']}）")
        lines.append("建议：查看运行日志定位问题；写稿/抓取未完成时补齐后点「立即运行」补跑。")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
