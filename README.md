# paper-books

基于 ElegantBook + XeLaTeX 的跨论文精读讲义模板与知识库。采用 **`main` 纯净模板 + `paper/<name>` 独立分支 + `git worktree` 多目录并行** 模式，将任意前沿论文的数学底座、逐步推导、工程直觉与自测习题整理为可复现编译的黑白灰学术讲义。

## 分支与 Worktree 工作流

- **`main`（本分支）**：纯净模板底座，仅维护通用样式、数学宏基线、编译脚本、`WRITING_SPEC.md` 与最小可编译示例（`chapters/ch01-demo.tex`）。
- **`paper/<name>`**：各篇论文的独立精读分支（例如 `paper/fast-livo`）。

### 开启一篇新论文（Bare + Worktree 工作流）

在 `paper-books` 根目录下直接基于 `main` 创建与分支同名的 worktree 文件夹，无需来回切换分支：

```powershell
# 在 paper-books 根目录执行，例如新建一篇 3DGS 论文精读工作区
git worktree add paper/3dgs -b paper/3dgs main
```

查看当前所有工作区与清理已完成的工作区：

```powershell
git worktree list
git worktree remove paper/3dgs
```

> 后续如果在 `main` 分支优化了卡片样式、脚本或排版规范，各论文分支可通过 `git merge main` 或 `git cherry-pick` 同步模板升级。

## 目录结构

```text
.
├── main.tex               # 主入口文件、封面元信息与全局排版基线
├── elegantbook.cls        # ElegantBook 模板类
├── build.ps1              # Windows 一键完整编译脚本（XeLaTeX + Biber）
├── build.sh               # Linux / macOS 一键完整编译脚本（XeLaTeX + Biber）
├── reference.bib          # 参考文献数据库
├── WRITING_SPEC.md        # 讲义写作、符号、图表与排版约束规范
├── LEARNING_MAP.md        # L0–L5 知识依赖图与掌握度追踪表
├── preamble/              # 自定义原子浮动卡片、通用数学宏、三线表与 TikZ 样式
├── chapters/              # 各章正文 .tex 源文件（默认附 ch01-demo.tex 最小示例）
├── figures/               # TikZ 矢量图（tikz/）、Python 曲线图（plots/）与精选论文原图（paper/）
├── scripts/               # 论文原图提取脚本（extract_paper_images.py）与数值绘图脚本
└── figure/                # 封面与徽标静态资源
```

## 提取论文原图

开启新论文分支后，可一键从 arXiv 源码、公开 PDF URL 或本地 PDF 提取高清候选原图（单页矢量 `.pdf` 原样保留），并自动生成带 `\paperfig` 代码片段的索引 `figures/paper/index.md`：

```powershell
python scripts/extract_paper_images.py 2203.00893
# 或传入本地 PDF：
python scripts/extract_paper_images.py path/to/paper.pdf
```

## 本地编译

需要安装 TeX Live（推荐）或 MiKTeX（包含 `xelatex`、`biber` 与中文字体支持）。脚本将依次执行 `xelatex -> biber -> xelatex -> xelatex`（按需自动补跑收敛页码），生成 `main.pdf`（已加入 `.gitignore`）。

### Windows (PowerShell)

```powershell
.\build.ps1
```

### Linux / macOS

Ubuntu / Debian 可先安装基础依赖（或直接安装 `texlive-full`）：

```bash
sudo apt update
sudo apt install -y texlive-xetex texlive-lang-chinese texlive-latex-extra \
  texlive-fonts-extra texlive-bibtex-extra texlive-science biber
```

在仓库根目录执行：

```bash
./build.sh
```
