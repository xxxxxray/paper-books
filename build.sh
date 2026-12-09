#!/usr/bin/env bash
# 一键完整编译讲义（Linux / macOS：生成目录、交叉引用与参考文献）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

for cmd in xelatex biber; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "错误：未找到命令 '$cmd'，请先安装 TeX Live（含 xelatex、biber 与中文字体支持）。" >&2
    exit 1
  fi
done

echo "[1/4] 首次 XeLaTeX 编译..."
xelatex -interaction=nonstopmode main.tex

echo "[2/4] Biber 处理参考文献..."
biber main

echo "[3/4] 第二次 XeLaTeX 编译（更新引用与目录）..."
xelatex -interaction=nonstopmode main.tex

echo "[4/4] 第三次 XeLaTeX 编译（收敛页码）..."
xelatex -interaction=nonstopmode main.tex

# 按需补跑：若页码/交叉引用仍未稳定，最多再编译 2 次
MAX_EXTRA=2
for ((i = 1; i <= MAX_EXTRA; i++)); do
  if grep -qE "Rerun to get|Please rerun LaTeX" main.log; then
    echo "[补跑 $i/$MAX_EXTRA] 交叉引用尚未稳定，再编译一次..."
    xelatex -interaction=nonstopmode main.tex
  else
    break
  fi
done

echo "编译完成：$SCRIPT_DIR/main.pdf"
