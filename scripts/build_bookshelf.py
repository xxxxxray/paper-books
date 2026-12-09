#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub Pages 个人论文精读图书馆增量构建脚本

特性：
- 同一论文（相同 slug）重新提交时，自动覆盖更新 PDF、页数、书名与更新时间；
- 不同论文分支（不同 slug）推送时，增量保留既有书目，自动汇总在同一书架首页。
"""

import argparse
import datetime
import html
import json
import os
import re
import shutil


def parse_tex_metadata(tex_path):
    title, subtitle = "", ""
    if os.path.isfile(tex_path):
        with open(tex_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        m1 = re.search(r"\\title\{([^}]+)\}", content)
        m2 = re.search(r"\\subtitle\{([^}]+)\}", content)
        if m1:
            title = m1.group(1).strip()
        if m2:
            subtitle = m2.group(1).strip()
    return title, subtitle


def count_pdf_pages(pdf_path):
    try:
        import pymupdf
        with pymupdf.open(pdf_path) as doc:
            return len(doc)
    except Exception:
        return None


def render_html(books, repo_url=""):
    cards = []
    for b in sorted(books, key=lambda x: x.get("updated_at", ""), reverse=True):
        title = html.escape(b.get("title") or b["slug"])
        subtitle = html.escape(b.get("subtitle") or "")
        branch = html.escape(b.get("branch") or "")
        pages = f"{b['pages']} 页" if b.get("pages") else "—"
        updated = html.escape(b.get("updated_at") or "")
        commit = html.escape(b.get("commit") or "")
        pdf_rel = html.escape(b["pdf"])
        size_kb = b.get("size_kb", 0)
        size_str = f"{size_kb / 1024:.2f} MB" if size_kb >= 1024 else f"{size_kb:.0f} KB"

        cards.append(f"""
        <article class="card">
          <div class="card-top">
            <span class="badge">{branch}</span>
            <span class="meta">{pages} · {size_str} · 更新于 {updated}</span>
          </div>
          <h2>{title}</h2>
          {"<p class='subtitle'>" + subtitle + "</p>" if subtitle else ""}
          <div class="actions">
            <a class="btn primary" href="{pdf_rel}" target="_blank" rel="noopener">在线阅读 PDF</a>
            <a class="btn" href="{pdf_rel}" download>下载 PDF</a>
            {f'<span class="commit">commit <code>{commit}</code></span>' if commit else ''}
          </div>
        </article>""")

    body_html = "\n".join(cards) if cards else '<p class="empty">暂未发布任何论文讲义。</p>'
    repo_link = f'<a href="{html.escape(repo_url)}" target="_blank" rel="noopener">GitHub 仓库</a>' if repo_url else ""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>论文精读讲义书架 · paper-books</title>
  <style>
    :root {{ --bg: #fafafa; --card: #ffffff; --fg: #141414; --muted: #595959; --border: #d9d9d9; --accent: #1f1f1f; }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; padding: 2.5rem 1.25rem 4rem; background: var(--bg); color: var(--fg);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      line-height: 1.6;
    }}
    .wrap {{ max-width: 860px; margin: 0 auto; }}
    header {{ border-bottom: 2px solid var(--fg); padding-bottom: 1rem; margin-bottom: 2rem; display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 0.75rem; }}
    header h1 {{ margin: 0; font-size: 1.65rem; letter-spacing: 0.02em; }}
    header p {{ margin: 0.35rem 0 0; color: var(--muted); font-size: 0.92rem; }}
    header a {{ color: var(--fg); text-decoration: none; border-bottom: 1px solid var(--fg); font-size: 0.9rem; }}
    .grid {{ display: grid; gap: 1.15rem; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-left: 3.5px solid var(--accent); border-radius: 3px; padding: 1.25rem 1.4rem; }}
    .card-top {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.5rem; }}
    .badge {{ background: var(--accent); color: #fff; font-size: 0.75rem; padding: 0.15rem 0.55rem; border-radius: 2px; font-family: ui-monospace, Consolas, monospace; }}
    .meta {{ color: var(--muted); font-size: 0.82rem; }}
    .card h2 {{ margin: 0.25rem 0 0.35rem; font-size: 1.2rem; }}
    .subtitle {{ margin: 0 0 0.9rem; color: var(--muted); font-size: 0.92rem; }}
    .actions {{ display: flex; align-items: center; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.85rem; }}
    .btn {{ display: inline-block; padding: 0.42rem 0.9rem; border: 1px solid var(--fg); border-radius: 2px; text-decoration: none; font-size: 0.88rem; color: var(--fg); background: #fff; }}
    .btn.primary {{ background: var(--fg); color: #fff; }}
    .btn:hover {{ opacity: 0.85; }}
    .commit {{ margin-left: auto; color: var(--muted); font-size: 0.8rem; }}
    .empty {{ color: var(--muted); text-align: center; padding: 3rem 0; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>论文精读讲义书架</h1>
        <p>不跳过推导，不悬空直觉 · GitHub Actions 自动编译与增量更新</p>
      </div>
      {repo_link}
    </header>
    <main class="grid">
      {body_html}
    </main>
  </div>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="更新 GitHub Pages 论文讲义书架")
    parser.add_argument("--site-dir", required=True, help="gh-pages 检出目录")
    parser.add_argument("--slug", required=True, help="论文唯一标识，如 fast-livo")
    parser.add_argument("--branch", required=True, help="来源分支，如 paper/fast-livo")
    parser.add_argument("--pdf", default="main.pdf", help="源 PDF 路径")
    parser.add_argument("--tex", default="main.tex", help="源 main.tex 路径")
    parser.add_argument("--commit", default="", help="提交短 SHA")
    parser.add_argument("--repo-url", default="", help="GitHub 仓库地址")
    args = parser.parse_args()

    pdfs_dir = os.path.join(args.site_dir, "pdfs")
    os.makedirs(pdfs_dir, exist_ok=True)

    dst_pdf = os.path.join(pdfs_dir, f"{args.slug}.pdf")
    shutil.copy2(args.pdf, dst_pdf)

    meta_path = os.path.join(args.site_dir, "books.json")
    books = []
    if os.path.isfile(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            books = json.load(f)

    title, subtitle = parse_tex_metadata(args.tex)
    pages = count_pdf_pages(dst_pdf)
    tz_cn = datetime.timezone(datetime.timedelta(hours=8))
    now_str = datetime.datetime.now(tz_cn).strftime("%Y-%m-%d %H:%M CST")

    entry = {
        "slug": args.slug,
        "branch": args.branch,
        "title": title or args.slug,
        "subtitle": subtitle,
        "pdf": f"pdfs/{args.slug}.pdf",
        "pages": pages,
        "size_kb": round(os.path.getsize(dst_pdf) / 1024.0, 1),
        "commit": args.commit[:7],
        "updated_at": now_str,
    }

    # 同一 slug 覆盖更新，其他 slug 保持不变
    books = [b for b in books if b.get("slug") != args.slug]
    books.append(entry)

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(books, f, ensure_ascii=False, indent=2)

    index_html = render_html(books, args.repo_url)
    with open(os.path.join(args.site_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)

    # 禁用 Jekyll 防止处理下划线文件
    open(os.path.join(args.site_dir, ".nojekyll"), "a").close()
    print(f"书架已更新：{args.slug} ({pages} 页) -> {args.site_dir}")


if __name__ == "__main__":
    main()
