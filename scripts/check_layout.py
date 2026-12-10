#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
LaTeX 讲义编译体检与 WRITING_SPEC 静态检查脚本（本地与 GitHub Actions 共用）

功能：
1. 检查 main.log 中的未解析引用/文献（存在则返回非零退出码）
2. 统计 main.log 中的 Overfull \hbox（默认 > 5pt 给出告警明细）
3. 静态扫描 chapters/*.tex 中的规范违禁写法（[H]、\newpage、breakable、原图漏出处）
4. 若安装了 pymupdf，统计 main.pdf 总页数及底部留白 > 20% 的页面
5. 生成 Markdown 体检报告（CI 环境自动写入 $GITHUB_STEP_SUMMARY）
"""

import argparse
import glob
import os
import py_compile
import re
import sys
from urllib.parse import quote


def check_log(log_path, overfull_threshold=5.0):
    if not os.path.isfile(log_path):
        return ["未找到 main.log"], [], 0

    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    unresolved = []
    overfulls = []
    unresolved_re = re.compile(
        r"undefined references|Citation .* undefined|Reference .* undefined|Rerun to get|Please \(re\)run Biber"
    )
    overfull_re = re.compile(r"Overfull \\hbox \(([0-9.]+)pt too wide\).*")

    for idx, line in enumerate(lines, 1):
        s = line.strip()
        if unresolved_re.search(s):
            unresolved.append(f"L{idx}: {s}")
        m = overfull_re.search(s)
        if m:
            pt = float(m.group(1))
            if pt >= overfull_threshold:
                overfulls.append((pt, f"L{idx}: {s}"))

    return unresolved, overfulls, len(lines)


def _extract_caption_text(block):
    """通过花括号配对提取完整的 \\caption{...} 内容，避免内部嵌套 \\textbf{} / \\cite{} 截断。"""
    m = re.search(r"\\caption(?:\[[^\]]*\])?\{", block)
    if not m:
        return None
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
    return block[start : i - 1] if depth == 0 else block[start:]


def check_spec_rules(chapters_dir="chapters"):
    warnings = []
    tex_files = sorted(glob.glob(os.path.join(chapters_dir, "*.tex")))
    for path in tex_files:
        rel = path.replace("\\", "/")
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        lines = content.splitlines()

        for i, line in enumerate(lines, 1):
            stripped = line.lstrip()
            if stripped.startswith("%"):
                continue
            if re.search(r"\\begin\{(figure|table)\}\[[^\]]*H[^\]]*\]", stripped):
                warnings.append(f"`{rel}:{i}` 禁止使用 `[H]` 强制原地浮动")
            if re.search(r"\\newpage\b", stripped):
                warnings.append(f"`{rel}:{i}` 禁止在正文滥用 `\\newpage` 硬分页")
            # 仅匹配 tcolorbox 选项语法，避免误报正文中对 breakable 一词的文字说明
            if re.search(r"\\tcbset\{[^}]*\bbreakable\b|\\begin\{(paperbox|prereq|intuition|abstraction|algobox|notebox)\}\[[^\]]*\bbreakable\b", stripped):
                warnings.append(f"`{rel}:{i}` 禁止对教学框启用 `breakable`")

        # 检查每个含 \paperfig 的 figure 环境是否在完整 \caption 中标注出处
        for m in re.finditer(r"\\begin\{figure\}.*?\\end\{figure\}", content, flags=re.S):
            block = m.group(0)
            if r"\paperfig" in block:
                cap_text = _extract_caption_text(block) or ""
                if "摘自原论文" not in cap_text and r"\cite" not in cap_text:
                    line_no = content[: m.start()].count("\n") + 1
                    warnings.append(f"`{rel}:{line_no}` 使用 `\\paperfig` 但 `\\caption` 未注明原论文出处")

    return warnings


def check_python_scripts(scripts_dir="scripts"):
    errors = []
    for path in sorted(glob.glob(os.path.join(scripts_dir, "*.py"))):
        try:
            py_compile.compile(path, doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"`{path}`: {exc.msg}")
    return errors


def analyze_pdf(pdf_path, blank_warn_pct=20):
    if not os.path.isfile(pdf_path):
        return None, []
    try:
        import pymupdf
    except ImportError:
        return None, []

    doc = pymupdf.open(pdf_path)
    total_pages = len(doc)
    high_blank = []
    try:
        for i, page in enumerate(doc):
            h = page.rect.height
            blocks = [b for b in page.get_text("blocks") if b[3] < h - 50 and b[1] > 50]
            drawings = [x["rect"] for x in page.get_drawings() if x["rect"].y1 < h - 50 and x["rect"].y0 > 50]
            imgs = [im for im in page.get_image_info() if im["bbox"][3] < h - 50 and im["bbox"][1] > 50]
            ys = [b[3] for b in blocks] + [r.y1 for r in drawings] + [im["bbox"][3] for im in imgs]
            max_y = max(ys) if ys else 0
            blank_pct = round((h - max_y) / h * 100)
            # 跳过前 4 页（封面、前言、目录、篇页）和最后一页（参考文献）
            if 4 <= i < total_pages - 1 and blank_pct > blank_warn_pct:
                tail = blocks[-1][4].replace("\n", " ").strip()[:32] if blocks else ""
                high_blank.append((i + 1, blank_pct, tail))
    finally:
        doc.close()
    return total_pages, high_blank


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="LaTeX 讲义排版与规范体检工具")
    parser.add_argument("--log", default="main.log")
    parser.add_argument("--pdf", default="main.pdf")
    parser.add_argument("--branch", default=os.environ.get("GITHUB_REF_NAME", "local"))
    parser.add_argument("--overfull-pt", type=float, default=5.0)
    parser.add_argument("--blank-pct", type=int, default=20)
    parser.add_argument("--summary-file", default=os.environ.get("GITHUB_STEP_SUMMARY", ""))
    args = parser.parse_args()

    unresolved, overfulls, _ = check_log(args.log, args.overfull_pt)
    spec_warnings = check_spec_rules("chapters")
    py_errors = check_python_scripts("scripts")
    total_pages, high_blank = analyze_pdf(args.pdf, args.blank_pct)

    def badge(label, value, color="111111"):
        l = quote(str(label).replace("-", "--").replace("_", "__"), safe="")
        v = quote(str(value).replace("-", "--").replace("_", "__"), safe="")
        return f"![{label}: {value}](https://img.shields.io/badge/{l}-{v}-{color}?style=flat-square&labelColor=f3f4f6)"

    is_fail = bool(unresolved or py_errors)
    is_warn = bool(overfulls or spec_warnings)
    overall_en = "FAIL" if is_fail else ("WARN" if is_warn else "PASS")
    overall_color = "b91c1c" if is_fail else ("b45309" if is_warn else "111111")
    pages_val = f"{total_pages}" if total_pages is not None else "N/A"

    badges_line = " ".join([
        badge("Build", overall_en, overall_color),
        badge("Branch", args.branch, "374151"),
        badge("Pages", pages_val, "525252"),
        badge("Overfull", len(overfulls), "b45309" if overfulls else "111111"),
        badge("Spec", "WARN" if spec_warnings else "PASS", "b45309" if spec_warnings else "111111"),
    ])

    repo = os.environ.get("GITHUB_REPOSITORY", "")
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    links = []
    if "/" in repo:
        owner, repo_name = repo.split("/", 1)
        links.append(f"[在线书架 ↗](https://{owner.lower()}.github.io/{repo_name}/)")
        links.append(f"[源码分支 ↗]({server}/{repo}/tree/{args.branch})")

    md = [
        "## PAPER-BOOKS · 构建与排版检查",
        "",
        badges_line,
        "",
        "| 检查项 | 阈值 / 规则 | 状态 | 结果 |",
        "| :--- | :--- | :---: | :---: |",
        f"| 交叉引用与参考文献 | 零未解析引用 | `{'PASS' if not unresolved else 'FAIL'}` | `{len(unresolved)}` |",
        f"| 行宽溢出（Overfull） | `< {args.overfull_pt:.0f}pt` | `{'PASS' if not overfulls else 'WARN'}` | `{len(overfulls)}` |",
        f"| 排版规范静态扫描 | `WRITING_SPEC.md` | `{'PASS' if not spec_warnings else 'WARN'}` | `{len(spec_warnings)}` |",
        f"| 辅助脚本语法检查 | `scripts/*.py` | `{'PASS' if not py_errors else 'FAIL'}` | `{len(py_errors)}` |",
        "",
    ]
    if links:
        md.append(" · ".join(links))
        md.append("")

    if unresolved:
        md.append("<details open>")
        md.append(f"<summary>未解析交叉引用与参考文献（{len(unresolved)} 处）</summary>")
        md.append("")
        md.extend(f"- `{item}`" for item in unresolved[:20])
        md.append("")
        md.append("</details>")
        md.append("")

    if overfulls:
        md.append("<details>")
        md.append(f"<summary>行宽溢出明细（>= {args.overfull_pt:.0f}pt，共 {len(overfulls)} 处）</summary>")
        md.append("")
        md.extend(f"- `{pt:.1f}pt` — `{msg}`" for pt, msg in overfulls[:20])
        md.append("")
        md.append("</details>")
        md.append("")

    if spec_warnings:
        md.append("<details>")
        md.append(f"<summary>排版规范检查提示（{len(spec_warnings)} 条）</summary>")
        md.append("")
        md.extend(f"- {w}" for w in spec_warnings)
        md.append("")
        md.append("</details>")
        md.append("")

    if py_errors:
        md.append("<details open>")
        md.append(f"<summary>Python 脚本语法错误（{len(py_errors)} 个）</summary>")
        md.append("")
        md.extend(f"- {e}" for e in py_errors)
        md.append("")
        md.append("</details>")
        md.append("")

    if high_blank:
        md.append("<details>")
        md.append(f"<summary>正文页底留白 > {args.blank_pct}%（{len(high_blank)} 页，仅供参考）</summary>")
        md.append("")
        md.append("| PDF 页码 | 底部留白 | 页末内容 |")
        md.append("| :---: | :---: | :--- |")
        for pno, pct, tail in high_blank:
            md.append(f"| P{pno:02d} | {pct}% | {tail} |")
        md.append("")
        md.append("</details>")
        md.append("")

    report = "\n".join(md)
    print(report)

    if args.summary_file:
        with open(args.summary_file, "a", encoding="utf-8") as sf:
            sf.write(report + "\n")

    # 严重错误（未解析引用或脚本语法错）才阻断 CI
    if unresolved or py_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
