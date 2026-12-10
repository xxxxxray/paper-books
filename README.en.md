<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset=".github/assets/logo-light.svg">
  <img alt="PAPER-BOOKS" src=".github/assets/logo-light.svg" width="340">
</picture>

<br/>

[简体中文](./README.md) · **English**

<p>
  <a href="https://github.com/xxxxxray/paper-books/actions/workflows/build.yml"><img src="https://img.shields.io/github/actions/workflow/status/xxxxxray/paper-books/build.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI" alt="CI"></a>
  <a href="https://github.com/xxxxxray/paper-books/commits/main"><img src="https://img.shields.io/github/last-commit/xxxxxray/paper-books?style=flat&logo=github&logoColor=white&label=Last%20Commit" alt="Last Commit"></a>
  <img src="https://img.shields.io/badge/XeLaTeX-008080?style=flat&logo=latex&logoColor=white" alt="XeLaTeX">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Git%20Worktree-F05032?style=flat&logo=git&logoColor=white" alt="Git Worktree">
</p>

<p>
  An <strong>ElegantBook + XeLaTeX</strong> lecture-note template and multi-paper reading library.<br/>
  Built around a clean <code>main</code> template, isolated <code>paper/&lt;name&gt;</code> branches, and parallel <code>git worktree</code> directories — turning frontier papers into reproducible monochrome monographs with mathematical foundations, step-by-step derivations, engineering intuition, and self-test exercises.
</p>

<p>
  <a href="https://xxxxxray.github.io/paper-books/"><strong>Online Bookshelf ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="#quick-start">Quick Start</a>
  &nbsp;·&nbsp;
  <a href="#branches--workflow">Workflow</a>
  &nbsp;·&nbsp;
  <a href="./WRITING_SPEC.md">Writing Spec</a>
  &nbsp;·&nbsp;
  <a href="./LEARNING_MAP.md">Learning Map</a>
  &nbsp;·&nbsp;
  <a href="./AGENTS.md">Agent Guide</a>
</p>

</div>

---

## Highlights

| Pillar | Overview |
| :--- | :--- |
| **Parallel Worktree Model** | `main` holds the clean template baseline; each paper lives on its own `paper/<name>` branch checked out via `git worktree` so multiple monographs can be written side-by-side without branch switching. |
| **Monochrome Academic Design** | Built on ElegantBook + XeLaTeX with atomic floating cards, shared math macros, booktabs tables, and TikZ presets governed by [`WRITING_SPEC.md`](./WRITING_SPEC.md). |
| **Lossless Figure Extraction** | [`scripts/extract_paper_images.py`](./scripts/extract_paper_images.py) extracts high-resolution figures from arXiv sources, public PDF URLs, or local PDFs (preserving single-page vector `.pdf` files) and generates `figures/paper/index.md` with ready-to-paste `\paperfig` snippets. |
| **Automated Build & Layout Audit** | A centralized reusable CI workflow runs TeX Live builds, TruffleHog secret scanning, and [`scripts/check_layout.py`](./scripts/check_layout.py) (unresolved refs, Overfull `\hbox`, spec lint, bottom whitespace), posting sticky audit summaries on PRs. |
| **Incremental Pages Bookshelf** | Every push to `paper/*` renders a high-DPI cover from page 1 of `main.pdf`, parses L0–L5 mastery progress from [`LEARNING_MAP.md`](./LEARNING_MAP.md), and incrementally publishes to the [GitHub Pages Bookshelf](https://xxxxxray.github.io/paper-books/). |

---

## Branches & Workflow

- **`main` (this branch)**: Clean template foundation containing shared styling, math macros, build scripts, [`WRITING_SPEC.md`](./WRITING_SPEC.md), centralized CI, and a minimal compilable example (`chapters/ch01-demo.tex`).
- **`paper/<name>` or `paper/<domain>/<name>`**: Dedicated reading-note branches per paper (e.g., `paper/fast-livo`). Using two-level naming (e.g., `paper/slam/fast-livo`, `paper/cv/3dgs`) automatically groups volumes by `<domain>` tab on the online bookshelf. Pushing triggers centralized CI from `main` (no CI/script syncing needed; to pull styling updates selectively, use `git checkout main -- preamble/...` — **never run `git merge main` into a paper branch**).
- **Working with Coding Agents**: [`AGENTS.md`](./AGENTS.md) at the repo root (referenced by `CLAUDE.md` for Claude Code) is auto-loaded by mainstream coding agents and defines how to dissect a paper, how to diagnose and record the reader's understanding, and the agent's behavioral boundaries. Just open a paper worktree and ask the agent to "read arXiv:xxxx.xxxxx with me".

---

## Quick Start

### 1. Start a New Paper Workspace

From the bare + worktree root directory, create a worktree branched from `main`:

```powershell
# Single-level branch example:
git worktree add paper/3dgs -b paper/3dgs main

# Two-level domain-grouped example (auto-grouped under the "cv" bookshelf tab):
git worktree add paper/cv/3dgs -b paper/cv/3dgs main
```

### 2. Extract Original Paper Figures (Optional)

Inside the new paper worktree, extract candidate figures from an arXiv ID, public PDF URL, or local PDF and auto-generate `figures/paper/index.md`:

```powershell
python scripts/extract_paper_images.py 2203.00893
# Or from a local PDF
python scripts/extract_paper_images.py path/to/paper.pdf
```

### 3. Build Locally

Requires **TeX Live** (recommended) or **MiKTeX** with `xelatex`, `biber`, and CJK font support. The build script runs `xelatex → biber → xelatex → xelatex` (re-running automatically if references need another pass) and outputs `main.pdf` (gitignored).

```powershell
# Windows (PowerShell)
.\build.ps1
```

```bash
# Linux / macOS
./build.sh
```

---

## Further Reference

<details>
<summary><strong>Linux Prerequisites & Local Layout Audit</strong></summary>

On Ubuntu / Debian, install the minimal TeX Live packages (or `texlive-full`):

```bash
sudo apt update
sudo apt install -y texlive-xetex texlive-lang-chinese texlive-latex-extra \
  texlive-fonts-extra texlive-bibtex-extra texlive-science biber
```

After compiling, run the same layout audit used in CI (install `pymupdf` for page count and bottom-whitespace inspection):

```bash
python scripts/check_layout.py --log main.log --pdf main.pdf
```

</details>

<details>
<summary><strong>Worktree Maintenance Commands</strong></summary>

```powershell
# List all active worktrees
git worktree list

# Selectively sync styling/macro updates from main inside a paper worktree (never run git merge main)
git checkout main -- preamble/

# Remove a finished worktree (keeps the remote branch intact)
git worktree remove paper/3dgs
```

</details>
