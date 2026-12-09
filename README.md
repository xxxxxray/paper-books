# PAPER-BOOKS

基于 ElegantBook + XeLaTeX 的论文精读讲义仓库。采用**一论文一分支**模式，将前沿论文的数学底座、逐步推导、工程直觉与自测习题整理为可复现编译的中文讲义。

## 分支约定

- `paper/<name>`：各篇论文的独立精读分支（当前分支：`paper/fast-livo`，对应 FAST-LIVO 与状态估计基础讲义）。
- 后续写作与排版规范成熟后，将抽离纯净的 `main` 分支作为跨论文复用的模板底座。

## 目录结构

```text
.
├── main.tex               # 主入口文件与封面元信息
├── elegantbook.cls        # ElegantBook 模板类
├── build.ps1              # Windows 一键完整编译脚本（XeLaTeX + Biber）
├── build.sh               # Linux / macOS 一键完整编译脚本（XeLaTeX + Biber）
├── reference.bib          # 参考文献数据库
├── WRITING_SPEC.md        # 讲义写作、符号、图表与排版约束规范
├── LEARNING_MAP.md        # 知识依赖图与掌握度追踪表
├── preamble/              # 自定义教案卡片、数学宏、表格与 TikZ 统一样式
├── chapters/              # 各章正文 .tex 源文件
├── figures/               # TikZ 矢量源码（figures/tikz/）与数值曲线图（figures/plots/）
└── figure/                # 封面与徽标静态资源
```

## 本地编译

需要安装 TeX Live 或 MiKTeX（包含 `xelatex`、`biber` 与中文字体支持）。脚本将依次执行 `xelatex -> biber -> xelatex -> xelatex`，在根目录生成 `main.pdf`（已加入 `.gitignore`，不纳入版本控制）。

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

> 提示：切换论文分支后，本地残留的 `main.pdf` 与 `*.aux` 属于未追踪文件，重新执行编译脚本即可刷新为当前分支的讲义。
