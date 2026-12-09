#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub Pages 个人论文精读图书馆增量构建脚本（Swiss Editorial 纯白极简画廊风）

特性：
- 自动将各分支 main.pdf 第 1 页高清渲染为 covers/<slug>.png 作为真实书架封面；
- 同一论文分支重新提交时自动覆盖更新 PDF、封面、页数、进度与时间；
- 不同论文分支推送时增量保留既有书目，并支持按分支/领域自动分组筛选与搜索。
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


def parse_learning_map(map_path):
    """统计 LEARNING_MAP.md 的知识点总数与掌握进度。"""
    if not map_path or not os.path.isfile(map_path):
        return None
    with open(map_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    total = len(re.findall(r"`\[(未测|薄弱|理解未推|已掌握)\]`", text))
    if total == 0:
        return None
    mastered = len(re.findall(r"`\[已掌握\]`", text))
    understood = len(re.findall(r"`\[理解未推\]`", text))
    return {"total": total, "mastered": mastered, "understood": understood}


def extract_group(branch):
    """
    从分支名推导书架分类：
    - paper/slam/fast-livo -> slam
    - paper/fast-livo      -> fast-livo
    """
    clean = branch.strip()
    if clean.startswith("paper/"):
        clean = clean[len("paper/"):]
    parts = [p for p in clean.split("/") if p]
    return parts[0] if parts else "general"


def render_cover_and_pages(pdf_path, cover_path):
    """渲染 PDF 第 1 页为高清封面图，并返回总页数。"""
    try:
        import pymupdf
        with pymupdf.open(pdf_path) as doc:
            pages = len(doc)
            if pages > 0:
                os.makedirs(os.path.dirname(cover_path), exist_ok=True)
                doc[0].get_pixmap(dpi=150, alpha=False).save(cover_path)
            return pages, True
    except Exception:
        return None, False


def render_html(books, repo_url="", github_profile=""):
    books_sorted = sorted(books, key=lambda x: x.get("updated_at", ""), reverse=True)
    books_json = json.dumps(books_sorted, ensure_ascii=False)

    profile_url = github_profile
    if not profile_url and repo_url:
        m = re.match(r"^(https?://github\.com/[^/]+)", repo_url.strip())
        if m:
            profile_url = m.group(1)

    github_btn = (
        f'<a class="gh-btn" href="{html.escape(profile_url)}" target="_blank" rel="noopener" aria-label="GitHub">'
        '<svg viewBox="0 0 16 16" width="15" height="15" fill="currentColor" aria-hidden="true">'
        '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 '
        '0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 '
        '1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 '
        '0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 '
        '1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 '
        '3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 '
        '8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>'
        '<span>GitHub</span></a>'
        if profile_url
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>paper-books · 论文精读讲义书架</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=JetBrains+Mono:wght@400;500&family=Noto+Serif+SC:wght@400;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg: #ffffff;
      --fg: #111111;
      --fg-2: #4a4a4a;
      --fg-3: #858585;
      --line: #e5e7eb;
      --line-strong: #111111;
      --track: #ebebeb;
      --ease: cubic-bezier(0.22, 1, 0.36, 1);
      --display: "Cormorant Garamond", "Georgia", "Times New Roman", serif;
      --serif-cn: "Noto Serif SC", "Songti SC", "SimSun", "STSong", serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    html {{ background: var(--bg); color: var(--fg); -webkit-font-smoothing: antialiased; }}
    body {{ margin: 0; font-family: var(--sans); line-height: 1.55; background: var(--bg); overflow-x: hidden; }}

    /* Fullscreen Dynamic Topology & 3D Geometry Background */
    #topoCanvas {{
      position: fixed; inset: 0; width: 100vw; height: 100vh;
      z-index: 0; pointer-events: none; display: block;
    }}

    .page {{
      position: relative; z-index: 1;
      width: min(94vw, 1480px); margin: 0 auto;
      padding: 2.6rem 1.25rem 5rem;
    }}

    /* Header */
    header {{
      display: flex; justify-content: space-between; align-items: flex-end;
      flex-wrap: wrap; gap: 1.25rem; padding-bottom: 1.35rem;
      border-bottom: 1px solid var(--line-strong);
      background: rgba(255, 255, 255, 0.68);
      backdrop-filter: blur(3px);
    }}
    .brand-row {{ display: flex; align-items: center; gap: 0.75rem; }}
    .brand-mark {{
      width: 26px; height: 26px; flex-shrink: 0; color: var(--fg);
      transition: transform 0.6s var(--ease);
    }}
    .brand:hover .brand-mark {{ transform: rotate(90deg); }}
    .brand h1 {{
      margin: 0; font-family: var(--display); font-size: 2.45rem; font-weight: 600;
      letter-spacing: 0.01em; line-height: 1.05;
    }}
    .header-meta {{ display: flex; align-items: center; gap: 1.1rem; font-size: 0.84rem; color: var(--fg-2); }}
    .count-pill {{ font-family: var(--mono); color: var(--fg-3); }}
    .gh-btn {{
      display: inline-flex; align-items: center; gap: 0.45rem;
      padding: 0.42rem 0.85rem; border: 1px solid var(--fg); border-radius: 2px;
      background: #ffffff; color: var(--fg); text-decoration: none;
      font-family: var(--mono); font-size: 0.8rem; line-height: 1;
      transition: background 0.24s var(--ease), color 0.24s var(--ease), transform 0.24s var(--ease);
    }}
    .gh-btn:hover {{ background: var(--fg); color: #ffffff; transform: translateY(-1px); }}

    /* Toolbar: Tabs + Search */
    .toolbar {{
      display: flex; justify-content: space-between; align-items: center;
      flex-wrap: wrap; gap: 1rem; padding: 1.15rem 0 1.85rem;
    }}
    .tabs {{ display: flex; align-items: center; flex-wrap: wrap; gap: 0.25rem 1.4rem; }}
    .tab {{
      appearance: none; background: none; border: none; padding: 0.35rem 0; cursor: pointer;
      font-family: var(--mono); font-size: 0.84rem; color: var(--fg-3); position: relative;
      transition: color 0.25s var(--ease);
    }}
    .tab::after {{
      content: ""; position: absolute; left: 0; right: 0; bottom: -1px; height: 1.5px;
      background: var(--fg); transform: scaleX(0); transform-origin: left;
      transition: transform 0.32s var(--ease);
    }}
    .tab:hover {{ color: var(--fg); }}
    .tab.active {{ color: var(--fg); font-weight: 600; }}
    .tab.active::after {{ transform: scaleX(1); }}

    .search-box {{ position: relative; width: 240px; max-width: 100%; }}
    .search-box input {{
      width: 100%; border: none; border-bottom: 1px solid var(--line); background: rgba(255, 255, 255, 0.72);
      padding: 0.35rem 0.25rem; font-size: 0.86rem; color: var(--fg); outline: none;
      font-family: var(--sans); transition: border-color 0.28s var(--ease), background 0.28s var(--ease);
    }}
    .search-box input::placeholder {{ color: var(--fg-3); }}
    .search-box input:focus {{ border-bottom-color: var(--fg); background: #ffffff; }}

    /* Wide Swiss Gallery Grid */
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(245px, 1fr));
      gap: 2.4rem 1.85rem;
    }}

    .book {{
      display: flex; flex-direction: column;
      background: rgba(255, 255, 255, 0.84);
      backdrop-filter: blur(3px);
      padding: 0.75rem;
      border: 1px solid rgba(229, 231, 235, 0.75);
      opacity: 0; transform: translateY(10px);
      animation: fadeUp 0.48s var(--ease) forwards;
      transition: border-color 0.32s var(--ease), background 0.32s var(--ease);
    }}
    .book:hover {{
      background: rgba(255, 255, 255, 0.96);
      border-color: var(--fg);
    }}
    @keyframes fadeUp {{
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    .cover-link {{
      display: block; position: relative; aspect-ratio: 210 / 297;
      background: #fafafa; border: 1px solid var(--line); overflow: hidden;
      text-decoration: none;
      transition: transform 0.38s var(--ease), border-color 0.32s var(--ease);
    }}
    .cover-link img {{
      width: 100%; height: 100%; object-fit: cover; display: block;
      transition: transform 0.55s var(--ease);
    }}
    .cover-fallback {{
      width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
      padding: 1.5rem; text-align: center; color: var(--fg-2); font-size: 0.95rem;
    }}
    .cover-overlay {{
      position: absolute; left: 0; right: 0; bottom: 0;
      padding: 0.6rem 0.85rem; background: rgba(255, 255, 255, 0.94);
      border-top: 1px solid var(--line);
      display: flex; justify-content: space-between; align-items: center;
      font-family: var(--mono); font-size: 0.76rem; color: var(--fg);
      transform: translateY(100%); opacity: 0;
      transition: transform 0.32s var(--ease), opacity 0.26s var(--ease);
    }}
    .book:hover .cover-link {{ transform: translateY(-3px); border-color: var(--fg); }}
    .book:hover .cover-link img {{ transform: scale(1.018); }}
    .book:hover .cover-overlay {{ transform: translateY(0); opacity: 1; }}

    .info {{ padding-top: 0.85rem; display: flex; flex-direction: column; gap: 0.32rem; flex: 1; }}
    .branch-tag {{
      font-family: var(--mono); font-size: 0.72rem; color: var(--fg-3);
      letter-spacing: 0.01em;
    }}
    .book-title {{
      margin: 0; font-family: var(--serif-cn); font-size: 1.02rem; font-weight: 600;
      line-height: 1.45; letter-spacing: 0.01em;
    }}
    .book-title a {{
      color: var(--fg); text-decoration: none;
      transition: opacity 0.2s var(--ease);
    }}
    .book-title a:hover {{ opacity: 0.65; }}
    .book-sub {{
      margin: 0; font-family: var(--serif-cn); font-size: 0.82rem; color: var(--fg-2); line-height: 1.5;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
    }}

    .progress-wrap {{ margin-top: 0.45rem; }}
    .progress-bar {{ height: 2px; background: var(--track); width: 100%; overflow: hidden; }}
    .progress-fill {{ height: 100%; background: var(--fg); transition: width 0.5s var(--ease); }}
    .progress-label {{
      margin-top: 0.25rem; font-family: var(--mono); font-size: 0.7rem; color: var(--fg-3);
      display: flex; justify-content: space-between;
    }}

    .foot {{
      margin-top: auto; padding-top: 0.6rem; border-top: 1px solid #f2f2f2;
      display: flex; justify-content: space-between; align-items: center;
      font-family: var(--mono); font-size: 0.73rem; color: var(--fg-3);
    }}
    .dl-link {{
      color: var(--fg-2); text-decoration: none;
      transition: color 0.2s var(--ease);
    }}
    .dl-link:hover {{ color: var(--fg); }}

    .empty {{ grid-column: 1 / -1; padding: 4rem 0; text-align: center; color: var(--fg-3); font-size: 0.92rem; }}

    @media (prefers-reduced-motion: reduce) {{
      .book, .cover-link, .cover-link img, .cover-overlay, .tab::after {{
        animation: none !important; transition: none !important; opacity: 1 !important; transform: none !important;
      }}
    }}
    @media (max-width: 600px) {{
      .page {{ padding: 2rem 1.15rem 3.5rem; }}
      .grid {{ grid-template-columns: repeat(2, 1fr); gap: 1.8rem 1rem; }}
      .search-box {{ width: 100%; }}
    }}
  </style>
</head>
<body>
  <canvas id="topoCanvas" aria-hidden="true"></canvas>
  <div class="page">
    <header>
      <div class="brand">
        <div class="brand-row">
          <h1>paper-books</h1>
          <svg class="brand-mark" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.15" aria-hidden="true">
            <polygon points="14,2 25,8.5 25,19.5 14,26 3,19.5 3,8.5" />
            <polyline points="3,8.5 14,14.5 25,8.5" />
            <line x1="14" y1="14.5" x2="14" y2="26" />
            <circle cx="14" cy="14.5" r="1.4" fill="currentColor" />
          </svg>
        </div>
      </div>
      <div class="header-meta">
        <span class="count-pill" id="countPill"></span>
        {github_btn}
      </div>
    </header>

    <div class="toolbar">
      <nav class="tabs" id="tabs" aria-label="Branch shelves"></nav>
      <div class="search-box">
        <input id="searchInput" type="search" placeholder="筛选书名或分支..." autocomplete="off" />
      </div>
    </div>

    <main class="grid" id="grid"></main>
  </div>

  <script>
    const BOOKS = {books_json};
    let activeGroup = "all";
    let query = "";

    const tabsEl = document.getElementById("tabs");
    const gridEl = document.getElementById("grid");
    const countEl = document.getElementById("countPill");
    const searchEl = document.getElementById("searchInput");

    function esc(str) {{
      return String(str || "").replace(/[&<>"']/g, s => ({{ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }}[s]));
    }}

    function renderTabs() {{
      const groups = ["all", ...Array.from(new Set(BOOKS.map(b => b.group || b.branch)))];
      tabsEl.innerHTML = groups.map(g => {{
        const label = g === "all" ? `All (${{BOOKS.length}})` : g;
        const cls = g === activeGroup ? "tab active" : "tab";
        return `<button class="${{cls}}" data-group="${{esc(g)}}">${{esc(label)}}</button>`;
      }}).join("");
      tabsEl.querySelectorAll(".tab").forEach(btn => {{
        btn.addEventListener("click", () => {{
          activeGroup = btn.dataset.group;
          renderTabs();
          renderGrid();
        }});
      }});
    }}

    function renderGrid() {{
      const q = query.trim().toLowerCase();
      const filtered = BOOKS.filter(b => {{
        const matchGroup = activeGroup === "all" || (b.group || b.branch) === activeGroup;
        const hay = `${{b.title}} ${{b.subtitle}} ${{b.branch}} ${{b.slug}}`.toLowerCase();
        return matchGroup && (!q || hay.includes(q));
      }});

      countEl.textContent = `${{filtered.length}} / ${{BOOKS.length}} volumes`;
      if (!filtered.length) {{
        gridEl.innerHTML = `<div class="empty">未找到匹配的论文讲义</div>`;
        return;
      }}

      gridEl.innerHTML = filtered.map((b, idx) => {{
        const pages = b.pages ? `${{b.pages}}p` : "PDF";
        const dateOnly = (b.updated_at || "").split(" ")[0];
        const coverHtml = b.cover
          ? `<img src="${{esc(b.cover)}}" alt="${{esc(b.title)}}" loading="lazy" />`
          : `<div class="cover-fallback">${{esc(b.title)}}</div>`;

        let progressHtml = "";
        if (b.learning && b.learning.total > 0) {{
          const done = b.learning.mastered + b.learning.understood;
          const pct = Math.round((done / b.learning.total) * 100);
          progressHtml = `
            <div class="progress-wrap">
              <div class="progress-bar"><div class="progress-fill" style="width:${{pct}}%"></div></div>
              <div class="progress-label"><span>PROGRESS</span><span>${{done}}/${{b.learning.total}}</span></div>
            </div>`;
        }}

        return `
          <article class="book" style="animation-delay:${{Math.min(idx * 45, 360)}}ms">
            <a class="cover-link" href="${{esc(b.pdf)}}" target="_blank" rel="noopener">
              ${{coverHtml}}
              <div class="cover-overlay"><span>READ PDF</span><span>↗</span></div>
            </a>
            <div class="info">
              <div class="branch-tag">${{esc(b.branch)}}</div>
              <h2 class="book-title"><a href="${{esc(b.pdf)}}" target="_blank" rel="noopener">${{esc(b.title)}}</a></h2>
              ${{b.subtitle ? `<p class="book-sub">${{esc(b.subtitle)}}</p>` : ""}}
              ${{progressHtml}}
              <div class="foot">
                <span>${{esc(pages)}} · ${{esc(dateOnly)}}</span>
                <a class="dl-link" href="${{esc(b.pdf)}}" download>Download ↓</a>
              </div>
            </div>
          </article>`;
      }}).join("");
    }}

    searchEl.addEventListener("input", e => {{
      query = e.target.value;
      renderGrid();
    }});

    renderTabs();
    renderGrid();

    /* === Rich Interactive 3D Polyhedra, Manifold Contours, Topology Mesh & Trail === */
    (() => {{
      const canvas = document.getElementById("topoCanvas");
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

      // 3D Platonic Solid definitions (normalized vertices + edge index pairs)
      const PHI = (1 + Math.sqrt(5)) / 2;
      const SOLIDS = {{
        tetra: {{
          v: [[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],
          e: [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]]
        }},
        cube: {{
          v: [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],
          e: [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]]
        }},
        octa: {{
          v: [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],
          e: [[0,2],[0,3],[0,4],[0,5],[1,2],[1,3],[1,4],[1,5],[2,4],[4,3],[3,5],[5,2]]
        }},
        icosa: (() => {{
          const raw = [
            [-1,PHI,0],[1,PHI,0],[-1,-PHI,0],[1,-PHI,0],
            [0,-1,PHI],[0,1,PHI],[0,-1,-PHI],[0,1,-PHI],
            [PHI,0,-1],[PHI,0,1],[-PHI,0,-1],[-PHI,0,1]
          ].map(p => {{
            const l = Math.hypot(p[0], p[1], p[2]);
            return [p[0]/l, p[1]/l, p[2]/l];
          }});
          const edges = [];
          for (let i = 0; i < raw.length; i++) {{
            for (let j = i + 1; j < raw.length; j++) {{
              const d = Math.hypot(raw[i][0]-raw[j][0], raw[i][1]-raw[j][1], raw[i][2]-raw[j][2]);
              if (d < 1.15) edges.push([i, j]);
            }}
          }}
          return {{ v: raw, e: edges }};
        }})()
      }};
      const SOLID_KEYS = ["tetra", "cube", "octa", "icosa"];

      let W = 0, H = 0, dpr = 1, tick = 0;
      let nodes = [];
      let solids = [];
      let dials = [];
      let anchors = [];
      let pulses = [];
      let trail = [];
      let sparks = [];
      const pointer = {{ x: -9999, y: -9999, vx: 0, vy: 0, active: false }};

      function resize() {{
        dpr = Math.min(window.devicePixelRatio || 1, 2);
        W = window.innerWidth;
        H = window.innerHeight;
        canvas.width = Math.floor(W * dpr);
        canvas.height = Math.floor(H * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        initField();
      }}

      function initField() {{
        // 1. Dense topology nodes (110 - 155)
        const count = Math.max(95, Math.min(155, Math.floor((W * H) / 10500)));
        nodes = Array.from({{ length: count }}, () => {{
          const speed = 0.24 + Math.random() * 0.36;
          const ang = Math.random() * Math.PI * 2;
          return {{
            x: Math.random() * W,
            y: Math.random() * H,
            vx: Math.cos(ang) * speed,
            vy: Math.sin(ang) * speed,
            bvx: Math.cos(ang) * speed,
            bvy: Math.sin(ang) * speed,
            r: 1.25 + Math.random() * 1.45
          }};
        }});

        // 2. 3D rotating Platonic solids (10 - 18)
        const sCount = Math.max(10, Math.min(18, Math.floor((W * H) / 95000)));
        solids = Array.from({{ length: sCount }}, (_, i) => ({{
          kind: SOLID_KEYS[i % SOLID_KEYS.length],
          x: Math.random() * W,
          y: Math.random() * H,
          vx: (Math.random() - 0.5) * 0.22,
          vy: (Math.random() - 0.5) * 0.22,
          scale: 28 + Math.random() * 44,
          rx: Math.random() * Math.PI * 2,
          ry: Math.random() * Math.PI * 2,
          rz: Math.random() * Math.PI * 2,
          vrx: (Math.random() - 0.5) * 0.008,
          vry: (Math.random() - 0.5) * 0.009,
          vrz: (Math.random() - 0.5) * 0.006
        }}));

        // 3. Precision survey dial rings
        const dCount = Math.max(4, Math.min(8, Math.floor(W / 240)));
        dials = Array.from({{ length: dCount }}, () => ({{
          x: Math.random() * W,
          y: Math.random() * H,
          r: 55 + Math.random() * 85,
          angle: Math.random() * Math.PI * 2,
          spin: (Math.random() < 0.5 ? -1 : 1) * (0.0012 + Math.random() * 0.0022),
          ticks: 16 + Math.floor(Math.random() * 16)
        }}));

        // 4. Subtle cross-hair coordinate anchors
        const aCount = Math.max(14, Math.min(28, Math.floor((W * H) / 65000)));
        anchors = Array.from({{ length: aCount }}, () => ({{
          x: Math.random() * W,
          y: Math.random() * H,
          size: 4 + Math.random() * 3.5
        }}));
      }}

      function project3D(pt, rx, ry, rz, scale, cx, cy) {{
        let [x, y, z] = pt;
        const cx1 = Math.cos(rx), sx1 = Math.sin(rx);
        let y1 = y * cx1 - z * sx1, z1 = y * sx1 + z * cx1;
        y = y1; z = z1;
        const cy1 = Math.cos(ry), sy1 = Math.sin(ry);
        let x1 = x * cy1 + z * sy1; z1 = -x * sy1 + z * cy1;
        x = x1; z = z1;
        const cz1 = Math.cos(rz), sz1 = Math.sin(rz);
        x1 = x * cz1 - y * sz1; y1 = x * sz1 + y * cz1;
        x = x1; y = y1;
        const persp = 3.2 / (3.2 - z * 0.65);
        return [cx + x * scale * persp, cy + y * scale * persp, z];
      }}

      function drawPolygon(cx, cy, r, sides, angle, strokeStyle, lineWidth) {{
        ctx.beginPath();
        for (let i = 0; i < sides; i++) {{
          const a = angle + (i * Math.PI * 2) / sides;
          const px = cx + Math.cos(a) * r;
          const py = cy + Math.sin(a) * r;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }}
        ctx.closePath();
        ctx.strokeStyle = strokeStyle;
        ctx.lineWidth = lineWidth;
        ctx.stroke();
      }}

      window.addEventListener("pointermove", e => {{
        pointer.vx = e.clientX - pointer.x;
        pointer.vy = e.clientY - pointer.y;
        pointer.x = e.clientX;
        pointer.y = e.clientY;
        pointer.active = true;
        trail.push({{ x: e.clientX, y: e.clientY, life: 1.0 }});
        if (trail.length > 30) trail.shift();
        if (Math.hypot(pointer.vx, pointer.vy) > 6 && sparks.length < 36) {{
          sparks.push({{
            x: e.clientX + (Math.random() - 0.5) * 10,
            y: e.clientY + (Math.random() - 0.5) * 10,
            vx: -pointer.vx * 0.04 + (Math.random() - 0.5) * 0.6,
            vy: -pointer.vy * 0.04 + (Math.random() - 0.5) * 0.6,
            r: 1.8 + Math.random() * 2.2,
            life: 1.0
          }});
        }}
      }}, {{ passive: true }});

      window.addEventListener("pointerleave", () => {{
        pointer.active = false;
      }});

      window.addEventListener("pointerdown", e => {{
        const cx = e.clientX, cy = e.clientY;
        pulses.push({{
          x: cx, y: cy, r: 8, maxR: Math.max(280, Math.min(W, H) * 0.48),
          life: 1.0, sides: 3 + Math.floor(Math.random() * 4), angle: Math.random() * Math.PI
        }});
        for (const n of nodes) {{
          const dx = n.x - cx, dy = n.y - cy;
          const dist = Math.hypot(dx, dy);
          if (dist > 1 && dist < 270) {{
            const force = (1 - dist / 270) * 6.2;
            n.vx += (dx / dist) * force;
            n.vy += (dy / dist) * force;
          }}
        }}
        for (const s of solids) {{
          const dx = s.x - cx, dy = s.y - cy;
          const dist = Math.hypot(dx, dy);
          if (dist > 1 && dist < 360) {{
            const force = (1 - dist / 360) * 2.8;
            s.vx += (dx / dist) * force;
            s.vy += (dy / dist) * force;
            s.vrx += (Math.random() - 0.5) * 0.08;
            s.vry += (Math.random() - 0.5) * 0.08;
          }}
        }}
      }}, {{ passive: true }});

      function step() {{
        tick += 0.008;
        ctx.clearRect(0, 0, W, H);
        const linkDist = Math.min(175, Math.max(125, W * 0.115));
        const pointerDist = 190;

        // Layer 1: Manifold contour curves (reacting softly to pointer)
        const linesCount = 6;
        for (let k = 0; k < linesCount; k++) {{
          const baseY = (H / (linesCount + 1)) * (k + 1);
          ctx.beginPath();
          const stepX = 28;
          for (let x = -stepX; x <= W + stepX; x += stepX) {{
            let y = baseY
              + Math.sin(x * 0.0042 + tick * (0.9 + k * 0.12) + k * 1.3) * 22
              + Math.cos(x * 0.009 - tick * 0.65 + k) * 9;
            if (pointer.active) {{
              const dx = x - pointer.x, dy = y - pointer.y;
              const d = Math.hypot(dx, dy);
              if (d < 190) {{
                const push = Math.exp(-(d * d) / 11000) * 34;
                y += (dy >= 0 ? push : -push);
              }}
            }}
            if (x <= 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }}
          ctx.strokeStyle = "rgba(17,17,17,0.065)";
          ctx.lineWidth = 0.8;
          ctx.stroke();
        }}

        // Layer 2: Precision survey dial rings & coordinate crosshairs
        for (const d of dials) {{
          if (!reducedMotion) d.angle += d.spin;
          let alpha = 0.075;
          if (pointer.active) {{
            const dist = Math.hypot(d.x - pointer.x, d.y - pointer.y);
            if (dist < 240) alpha += (1 - dist / 240) * 0.12;
          }}
          ctx.save();
          ctx.translate(d.x, d.y);
          ctx.rotate(d.angle);
          ctx.beginPath();
          ctx.setLineDash([4, 6]);
          ctx.arc(0, 0, d.r, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(17,17,17,${{alpha.toFixed(3)}})`;
          ctx.lineWidth = 0.75;
          ctx.stroke();
          ctx.setLineDash([]);
          for (let i = 0; i < d.ticks; i++) {{
            const a = (i * Math.PI * 2) / d.ticks;
            const r0 = d.r - 4, r1 = d.r + (i % 4 === 0 ? 5 : 2);
            ctx.beginPath();
            ctx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0);
            ctx.lineTo(Math.cos(a) * r1, Math.sin(a) * r1);
            ctx.strokeStyle = `rgba(17,17,17,${{(alpha * 0.9).toFixed(3)}})`;
            ctx.lineWidth = 0.65;
            ctx.stroke();
          }}
          ctx.restore();
        }}

        for (const a of anchors) {{
          let alpha = 0.13;
          if (pointer.active) {{
            const dist = Math.hypot(a.x - pointer.x, a.y - pointer.y);
            if (dist < 180) alpha += (1 - dist / 180) * 0.25;
          }}
          ctx.beginPath();
          ctx.moveTo(a.x - a.size, a.y); ctx.lineTo(a.x + a.size, a.y);
          ctx.moveTo(a.x, a.y - a.size); ctx.lineTo(a.x, a.y + a.size);
          ctx.strokeStyle = `rgba(17,17,17,${{alpha.toFixed(3)}})`;
          ctx.lineWidth = 0.7;
          ctx.stroke();
        }}

        // Layer 3: Real 3D rotating Platonic solids
        for (const s of solids) {{
          if (!reducedMotion) {{
            s.x += s.vx; s.y += s.vy;
            s.rx += s.vrx; s.ry += s.vry; s.rz += s.vrz;
            s.vx *= 0.99; s.vy *= 0.99;
            s.vrx *= 0.988; s.vry *= 0.988;
            if (Math.abs(s.vrx) < 0.003) s.vrx += (s.vrx >= 0 ? 0.00025 : -0.00025);
            if (Math.abs(s.vry) < 0.0035) s.vry += (s.vry >= 0 ? 0.00025 : -0.00025);
            if (s.x < -80) s.x = W + 80;
            if (s.x > W + 80) s.x = -80;
            if (s.y < -80) s.y = H + 80;
            if (s.y > H + 80) s.y = -80;
          }}
          let boost = 0;
          if (pointer.active) {{
            const dx = s.x - pointer.x, dy = s.y - pointer.y;
            const dist = Math.hypot(dx, dy);
            if (dist < 240) {{
              const k = 1 - dist / 240;
              boost = k * 0.16;
              if (!reducedMotion) {{
                s.rx += k * 0.022;
                s.ry += k * 0.026;
                if (dist > 1) {{
                  s.vx += (dx / dist) * k * 0.08;
                  s.vy += (dy / dist) * k * 0.08;
                }}
              }}
            }}
          }}
          const def = SOLIDS[s.kind];
          const proj = def.v.map(pt => project3D(pt, s.rx, s.ry, s.rz, s.scale, s.x, s.y));
          for (const [i, j] of def.e) {{
            const p1 = proj[i], p2 = proj[j];
            const depth = ((p1[2] + p2[2]) * 0.5 + 1.5) / 3.0;
            const alpha = Math.max(0.05, Math.min(0.42, 0.08 + depth * 0.11 + boost));
            ctx.beginPath();
            ctx.moveTo(p1[0], p1[1]);
            ctx.lineTo(p2[0], p2[1]);
            ctx.strokeStyle = `rgba(17,17,17,${{alpha.toFixed(3)}})`;
            ctx.lineWidth = 0.75 + depth * 0.4;
            ctx.stroke();
          }}
          for (const p of proj) {{
            ctx.beginPath();
            ctx.arc(p[0], p[1], 1.35, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(17,17,17,${{(0.18 + boost * 1.1).toFixed(3)}})`;
            ctx.fill();
          }}
        }}

        // Layer 4: Dense topology network & triangular facets
        for (const n of nodes) {{
          if (!reducedMotion) {{
            if (pointer.active) {{
              const dx = n.x - pointer.x, dy = n.y - pointer.y;
              const d = Math.hypot(dx, dy);
              if (d > 1 && d < pointerDist) {{
                const f = (1 - d / pointerDist) * 0.22;
                n.vx += (dx / d) * f;
                n.vy += (dy / d) * f;
              }}
            }}
            n.vx += (n.bvx - n.vx) * 0.024;
            n.vy += (n.bvy - n.vy) * 0.024;
            n.x += n.vx;
            n.y += n.vy;
            if (n.x < 0 || n.x > W) {{ n.vx *= -1; n.bvx *= -1; n.x = Math.max(0, Math.min(W, n.x)); }}
            if (n.y < 0 || n.y > H) {{ n.vy *= -1; n.bvy *= -1; n.y = Math.max(0, Math.min(H, n.y)); }}
          }}
        }}

        for (let i = 0; i < nodes.length; i++) {{
          const a = nodes[i];
          const near = [];
          for (let j = i + 1; j < nodes.length; j++) {{
            const b = nodes[j];
            const d = Math.hypot(a.x - b.x, a.y - b.y);
            if (d < linkDist) {{
              const t = 1 - d / linkDist;
              let boost = 0;
              if (pointer.active) {{
                const md = Math.hypot((a.x + b.x) * 0.5 - pointer.x, (a.y + b.y) * 0.5 - pointer.y);
                if (md < 190) boost = (1 - md / 190) * 0.18;
              }}
              ctx.beginPath();
              ctx.moveTo(a.x, a.y);
              ctx.lineTo(b.x, b.y);
              ctx.strokeStyle = `rgba(17,17,17,${{(t * 0.145 + boost).toFixed(3)}})`;
              ctx.lineWidth = 0.78;
              ctx.stroke();
              if (near.length < 2) near.push(b);
            }}
          }}
          if (near.length === 2) {{
            const d2 = Math.hypot(near[0].x - near[1].x, near[0].y - near[1].y);
            if (d2 < linkDist * 0.94) {{
              let fillAlpha = 0.02;
              if (pointer.active) {{
                const cx = (a.x + near[0].x + near[1].x) / 3;
                const cy = (a.y + near[0].y + near[1].y) / 3;
                const pd = Math.hypot(cx - pointer.x, cy - pointer.y);
                if (pd < 200) fillAlpha += (1 - pd / 200) * 0.045;
              }}
              ctx.beginPath();
              ctx.moveTo(a.x, a.y);
              ctx.lineTo(near[0].x, near[0].y);
              ctx.lineTo(near[1].x, near[1].y);
              ctx.closePath();
              ctx.fillStyle = `rgba(17,17,17,${{fillAlpha.toFixed(3)}})`;
              ctx.fill();
            }}
          }}
        }}

        // Layer 5: Pointer magnetic tethers + nodes
        for (const n of nodes) {{
          let nodeAlpha = 0.25;
          if (pointer.active) {{
            const d = Math.hypot(n.x - pointer.x, n.y - pointer.y);
            if (d < pointerDist) {{
              const t = 1 - d / pointerDist;
              nodeAlpha += t * 0.48;
              ctx.beginPath();
              ctx.moveTo(pointer.x, pointer.y);
              ctx.lineTo(n.x, n.y);
              ctx.strokeStyle = `rgba(17,17,17,${{(t * 0.28).toFixed(3)}})`;
              ctx.lineWidth = 0.88;
              ctx.stroke();
            }}
          }}
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(17,17,17,${{nodeAlpha.toFixed(3)}})`;
          ctx.fill();
        }}

        // Layer 6: Click multi-ring geometric shockwaves
        for (let i = pulses.length - 1; i >= 0; i--) {{
          const p = pulses[i];
          p.r += (p.maxR - p.r) * 0.082 + 2.4;
          p.life -= 0.02;
          p.angle += 0.018;
          if (p.life <= 0) {{ pulses.splice(i, 1); continue; }}
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(17,17,17,${{(p.life * 0.3).toFixed(3)}})`;
          ctx.lineWidth = 1.05;
          ctx.stroke();
          drawPolygon(p.x, p.y, p.r * 0.68, p.sides, p.angle, `rgba(17,17,17,${{(p.life * 0.22).toFixed(3)}})`, 0.85);
          drawPolygon(p.x, p.y, p.r * 0.38, p.sides + 1, -p.angle * 1.3, `rgba(17,17,17,${{(p.life * 0.16).toFixed(3)}})`, 0.7);
        }}

        // Layer 7: Tapering ink pointer trail + hollow geometric sparks
        if (trail.length > 1) {{
          for (let i = 1; i < trail.length; i++) {{
            const p0 = trail[i - 1], p1 = trail[i];
            const ratio = i / trail.length;
            ctx.beginPath();
            ctx.moveTo(p0.x, p0.y);
            ctx.lineTo(p1.x, p1.y);
            ctx.strokeStyle = `rgba(17,17,17,${{(p1.life * ratio * 0.42).toFixed(3)}})`;
            ctx.lineWidth = Math.max(0.55, ratio * 2.4);
            ctx.lineCap = "round";
            ctx.stroke();
          }}
        }}
        for (let i = trail.length - 1; i >= 0; i--) {{
          trail[i].life -= 0.05;
          if (trail[i].life <= 0) trail.splice(i, 1);
        }}
        for (let i = sparks.length - 1; i >= 0; i--) {{
          const sp = sparks[i];
          sp.x += sp.vx; sp.y += sp.vy; sp.life -= 0.035;
          if (sp.life <= 0) {{ sparks.splice(i, 1); continue; }}
          ctx.beginPath();
          ctx.arc(sp.x, sp.y, sp.r, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(17,17,17,${{(sp.life * 0.35).toFixed(3)}})`;
          ctx.lineWidth = 0.8;
          ctx.stroke();
        }}

        if (!reducedMotion) requestAnimationFrame(step);
      }}

      resize();
      window.addEventListener("resize", resize);
      step();
    }})();
  </script>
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
    parser.add_argument("--learning-map", default="LEARNING_MAP.md", help="LEARNING_MAP.md 路径")
    parser.add_argument("--commit", default="", help="提交短 SHA")
    parser.add_argument("--repo-url", default="", help="GitHub 仓库地址")
    args = parser.parse_args()

    pdfs_dir = os.path.join(args.site_dir, "pdfs")
    covers_dir = os.path.join(args.site_dir, "covers")
    os.makedirs(pdfs_dir, exist_ok=True)
    os.makedirs(covers_dir, exist_ok=True)

    dst_pdf = os.path.join(pdfs_dir, f"{args.slug}.pdf")
    shutil.copy2(args.pdf, dst_pdf)

    cover_path = os.path.join(covers_dir, f"{args.slug}.png")
    pages, has_cover = render_cover_and_pages(dst_pdf, cover_path)

    meta_path = os.path.join(args.site_dir, "books.json")
    books = []
    if os.path.isfile(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            books = json.load(f)

    title, subtitle = parse_tex_metadata(args.tex)
    learning = parse_learning_map(args.learning_map)
    tz_cn = datetime.timezone(datetime.timedelta(hours=8))
    now_str = datetime.datetime.now(tz_cn).strftime("%Y-%m-%d %H:%M CST")

    entry = {
        "slug": args.slug,
        "branch": args.branch,
        "group": extract_group(args.branch),
        "title": title or args.slug,
        "subtitle": subtitle,
        "pdf": f"pdfs/{args.slug}.pdf",
        "cover": f"covers/{args.slug}.png" if has_cover else "",
        "pages": pages,
        "size_kb": round(os.path.getsize(dst_pdf) / 1024.0, 1),
        "learning": learning,
        "commit": args.commit[:7],
        "updated_at": now_str,
    }

    # 同一 slug 覆盖更新，其他 slug 保持不变
    books = [b for b in books if b.get("slug") != args.slug]
    books.append(entry)

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(books, f, ensure_ascii=False, indent=2)

    with open(os.path.join(args.site_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_html(books, args.repo_url))

    open(os.path.join(args.site_dir, ".nojekyll"), "a").close()
    print(f"书架已更新：{args.slug} ({pages} 页, 封面={'OK' if has_cover else 'NONE'}) -> {args.site_dir}")


if __name__ == "__main__":
    main()
