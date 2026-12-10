<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset=".github/assets/logo-light.svg">
  <img alt="PAPER-BOOKS" src=".github/assets/logo-light.svg" width="340">
</picture>

<br/>

**简体中文** · [English](./README.en.md)

<p>
  <a href="https://github.com/xxxxxray/paper-books/actions/workflows/build.yml"><img src="https://img.shields.io/github/actions/workflow/status/xxxxxray/paper-books/build.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI" alt="CI"></a>
  <a href="https://github.com/xxxxxray/paper-books/commits/main"><img src="https://img.shields.io/github/last-commit/xxxxxray/paper-books?style=flat&logo=github&logoColor=white&label=Last%20Commit" alt="Last Commit"></a>
  <img src="https://img.shields.io/badge/XeLaTeX-008080?style=flat&logo=latex&logoColor=white" alt="XeLaTeX">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Git%20Worktree-F05032?style=flat&logo=git&logoColor=white" alt="Git Worktree">
</p>

<p>
  基于 <strong>ElegantBook + XeLaTeX</strong> 的跨论文精读讲义模板与知识库。<br/>
  采用 <code>main</code> 纯净模板 + <code>paper/&lt;name&gt;</code> 独立分支 + <code>git worktree</code> 多目录并行模式，将前沿论文的数学底座、逐步推导、工程直觉与自测习题沉淀为可复现编译的黑白灰学术讲义。
</p>

<p>
  <a href="https://xxxxxray.github.io/paper-books/"><strong>在线书架 ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a>
  &nbsp;·&nbsp;
  <a href="#分支与工作流">分支与工作流</a>
  &nbsp;·&nbsp;
  <a href="./WRITING_SPEC.md">写作规范</a>
  &nbsp;·&nbsp;
  <a href="./LEARNING_MAP.md">知识图谱</a>
  &nbsp;·&nbsp;
  <a href="./AGENTS.md">Agent 指南</a>
</p>

</div>

---

## 核心特性

| 维度 | 说明 |
| :--- | :--- |
| **多论文并行架构** | `main` 仅维护纯净模板与通用基线；每篇论文独占 `paper/<name>` 分支，配合 `git worktree` 多目录并行写作，无需反复切换分支。 |
| **黑白灰学术排版** | 基于 ElegantBook 与 XeLaTeX，内置原子浮动卡片、统一数学宏、三线表与 TikZ 样式，全套规范沉淀于 [`WRITING_SPEC.md`](./WRITING_SPEC.md)。 |
| **无损论文原图提取** | [`scripts/extract_paper_images.py`](./scripts/extract_paper_images.py) 支持从 arXiv 源码、公开 PDF URL 或本地 PDF 批量提取高清候选图（保留单页矢量 `.pdf`），自动生成索引与 `\paperfig` 片段。 |
| **自动化编译与排版体检** | 集中式 CI 自动执行 TeX Live 编译、TruffleHog 密钥扫描与 [`scripts/check_layout.py`](./scripts/check_layout.py) 体检（交叉引用、Overfull、规范静态扫描、页底留白），并在 PR 自动汇总报告。 |
| **增量式在线书架** | 推送 `paper/*` 分支后自动渲染 PDF 首页封面，结合 [`LEARNING_MAP.md`](./LEARNING_MAP.md) 的 L0–L5 掌握度追踪，增量更新至 [GitHub Pages 在线书架](https://xxxxxray.github.io/paper-books/)。 |

---

## 分支与工作流

- **`main`（当前分支）**：纯净模板底座，仅维护通用样式、数学宏基线、编译脚本、[`WRITING_SPEC.md`](./WRITING_SPEC.md)、集中式 CI 与最小可编译示例（`chapters/ch01-demo.tex`）。
- **`paper/<name>` 或 `paper/<领域>/<name>`**：各篇论文的独立精读分支（如 `paper/fast-livo`）；采用两级命名（如 `paper/slam/fast-livo`、`paper/cv/3dgs`）时，在线书架会自动按 `<领域>` 归类为不同分类 Tab。推送后由 `main` 集中式 CI 自动完成编译、排版体检与书架发布（CI 与脚本无需跨分支同步；若需同步样式/宏请用 `git checkout main -- preamble/...` 精准拉取，**严禁对论文分支执行 `git merge main`**）。
- **配合 Coding Agent 使用**：仓库根目录的 [`AGENTS.md`](./AGENTS.md)（Claude Code 经 `CLAUDE.md` 引用）会被主流 Coding Agent 自动加载，规定了论文解析主线、用户知识点诊断与掌握度记录方式，以及 Agent 的行为边界；直接在论文工作区内对 Agent 说「帮我精读 arXiv:xxxx.xxxxx」即可开始。

---

## 快速开始

### 1. 开启一篇新论文工作区

在 Bare + Worktree 根目录下直接基于 `main` 创建与分支同名的工作目录：

```powershell
# 一级命名示例：
git worktree add paper/3dgs -b paper/3dgs main

# 两级按领域分组示例（在线书架自动归入 cv 分类 Tab）：
git worktree add paper/cv/3dgs -b paper/cv/3dgs main
```

### 2. 提取论文高清原图（可选）

进入新论文工作区后，一键从 arXiv ID、公开 PDF 链接或本地 PDF 提取高清原图，并生成 `figures/paper/index.md`：

```powershell
python scripts/extract_paper_images.py 2203.00893
# 或传入本地 PDF
python scripts/extract_paper_images.py path/to/paper.pdf
```

### 3. 本地编译

需要安装 **TeX Live**（推荐）或 **MiKTeX**（含 `xelatex`、`biber` 与中文字体支持）。脚本将自动执行 `xelatex → biber → xelatex → xelatex` 并收敛页码，生成 `main.pdf`（已加入 `.gitignore`）。

```powershell
# Windows (PowerShell)
.\build.ps1
```

```bash
# Linux / macOS
./build.sh
```

---

## 进阶参考

<details>
<summary><strong>Linux 依赖安装与本地排版体检</strong></summary>

Ubuntu / Debian 可先安装基础依赖（或直接安装 `texlive-full`）：

```bash
sudo apt update
sudo apt install -y texlive-xetex texlive-lang-chinese texlive-latex-extra \
  texlive-fonts-extra texlive-bibtex-extra texlive-science biber
```

编译完成后，可在本地运行与 CI 一致的排版体检脚本（安装 `pymupdf` 后可额外统计总页数与页底留白）：

```bash
python scripts/check_layout.py --log main.log --pdf main.pdf
```

</details>

<details>
<summary><strong>Worktree 日常维护命令</strong></summary>

```powershell
# 查看当前所有工作区
git worktree list

# 在某篇论文工作区内精准同步 main 的样式/宏更新（严禁执行 git merge main）
git checkout main -- preamble/

# 清理已完成的工作区（不会删除远程分支）
git worktree remove paper/3dgs
```

</details>
