#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
论文原图提取脚本（适配 XeLaTeX 精读讲义模板，改编自 extract-paper-images skill）

提取优先级：
1. arXiv 源码包中的 pics/figures/fig/images/img 目录（直接保留原图，单页矢量 PDF 原样保留）
2. arXiv 源码包根目录中的独立单页矢量 PDF 插图（自动跳过 logo 与主论文 PDF）
3. 公开 PDF URL 或本地 PDF 直接提取嵌入图（自动过滤小图标、logo 与完全重复图）

用法：
  python scripts/extract_paper_images.py <arXiv-ID / PDF-URL / 本地PDF> [output_dir] [index_file]
默认输出：
  output_dir = figures/paper
  index_file = figures/paper/index.md
"""

import hashlib
import logging
import os
import re
import shutil
import sys
import tarfile
import tempfile
from urllib.parse import unquote, urlparse

import pymupdf as fitz  # PyMuPDF

logger = logging.getLogger(__name__)
MARKDOWN_URL_RE = re.compile(r'\[[^\]]*\]\((https?://[^\s)]+)\)', re.IGNORECASE)
PLAIN_URL_RE = re.compile(r'https?://[^\s<>\[\]()]+', re.IGNORECASE)

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    import urllib.request
    HAS_REQUESTS = False


def extract_source_reference(value):
    """接受纯 URL、尖括号 URL 或聊天中常见的 Markdown 链接。"""
    value = value.strip()
    markdown_urls = MARKDOWN_URL_RE.findall(value)
    if markdown_urls:
        return markdown_urls[-1].rstrip('.,;!?')
    if value.startswith('<') and value.endswith('>'):
        value = value[1:-1].strip()
    plain_urls = PLAIN_URL_RE.findall(value)
    if plain_urls and (len(plain_urls) == 1 or any(ch.isspace() for ch in value)):
        return plain_urls[-1].rstrip('.,;!?')
    return value


def normalize_arxiv_id(value):
    """仅识别合法 arXiv ID 或 arxiv.org 链接。"""
    value = value.strip()
    parsed = urlparse(value)
    if parsed.scheme in ('http', 'https'):
        host = (parsed.hostname or '').lower()
        if host not in ('arxiv.org', 'www.arxiv.org', 'export.arxiv.org'):
            return None
        candidate = unquote(parsed.path).strip('/')
        candidate = re.sub(r'^(abs|pdf|html|e-print)/', '', candidate, flags=re.IGNORECASE)
        candidate = re.sub(r'\.pdf$', '', candidate, flags=re.IGNORECASE)
    else:
        candidate = re.sub(r'^arxiv:\s*', '', value, flags=re.IGNORECASE).strip()

    match = re.fullmatch(r'(\d{4}\.\d{4,5})(v\d+)?', candidate, flags=re.IGNORECASE)
    if not match:
        return None
    paper_id = match.group(1)
    if not 1 <= int(paper_id[2:4]) <= 12:
        return None
    return paper_id + (match.group(2) or '').lower()


def is_http_url(value):
    parsed = urlparse(value)
    return parsed.scheme in ('http', 'https') and bool(parsed.netloc)


def extract_arxiv_source(arxiv_id, temp_dir):
    """下载并安全解压 arXiv 源码包。"""
    source_url = f"https://arxiv.org/e-print/{arxiv_id}"
    print(f"正在下载 arXiv 源码包: {source_url}")
    try:
        if HAS_REQUESTS:
            resp = requests.get(source_url, timeout=60)
            content = resp.content if resp.status_code == 200 else None
            status = resp.status_code
        else:
            req = urllib.request.urlopen(source_url, timeout=60)
            content = req.read()
            status = req.status

        if status != 200 or not content:
            print(f"源码包下载失败: HTTP {status}")
            return False

        tar_path = os.path.join(temp_dir, f"{arxiv_id}.tar.gz")
        with open(tar_path, 'wb') as f:
            f.write(content)

        with tarfile.open(tar_path, 'r:gz') as tar:
            safe_members = [
                m for m in tar.getmembers()
                if not m.name.startswith('/') and '..' not in m.name and not m.issym() and not m.islnk()
            ]
            tar.extractall(path=temp_dir, members=safe_members)
        return True
    except Exception as e:
        logger.warning("下载/解压 arXiv 源码包失败，将回退到 PDF 提取: %s", e)
        return False


def download_public_pdf(pdf_url, temp_dir, max_bytes=200 * 1024 * 1024):
    """下载公开 PDF URL 并校验 PDF 文件头。"""
    parsed = urlparse(pdf_url)
    filename = os.path.basename(unquote(parsed.path)) or 'document.pdf'
    filename = re.sub(r'[^\w.-]+', '_', filename).strip('._') or 'document.pdf'
    if not filename.lower().endswith('.pdf'):
        filename += '.pdf'
    pdf_path = os.path.join(temp_dir, filename)
    print(f"正在下载公开 PDF: {pdf_url}")

    try:
        if HAS_REQUESTS:
            with requests.get(pdf_url, stream=True, timeout=(15, 90), allow_redirects=True) as resp:
                resp.raise_for_status()
                total, first = 0, b''
                with open(pdf_path, 'wb') as handle:
                    for chunk in resp.iter_content(chunk_size=64 * 1024):
                        if not chunk:
                            continue
                        if not first:
                            first = chunk
                        total += len(chunk)
                        if total > max_bytes:
                            raise ValueError(f'PDF 超过大小限制: {max_bytes} bytes')
                        handle.write(chunk)
                if not first.startswith(b'%PDF-'):
                    os.remove(pdf_path)
                    raise ValueError('URL 返回的不是有效 PDF')
        else:
            content = urllib.request.urlopen(pdf_url, timeout=90).read(max_bytes + 1)
            if len(content) > max_bytes or not content.startswith(b'%PDF-'):
                raise ValueError('URL 返回的不是有效 PDF 或超出大小限制')
            with open(pdf_path, 'wb') as handle:
                handle.write(content)
        return pdf_path
    except Exception as e:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)
        logger.error("下载 PDF 失败: %s", e)
        return None


def find_figures_from_source(temp_dir):
    """从 arXiv 源码常见插图目录或根目录收集高价值图片。"""
    figures, seen = [], set()
    allowed_exts = {'.png', '.jpg', '.jpeg', '.pdf'}

    for fig_dir in ('pics', 'figures', 'fig', 'images', 'img'):
        fig_path = os.path.join(temp_dir, fig_dir)
        if not os.path.isdir(fig_path):
            continue
        for filename in sorted(os.listdir(fig_path)):
            file_path = os.path.join(fig_path, filename)
            ext = os.path.splitext(filename)[1].lower()
            lowered = filename.lower()
            if not os.path.isfile(file_path) or filename in seen or ext not in allowed_exts:
                continue
            if 'logo' in lowered or 'icon' in lowered:
                continue
            seen.add(filename)
            figures.append({'source': 'arxiv-source', 'path': file_path, 'filename': filename})

    if not figures:
        for filename in sorted(os.listdir(temp_dir)):
            file_path = os.path.join(temp_dir, filename)
            if not os.path.isfile(file_path):
                continue
            ext = os.path.splitext(filename)[1].lower()
            lowered = filename.lower()
            if 'logo' in lowered or 'icon' in lowered:
                continue
            is_candidate = ext in {'.png', '.jpg', '.jpeg'}
            if ext == '.pdf':
                try:
                    with fitz.open(file_path) as d:
                        is_candidate = (d.page_count == 1)
                except Exception:
                    is_candidate = False
            if is_candidate:
                figures.append({'source': 'arxiv-source', 'path': file_path, 'filename': filename})
    return figures


def save_pdf_figure_for_latex(src_pdf, output_dir, rel_prefix):
    """
    XeLaTeX 原生支持嵌入单页矢量 PDF：
    - 单页 PDF：直接无损复制到 output_dir，并保留矢量清晰度；
    - 多页 PDF：逐页渲染为 200 DPI PNG。
    """
    results = []
    base = os.path.splitext(os.path.basename(src_pdf))[0]
    doc = fitz.open(src_pdf)
    try:
        if len(doc) == 1:
            out_name = f"{base}.pdf"
            out_path = os.path.join(output_dir, out_name)
            shutil.copy2(src_pdf, out_path)
            results.append({
                'filename': out_name,
                'path': f"{rel_prefix}/{out_name}",
                'size': os.path.getsize(out_path),
                'ext': 'pdf',
            })
        else:
            for i, page in enumerate(doc):
                out_name = f"{base}_p{i+1}.png"
                out_path = os.path.join(output_dir, out_name)
                page.get_pixmap(dpi=200).save(out_path)
                results.append({
                    'filename': out_name,
                    'path': f"{rel_prefix}/{out_name}",
                    'size': os.path.getsize(out_path),
                    'ext': 'png',
                })
    finally:
        doc.close()
    return results


def extract_pdf_figures(pdf_path, output_dir, rel_prefix, min_w=200, min_h=200, min_bytes=5000):
    """从主论文 PDF 直接提取嵌入图片（备选方案，自动过滤小图标与重复图）。"""
    print("从 PDF 直接提取嵌入图片...")
    doc = fitz.open(pdf_path)
    extracted, seen_xrefs, seen_hashes, skipped = [], set(), set(), 0
    try:
        for pno in range(len(doc)):
            for idx, img in enumerate(doc[pno].get_images(full=True)):
                xref = img[0]
                if xref in seen_xrefs:
                    skipped += 1
                    continue
                seen_xrefs.add(xref)
                try:
                    info = doc.extract_image(xref)
                except Exception:
                    continue
                raw = info['image']
                w, h, ext = info.get('width', 0), info.get('height', 0), info['ext']
                if w < min_w or h < min_h or len(raw) < min_bytes:
                    skipped += 1
                    continue
                digest = hashlib.sha256(raw).digest()
                if digest in seen_hashes:
                    skipped += 1
                    continue
                seen_hashes.add(digest)

                out_name = f"page{pno+1}_fig{idx+1}.{ext}"
                out_path = os.path.join(output_dir, out_name)
                with open(out_path, 'wb') as f:
                    f.write(raw)
                extracted.append({
                    'filename': out_name,
                    'path': f"{rel_prefix}/{out_name}",
                    'size': len(raw),
                    'ext': ext,
                    'source': 'pdf-extraction',
                })
    finally:
        doc.close()
    if skipped:
        print(f"  已自动过滤 {skipped} 张小图标/重复图")
    return extracted


def main():
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s', stream=sys.stderr)
    if len(sys.argv) < 2:
        print("Usage: python scripts/extract_paper_images.py <source> [output_dir] [index_file]")
        print("  source: arXiv ID/link、公开 PDF URL 或本地 PDF 路径")
        sys.exit(1)

    paper_input = extract_source_reference(sys.argv[1])
    output_dir = sys.argv[2] if len(sys.argv) >= 3 else os.path.join('figures', 'paper')
    index_file = sys.argv[3] if len(sys.argv) >= 4 else os.path.join(output_dir, 'index.md')
    rel_prefix = output_dir.replace('\\', '/').rstrip('/')
    os.makedirs(output_dir, exist_ok=True)

    is_pdf = os.path.isfile(paper_input)
    input_url = paper_input if is_http_url(paper_input) else None
    arxiv_id = normalize_arxiv_id(paper_input)
    pdf_path = paper_input if is_pdf else None

    if is_pdf and not arxiv_id:
        m = re.search(r'(\d{4}\.\d{4,5})', os.path.basename(paper_input))
        if m:
            arxiv_id = normalize_arxiv_id(m.group(1))
    elif not is_pdf and not input_url and not arxiv_id:
        logger.error("无法识别输入，请提供合法 arXiv ID/link、公开 PDF URL 或本地 PDF。")
        sys.exit(2)

    all_figures, processed_pdfs = [], set()
    with tempfile.TemporaryDirectory() as temp_dir:
        if input_url and not arxiv_id:
            pdf_path = download_public_pdf(input_url, temp_dir)
            if not pdf_path:
                sys.exit(2)

        if arxiv_id and extract_arxiv_source(arxiv_id, temp_dir):
            for fig in find_figures_from_source(temp_dir):
                ext = os.path.splitext(fig['filename'])[1].lower()
                if ext == '.pdf':
                    processed_pdfs.add(os.path.realpath(fig['path']))
                    for item in save_pdf_figure_for_latex(fig['path'], output_dir, rel_prefix):
                        item['source'] = 'arxiv-source'
                        all_figures.append(item)
                else:
                    out_path = os.path.join(output_dir, fig['filename'])
                    shutil.copy2(fig['path'], out_path)
                    all_figures.append({
                        'filename': fig['filename'],
                        'path': f"{rel_prefix}/{fig['filename']}",
                        'size': os.path.getsize(out_path),
                        'ext': ext[1:],
                        'source': 'arxiv-source',
                    })

        if len(all_figures) < 3 and not pdf_path and arxiv_id:
            pdf_path = download_public_pdf(f"https://arxiv.org/pdf/{arxiv_id}", temp_dir)

        if len(all_figures) < 3 and pdf_path:
            all_figures.extend(extract_pdf_figures(pdf_path, output_dir, rel_prefix))

    with open(index_file, 'w', encoding='utf-8') as f:
        f.write('# 论文候选原图索引\n\n')
        f.write(f'总计：{len(all_figures)} 张（请精选 2–5 张高价值图嵌入讲义，并按 `WRITING_SPEC.md` §3 配三步解读）\n\n')
        for fig in all_figures:
            f.write(f"## {fig['filename']}\n")
            f.write(f"- 来源：`{fig.get('source', 'unknown')}` | 大小：{fig['size'] / 1024:.1f} KB | 格式：`{fig['ext']}`\n")
            f.write("- LaTeX 嵌入模板：\n```latex\n")
            f.write("\\begin{figure}[htbp]\n  \\centering\n")
            f.write(f"  \\paperfig[0.85\\linewidth]{{{fig['path']}}}\n")
            f.write("  \\caption{此处填写图像核心结论（摘自原论文~\\cite{...}~图 X）。}\n")
            f.write(f"  \\label{{fig:paper-{os.path.splitext(fig['filename'])[0]}}}\n")
            f.write("\\end{figure}\n```\n\n")

    print(f"提取完成：共 {len(all_figures)} 张图片 -> {output_dir}（索引：{index_file}）")


if __name__ == '__main__':
    main()
