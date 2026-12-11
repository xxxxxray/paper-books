#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
自绘图表渲染视觉自检脚本（配合 WRITING_SPEC.md §3.6 与 AGENTS.md 使用）

功能：
1. 扫描 chapters/*.tex 中包含自绘图表（figures/tikz/、figures/plots/）的 figure 环境，
   或在指定 --all-figs 时覆盖全部插图；
2. 利用 pymupdf 在编译好的 main.pdf 中定位对应页面，导出高清 PNG 至 .fig_review/；
3. 输出渲染图片路径清单与视觉核验 4 项硬指标，供 Agent 逐张读取并亲自审查排版质量。

用法：
  python scripts/render_figures.py --pdf main.pdf
  python scripts/render_figures.py --pdf main.pdf --pages 9,18,24
  python scripts/render_figures.py --pdf main.pdf --all-figs
"""

import argparse
import glob
import os
import re
import sys


def _extract_caption_text(block):
    m = re.search(r"\\caption(?:\[[^\]]*\])?\{", block)
    if not m:
        return ""
    start = m.end()
    depth = 1
    i = start
    while i < len(block) and depth > 0:
        ch = block[i]
        if ch == "\\" and i + 1 < len(block):
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        i += 1
    raw = block[start : i - 1] if depth == 0 else block[start:]
    # 提取中文/数字核心关键词用于 PDF 页面定位
    cleaned = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?", "", raw)
    cleaned = re.sub(r"[\$\{\}\~\(\)（）\[\]]", " ", cleaned)
    tokens = [t for t in re.findall(r"[\u4e00-\u9fff]{3,}", cleaned)]
    return tokens[0] if tokens else ""


def find_self_drawn_keywords(chapters_dir="chapters"):
    keywords = []
    for path in sorted(glob.glob(os.path.join(chapters_dir, "*.tex"))):
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        for m in re.finditer(r"\\begin\{figure\}.*?\\end\{figure\}", content, flags=re.S):
            block = m.group(0)
            if "figures/tikz/" in block or "figures/plots/" in block:
                kw = _extract_caption_text(block)
                if kw:
                    keywords.append(kw)
    return keywords


def locate_pages(doc, keywords, all_figs=False):
    matched = []
    fig_re = re.compile(r"图\s*\d+\.\d+\s*[:：]")
    for idx, page in enumerate(doc):
        text = page.get_text()
        if not fig_re.search(text):
            continue
        if all_figs or any(kw in text for kw in keywords):
            matched.append(idx)
    return matched


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="渲染讲义自绘图表页面为 PNG 供视觉自检")
    parser.add_argument("--pdf", default="main.pdf", help="已编译的 PDF 路径")
    parser.add_argument("--chapters", default="chapters", help="章节 .tex 目录")
    parser.add_argument("--out", default=".fig_review", help="PNG 输出目录（默认 .fig_review）")
    parser.add_argument("--dpi", type=int, default=150, help="渲染分辨率（默认 150）")
    parser.add_argument("--pages", default="", help="手动指定 1-based 页码列表，如 9,18,24")
    parser.add_argument("--all-figs", action="store_true", help="渲染含全部插图（含论文原图）的页面")
    args = parser.parse_args()

    if not os.path.isfile(args.pdf):
        print(f"错误：未找到 PDF 文件 {args.pdf}，请先编译讲义。", file=sys.stderr)
        sys.exit(1)

    try:
        import pymupdf
    except ImportError:
        print("错误：未安装 pymupdf，请先执行 `pip install pymupdf`。", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.out, exist_ok=True)
    doc = pymupdf.open(args.pdf)
    try:
        if args.pages.strip():
            page_indices = []
            for tok in args.pages.split(","):
                tok = tok.strip()
                if tok.isdigit():
                    p = int(tok) - 1
                    if 0 <= p < len(doc):
                        page_indices.append(p)
        else:
            keywords = find_self_drawn_keywords(args.chapters)
            page_indices = locate_pages(doc, keywords, all_figs=args.all_figs)
            if not page_indices and not args.all_figs:
                page_indices = locate_pages(doc, [], all_figs=True)

        if not page_indices:
            print("未在 PDF 中定位到包含图表的页面。")
            return

        rendered = []
        for idx in sorted(set(page_indices)):
            out_path = os.path.abspath(os.path.join(args.out, f"page_{idx + 1:02d}.png"))
            doc[idx].get_pixmap(dpi=args.dpi).save(out_path)
            rendered.append((idx + 1, out_path))
    finally:
        doc.close()

    print(f"已渲染 {len(rendered)} 页图表截图至 {os.path.abspath(args.out)}：")
    for pno, p in rendered:
        print(f"  - P{pno:02d}: {p}")
    print("\n视觉自检 4 项硬指标（须逐张查看 PNG 确认）：")
    print("  1. 线条零穿框、零非预期交叉；")
    print("  2. 文字与框线、箭头、相邻标签零重叠、零截断；")
    print("  3. 同行水平对齐、同列垂直对齐、反馈线正交；")
    print("  4. 数学符号与 SYMBOLS.md 100% 一致且版面无溢出。")


if __name__ == "__main__":
    main()
