#!/usr/bin/env python3
"""GitHub Pages 静态站点发布检查（标准库实现，可选 PyYAML / Node）。

用法:
  python check_site.py --project <项目根> --site docs [--require-git] [--json]

退出码 0 = 全部通过；1 = 存在失败项。不修改任何文件。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

FORBIDDEN = ["AI 辅助整理", "本期来源", "本期共", "全部条目附原文链接"]
REQUIRED_SITE_FILES = [
    "index.html", "archive.html", ".nojekyll",
    "assets/archive.json", "assets/site.css", "assets/site.js", "assets/archive.js",
]

results = []  # (ok: bool, name: str, detail: str)


def add(ok, name, detail=""):
    results.append((bool(ok), name, detail))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check_files(site):
    for rel in REQUIRED_SITE_FILES:
        p = os.path.join(site, rel)
        # .nojekyll 按约定为 0 字节文件，只要求存在
        ok = os.path.isfile(p) and (rel == ".nojekyll" or os.path.getsize(p) > 0)
        add(ok, f"必备文件 {rel}", "" if ok else "缺失或为空")


def check_syntax(project):
    for dp, dirs, fns in os.walk(project):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "_probe", "docs")]
        for fn in fns:
            if fn.endswith(".py"):
                p = os.path.join(dp, fn)
                r = subprocess.run([sys.executable, "-m", "py_compile", p],
                                   capture_output=True, text=True)
                add(r.returncode == 0, f"py_compile {os.path.relpath(p, project)}",
                    (r.stderr or "").strip()[:200])
    node = shutil.which("node")
    if node:
        for rel in ("site_src/site.js", "site_src/archive.js"):
            p = os.path.join(project, rel)
            if os.path.isfile(p):
                r = subprocess.run([node, "--check", p], capture_output=True, text=True)
                add(r.returncode == 0, f"node --check {rel}", (r.stderr or "").strip()[:200])


def check_links(site, html_name):
    path = os.path.join(site, html_name)
    if not os.path.isfile(path):
        add(False, f"链接检查 {html_name}", "文件不存在")
        return
    html = read(path)
    base = os.path.dirname(path)
    bad, absolute, total = [], [], 0
    for attr in re.findall(r'(?:href|src)="([^"]+)"', html):
        if attr.startswith(("http://", "https://", "mailto:", "data:", "javascript:", "#")):
            continue
        target = attr.split("#")[0].split("?")[0]
        if not target:
            continue
        total += 1
        if target.startswith("/"):
            absolute.append(attr)
            continue
        if not os.path.isfile(os.path.normpath(os.path.join(base, target))):
            bad.append(attr)
    add(not bad, f"链接检查 {html_name}",
        f"{total} 个站内链接，死链 {len(bad)}" + (f": {bad[:5]}" if bad else ""))
    add(not absolute, f"相对路径 {html_name}",
        "禁止站内绝对路径" if absolute else f"{total} 个均为相对路径")


def check_html_structure(site, rel, expect_sections=6, hot=10, trend=9):
    p = os.path.join(site, rel)
    if not os.path.isfile(p):
        add(False, f"页面结构 {rel}", "文件不存在")
        return
    h = read(p)
    sections = len(re.findall(r'<section class="sec"', h))
    toc = len(re.findall(r"<li[^>]*data-cat=", h))
    hot_rows = len(re.findall(r"data-label=['\"]热搜名称['\"]", h))
    tr = len(re.findall(r'class="trend-item"', h))
    terms = len(re.findall(r'<a class="term"', h))
    gitem = len(re.findall(r'class="gitem"', h))
    ok = (sections >= expect_sections and toc >= expect_sections and hot_rows == hot
          and tr == trend and terms > 0 and gitem == terms * 2
          and 'id="term-pop"' in h and 'class="glossary-col"' in h)
    add(ok, f"页面结构 {rel}",
        f"板块={sections} 目录={toc} 热搜={hot_rows} Trending={tr} 术语={terms} 释义={gitem} 弹窗={'id=\"term-pop\"' in h}")


def check_visit_counter(site, project):
    """左侧目录末项：累计访问次数统计（每期页面目录最后一项，含计数节点与前端资源）。"""
    pages = ["index.html"]
    issues_dir = os.path.join(site, "issues")
    if os.path.isdir(issues_dir):
        pages += [f"issues/{f}" for f in sorted(os.listdir(issues_dir)) if f.endswith(".html")]
    problems, checked = [], 0
    for rel in pages:
        p = os.path.join(site, rel)
        if not os.path.isfile(p):
            problems.append(f"{rel} 缺失")
            continue
        h = read(p)
        m = re.search(r'<nav aria-label="页面目录"><ol class="toc">(.*?)</ol></nav>', h, re.S)
        if not m:
            problems.append(f"{rel} 无目录")
            continue
        lis = re.findall(r"<li\b[^>]*>", m.group(1))
        if not lis or 'class="toc-visit"' not in lis[-1]:
            problems.append(f"{rel} 统计项不在目录末项")
            continue
        if h.count("data-visit-count") != 1:
            problems.append(f"{rel} 统计节点数≠1")
            continue
        if not re.search(r'data-visit-count[^>]*data-visit-ns="[^"]+"[^>]*data-visit-key="[^"]+"', h):
            problems.append(f"{rel} 统计节点缺 ns/key")
            continue
        checked += 1
    js = os.path.join(site, "assets/site.js")
    css = os.path.join(site, "assets/site.css")
    js_t = read(js) if os.path.isfile(js) else ""
    css_t = read(css) if os.path.isfile(css) else ""
    if not ("abacus.jasoncameron.dev" in js_t and "/hit/" in js_t and "data-visit-count" in js_t):
        problems.append("site.js 计数逻辑缺失")
    if ".toc-visit" not in css_t:
        problems.append("site.css 统计样式缺失")
    for fn in ("site.js", "site.css"):
        a = os.path.join(project, "site_src", fn)
        b = os.path.join(site, "assets", fn)
        if os.path.isfile(a) and os.path.isfile(b):
            with open(a, "rb") as fa, open(b, "rb") as fb:
                if fa.read() != fb.read():
                    problems.append(f"{fn} 源码与产物不一致")
    ok = not problems
    add(ok, "累计访问统计（目录末项）",
        "全部页面目录末项含统计节点，计数逻辑与样式齐全" if ok else "；".join(problems[:5]))


def check_forbidden(site, project):
    targets = []
    for root, names in ((site, None), (os.path.join(project, "site_src"), None)):
        if not os.path.isdir(root):
            continue
        for dp, _, fns in os.walk(root):
            for fn in fns:
                if fn.endswith((".html", ".json", ".md", ".js", ".css", ".yml", ".yaml", ".txt")):
                    targets.append(os.path.join(dp, fn))
    hits = []
    for p in targets:
        try:
            t = read(p)
        except Exception:
            continue
        for s in FORBIDDEN:
            if s in t:
                hits.append((os.path.relpath(p, project), s))
    add(not hits, "禁用文案检查", f"命中 {len(hits)} 处" + (f": {hits[:5]}" if hits else "（4 条均为 0）"))


def check_archive(site):
    ap = os.path.join(site, "assets/archive.json")
    if not os.path.isfile(ap):
        add(False, "归档索引", "assets/archive.json 缺失")
        return
    try:
        a = json.loads(read(ap))
    except Exception as e:
        add(False, "归档索引", f"JSON 解析失败: {e}")
        return
    issues = a.get("issues") or []
    dates = a.get("dates") or []
    latest = a.get("latest")
    add(bool(issues) and len(dates) == len(issues) and len({x["date"] for x in issues}) == len(issues),
        "归档索引完整性", f"期数={len(issues)} dates={len(dates)} latest={latest}")
    add(latest in dates and a.get("count") == len(issues), "归档索引最新期",
        f"count={a.get('count')} latest={latest}")
    missing = []
    for e in issues:
        d = e["date"]
        need = [f"issues/{d}.html", f"md/{d}.md", f"data/{d}/issue.json", f"data/{d}/meta.json"]
        if e.get("raw"):
            need.append(f"data/{d}/raw.json")
        for rel in need:
            if not os.path.isfile(os.path.join(site, rel)):
                missing.append(rel)
    add(not missing, "每期归档文件齐全", f"{len(issues)} 期" + (f" 缺失: {missing[:6]}" if missing else ""))
    # 归档页静态可读
    arch = os.path.join(site, "archive.html")
    if os.path.isfile(arch):
        h = read(arch)
        n = len(re.findall(r'<li class="arch-item"', h))
        add(n >= len(issues), "归档页静态列出全部期数", f"arch-item={n} 期数={len(issues)}")
        add(all(k in h for k in ("arch-empty", "id=\"arch-result\"")), "归档页筛选/空态节点", "")
    else:
        add(False, "归档页", "archive.html 缺失")
    # 首页与最新期正文一致（去脚本/样式/标签后比较）
    idx = os.path.join(site, "index.html")
    latest_page = os.path.join(site, "issues", f"{latest}.html")
    if os.path.isfile(idx) and os.path.isfile(latest_page):
        def body_text(p):
            h = read(p).split("<body>", 1)[-1]
            h = re.sub(r"<script.*?</script>", "", h, flags=re.S)
            h = re.sub(r"<style.*?</style>", "", h, flags=re.S)
            return re.sub(r"\s+", "", re.sub(r"<[^>]+>", " ", h))
        t1, t2 = body_text(idx), body_text(latest_page)
        # 首页含站点导航条文本，最新期页面为同内容；只比较长度相近且共有正文主体
        add(abs(len(t1) - len(t2)) < 400 and len(t1) > 5000, "首页与最新期正文体量一致",
            f"index={len(t1)} 字 latest={len(t2)} 字")


def check_workflow(project):
    p = os.path.join(project, ".github/workflows/pages.yml")
    if not os.path.isfile(p):
        add(True, "Pages 工作流", "未配置 pages.yml（方案 A 分支部署可不需要）")
        return
    text = read(p)
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        # YAML 1.1 会把键 on 解析为布尔 True
        ok = isinstance(data, dict) and "jobs" in data and ("on" in data or True in data)
        add(ok, "工作流 YAML 可解析", "yaml.safe_load 成功" if ok else "结构异常")
        perms = data.get("permissions") or {}
        add(perms.get("pages") == "write" and perms.get("id-token") == "write",
            "工作流权限", f"permissions={dict(perms)}")
    except ImportError:
        add("permissions:" in text and "pages: write" in text, "工作流关键字段（无 PyYAML，文本检查）", "")
    except Exception as e:
        add(False, "工作流 YAML 可解析", str(e)[:200])
    need = ["actions/checkout", "actions/setup-python", "build_site.py --out", "upload-pages-artifact", "deploy-pages"]
    miss = [x for x in need if x not in text]
    add(not miss, "工作流步骤完整", "缺失: " + str(miss) if miss else "checkout → build → upload → deploy")


def check_git(project):
    def git(*args):
        return subprocess.run(["git", "-C", project, *args], capture_output=True, text=True)
    r = git("rev-parse", "--is-inside-work-tree")
    if r.returncode != 0:
        add(False, "Git 仓库", "不是 Git 仓库")
        return
    add(True, "Git 仓库", "已初始化")
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    add(branch in ("main", "master"), "发布分支", f"当前分支={branch}")
    st = git("status", "--porcelain").stdout.strip()
    add(not st, "工作区干净", "无未提交改动" if not st else st.replace("\n", "; ")[:200])
    cnt = git("rev-list", "--count", "HEAD").stdout.strip()
    add(cnt.isdigit() and int(cnt) > 0, "提交历史", f"提交数={cnt}")
    remotes = git("remote", "-v").stdout.strip()
    add(True, "远程配置（提示）", remotes.splitlines()[0] if remotes else "未配置 origin（需提供 repo_url）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=".")
    ap.add_argument("--site", default="docs")
    ap.add_argument("--require-git", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    site = a.site if os.path.isabs(a.site) else os.path.join(project, a.site)
    if not os.path.isdir(site):
        print(f"FAIL  站点目录不存在: {site}")
        return 1
    check_files(site)
    check_archive(site)
    check_forbidden(site, project)
    check_html_structure(site, "index.html")
    rels = ["archive.html"]
    issues_dir = os.path.join(site, "issues")
    if os.path.isdir(issues_dir):
        rels += [f"issues/{f}" for f in sorted(os.listdir(issues_dir)) if f.endswith(".html")]
    for rel in rels:
        check_links(site, rel)
    for rel in ["index.html"] + [x for x in rels if x.startswith("issues/")]:
        check_html_structure(site, rel)
    check_visit_counter(site, project)
    check_workflow(project)
    check_syntax(project)
    if a.require_git:
        check_git(project)
    fails = [r for r in results if not r[0]]
    if a.json:
        print(json.dumps([{"ok": ok, "name": n, "detail": d} for ok, n, d in results],
                         ensure_ascii=False, indent=1))
    else:
        for ok, n, d in results:
            print(f"[{'PASS' if ok else 'FAIL'}] {n}" + (f" — {d}" if d else ""))
        print(f"\n合计 {len(results)} 项，通过 {len(results) - len(fails)}，失败 {len(fails)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
