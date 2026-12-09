# 一键完整编译讲义（Windows PowerShell：生成目录、交叉引用与参考文献）
$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

function Invoke-Step {
    param(
        [string]$Label,
        [string]$Exe,
        [string[]]$ArgsList
    )
    Write-Host $Label -ForegroundColor Cyan
    & $Exe @ArgsList
    if ($LASTEXITCODE -ne 0) {
        throw "步骤失败（exit code $LASTEXITCODE）：$Exe $($ArgsList -join ' ')"
    }
}

Invoke-Step "[1/4] 首次 XeLaTeX 编译..." "xelatex" @("-interaction=nonstopmode", "main.tex")
Invoke-Step "[2/4] Biber 处理参考文献..." "biber" @("main")
Invoke-Step "[3/4] 第二次 XeLaTeX 编译（更新引用与目录）..." "xelatex" @("-interaction=nonstopmode", "main.tex")
Invoke-Step "[4/4] 第三次 XeLaTeX 编译（收敛页码）..." "xelatex" @("-interaction=nonstopmode", "main.tex")

Write-Host "编译完成：$(Join-Path $PSScriptRoot 'main.pdf')" -ForegroundColor Green
