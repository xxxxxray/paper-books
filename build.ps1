# 一键完整编译 FAST-LIVO 讲义（生成目录、交叉引用与参考文献）
$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

Write-Host "[1/4] 首次 XeLaTeX 编译..." -ForegroundColor Cyan
xelatex -interaction=nonstopmode main.tex

Write-Host "[2/4] Biber 处理参考文献..." -ForegroundColor Cyan
biber main

Write-Host "[3/4] 第二次 XeLaTeX 编译（更新引用与目录）..." -ForegroundColor Cyan
xelatex -interaction=nonstopmode main.tex

Write-Host "[4/4] 第三次 XeLaTeX 编译（收敛页码）..." -ForegroundColor Cyan
xelatex -interaction=nonstopmode main.tex

Write-Host "编译完成：$(Join-Path $PSScriptRoot 'main.pdf')" -ForegroundColor Green
