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


def render_html(books, repo_url=""):
    books_sorted = sorted(books, key=lambda x: x.get("updated_at", ""), reverse=True)
    books_json = json.dumps(books_sorted, ensure_ascii=False)
    repo_link = (
        f'<a class="nav-link" href="{html.escape(repo_url)}" target="_blank" rel="noopener">Repository ↗</a>'
        if repo_url
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>paper-books · 论文精读讲义书架</title>
  <style>
    :root {{
      --bg: #ffffff;
      --fg: #111111;
      --fg-2: #525252;
      --fg-3: #8c8c8c;
      --line: #e5e7eb;
      --line-strong: #111111;
      --track: #efefef;
      --ease: cubic-bezier(0.22, 1, 0.36, 1);
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    html {{ background: var(--bg); color: var(--fg); -webkit-font-smoothing: antialiased; }}
    body {{ margin: 0; font-family: var(--sans); line-height: 1.55; background: var(--bg); overflow-x: hidden; }}

    /* Fullscreen Dynamic Topology & Geometry Background */
    #topoCanvas {{
      position: fixed; inset: 0; width: 100vw; height: 100vh;
      z-index: 0; pointer-events: none; display: block;
    }}

    .page {{
      position: relative; z-index: 1;
      width: min(94vw, 1480px); margin: 0 auto;
      padding: 2.75rem 1.25rem 5rem;
    }}

    /* Header */
    header {{
      display: flex; justify-content: space-between; align-items: flex-end;
      flex-wrap: wrap; gap: 1.25rem; padding-bottom: 1.35rem;
      border-bottom: 1px solid var(--line-strong);
      background: rgba(255, 255, 255, 0.72);
      backdrop-filter: blur(4px);
    }}
    .brand h1 {{
      margin: 0; font-size: 1.75rem; font-weight: 600; letter-spacing: -0.02em; line-height: 1.2;
    }}
    .brand p {{ margin: 0.45rem 0 0; color: var(--fg-2); font-size: 0.92rem; }}
    .header-meta {{ display: flex; align-items: center; gap: 1.25rem; font-size: 0.84rem; color: var(--fg-2); }}
    .count-pill {{ font-family: var(--mono); color: var(--fg-3); }}
    .nav-link {{
      color: var(--fg); text-decoration: none; font-family: var(--mono); font-size: 0.82rem;
      padding-bottom: 2px; border-bottom: 1px solid transparent;
      transition: border-color 0.25s var(--ease), opacity 0.25s var(--ease);
    }}
    .nav-link:hover {{ border-bottom-color: var(--fg); }}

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
      margin: 0; font-size: 0.98rem; font-weight: 600; line-height: 1.4; letter-spacing: -0.01em;
    }}
    .book-title a {{
      color: var(--fg); text-decoration: none;
      transition: opacity 0.2s var(--ease);
    }}
    .book-title a:hover {{ opacity: 0.65; }}
    .book-sub {{
      margin: 0; font-size: 0.82rem; color: var(--fg-2); line-height: 1.45;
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
        <h1>paper-books</h1>
        <p>论文精读讲义书架 · 不跳过推导，不悬空直觉</p>
      </div>
      <div class="header-meta">
        <span class="count-pill" id="countPill"></span>
        {repo_link}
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

    /* === Interactive Topology & Geometry Canvas + Smooth Pointer Trail === */
    (() => {{
      const canvas = document.getElementById("topoCanvas");
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

      let W = 0, H = 0, dpr = 1;
      let nodes = [];
      let polys = [];
      let pulses = [];
      let trail = [];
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
        const count = Math.max(36, Math.min(92, Math.floor((W * H) / 18000)));
        nodes = Array.from({{ length: count }}, () => {{
          const speed = 0.22 + Math.random() * 0.32;
          const ang = Math.random() * Math.PI * 2;
          return {{
            x: Math.random() * W,
            y: Math.random() * H,
            vx: Math.cos(ang) * speed,
            vy: Math.sin(ang) * speed,
            bvx: Math.cos(ang) * speed,
            bvy: Math.sin(ang) * speed,
            r: 1.2 + Math.random() * 1.4,
            phase: Math.random() * Math.PI * 2
          }};
        }});
        const polyCount = Math.max(5, Math.min(11, Math.floor(W / 170)));
        polys = Array.from({{ length: polyCount }}, (_, i) => ({{
          x: Math.random() * W,
          y: Math.random() * H,
          vx: (Math.random() - 0.5) * 0.16,
          vy: (Math.random() - 0.5) * 0.16,
          sides: 3 + (i % 4),
          radius: 34 + Math.random() * 56,
          angle: Math.random() * Math.PI * 2,
          spin: (Math.random() - 0.5) * 0.0045
        }}));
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
        if (trail.length > 26) trail.shift();
      }}, {{ passive: true }});

      window.addEventListener("pointerleave", () => {{
        pointer.active = false;
      }});

      window.addEventListener("pointerdown", e => {{
        const cx = e.clientX, cy = e.clientY;
        pulses.push({{
          x: cx, y: cy, r: 8, maxR: Math.max(240, Math.min(W, H) * 0.42),
          life: 1.0, sides: 3 + Math.floor(Math.random() * 4), angle: Math.random() * Math.PI
        }});
        for (const n of nodes) {{
          const dx = n.x - cx, dy = n.y - cy;
          const dist = Math.hypot(dx, dy);
          if (dist > 1 && dist < 240) {{
            const force = (1 - dist / 240) * 5.2;
            n.vx += (dx / dist) * force;
            n.vy += (dy / dist) * force;
          }}
        }}
        for (const p of polys) {{
          const dx = p.x - cx, dy = p.y - cy;
          const dist = Math.hypot(dx, dy);
          if (dist > 1 && dist < 300) {{
            const force = (1 - dist / 300) * 1.8;
            p.vx += (dx / dist) * force;
            p.vy += (dy / dist) * force;
            p.spin += (Math.random() - 0.5) * 0.02;
          }}
        }}
      }}, {{ passive: true }});

      function step() {{
        ctx.clearRect(0, 0, W, H);
        const linkDist = Math.min(185, Math.max(125, W * 0.13));
        const pointerDist = 175;

        // 1. Floating wireframe geometric polygons
        for (const p of polys) {{
          if (!reducedMotion) {{
            p.x += p.vx;
            p.y += p.vy;
            p.angle += p.spin;
            p.vx *= 0.992;
            p.vy *= 0.992;
            p.spin *= 0.994;
            if (Math.abs(p.spin) < 0.0015) p.spin += (p.spin >= 0 ? 0.0002 : -0.0002);
            if (p.x < -90) p.x = W + 90;
            if (p.x > W + 90) p.x = -90;
            if (p.y < -90) p.y = H + 90;
            if (p.y > H + 90) p.y = -90;
          }}
          let alpha = 0.055;
          if (pointer.active) {{
            const d = Math.hypot(p.x - pointer.x, p.y - pointer.y);
            if (d < 220) {{
              const k = 1 - d / 220;
              alpha += k * 0.11;
              if (!reducedMotion) p.angle += k * 0.012;
            }}
          }}
          drawPolygon(p.x, p.y, p.radius, p.sides, p.angle, `rgba(17,17,17,${{alpha.toFixed(3)}})`, 0.9);
          drawPolygon(p.x, p.y, p.radius * 0.52, p.sides, -p.angle * 1.2, `rgba(17,17,17,${{(alpha * 0.55).toFixed(3)}})`, 0.65);
        }}

        // 2. Update topology nodes
        for (const n of nodes) {{
          if (!reducedMotion) {{
            if (pointer.active) {{
              const dx = n.x - pointer.x, dy = n.y - pointer.y;
              const d = Math.hypot(dx, dy);
              if (d > 1 && d < pointerDist) {{
                const f = (1 - d / pointerDist) * 0.18;
                n.vx += (dx / d) * f;
                n.vy += (dy / d) * f;
              }}
            }}
            n.vx += (n.bvx - n.vx) * 0.025;
            n.vy += (n.bvy - n.vy) * 0.025;
            n.x += n.vx;
            n.y += n.vy;
            if (n.x < 0 || n.x > W) {{ n.vx *= -1; n.bvx *= -1; n.x = Math.max(0, Math.min(W, n.x)); }}
            if (n.y < 0 || n.y > H) {{ n.vy *= -1; n.bvy *= -1; n.y = Math.max(0, Math.min(H, n.y)); }}
          }}
        }}

        // 3. Topology edges & subtle triangular facets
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
                if (md < 180) boost = (1 - md / 180) * 0.16;
              }}
              ctx.beginPath();
              ctx.moveTo(a.x, a.y);
              ctx.lineTo(b.x, b.y);
              ctx.strokeStyle = `rgba(17,17,17,${{(t * 0.11 + boost).toFixed(3)}})`;
              ctx.lineWidth = 0.75;
              ctx.stroke();
              if (near.length < 2) near.push(b);
            }}
          }}
          if (near.length === 2) {{
            const d2 = Math.hypot(near[0].x - near[1].x, near[0].y - near[1].y);
            if (d2 < linkDist * 0.92) {{
              let fillAlpha = 0.014;
              if (pointer.active) {{
                const cx = (a.x + near[0].x + near[1].x) / 3;
                const cy = (a.y + near[0].y + near[1].y) / 3;
                const pd = Math.hypot(cx - pointer.x, cy - pointer.y);
                if (pd < 190) fillAlpha += (1 - pd / 190) * 0.038;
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

        // 4. Pointer magnetic tethers + nodes
        for (const n of nodes) {{
          let nodeAlpha = 0.2;
          if (pointer.active) {{
            const d = Math.hypot(n.x - pointer.x, n.y - pointer.y);
            if (d < pointerDist) {{
              const t = 1 - d / pointerDist;
              nodeAlpha += t * 0.45;
              ctx.beginPath();
              ctx.moveTo(pointer.x, pointer.y);
              ctx.lineTo(n.x, n.y);
              ctx.strokeStyle = `rgba(17,17,17,${{(t * 0.24).toFixed(3)}})`;
              ctx.lineWidth = 0.85;
              ctx.stroke();
            }}
          }}
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(17,17,17,${{nodeAlpha.toFixed(3)}})`;
          ctx.fill();
        }}

        // 5. Click geometric shockwaves
        for (let i = pulses.length - 1; i >= 0; i--) {{
          const p = pulses[i];
          p.r += (p.maxR - p.r) * 0.085 + 2.2;
          p.life -= 0.022;
          p.angle += 0.015;
          if (p.life <= 0) {{ pulses.splice(i, 1); continue; }}
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(17,17,17,${{(p.life * 0.26).toFixed(3)}})`;
          ctx.lineWidth = 1.0;
          ctx.stroke();
          drawPolygon(p.x, p.y, p.r * 0.62, p.sides, p.angle, `rgba(17,17,17,${{(p.life * 0.18).toFixed(3)}})`, 0.8);
        }}

        // 6. Smooth tapering pointer ink trail
        if (trail.length > 1) {{
          for (let i = 1; i < trail.length; i++) {{
            const p0 = trail[i - 1], p1 = trail[i];
            const ratio = i / trail.length;
            ctx.beginPath();
            ctx.moveTo(p0.x, p0.y);
            ctx.lineTo(p1.x, p1.y);
            ctx.strokeStyle = `rgba(17,17,17,${{(p1.life * ratio * 0.34).toFixed(3)}})`;
            ctx.lineWidth = Math.max(0.5, ratio * 2.1);
            ctx.lineCap = "round";
            ctx.stroke();
          }}
        }}
        for (let i = trail.length - 1; i >= 0; i--) {{
          trail[i].life -= 0.055;
          if (trail[i].life <= 0) trail.splice(i, 1);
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
