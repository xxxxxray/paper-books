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

$xelatexArgs = @("-interaction=nonstopmode", "main.tex")

Invoke-Step "[1/4] 首次 XeLaTeX 编译..." "xelatex" $xelatexArgs
Invoke-Step "[2/4] Biber 处理参考文献..." "biber" @("main")
Invoke-Step "[3/4] 第二次 XeLaTeX 编译（更新引用与目录）..." "xelatex" $xelatexArgs
Invoke-Step "[4/4] 第三次 XeLaTeX 编译（收敛页码）..." "xelatex" $xelatexArgs

# 按需补跑：若页码/交叉引用仍未稳定，最多再编译 2 次
$maxExtra = 2
for ($i = 1; $i -le $maxExtra; $i++) {
    if (Select-String -Path "main.log" -Pattern 'Rerun to get', 'Please rerun LaTeX' -Quiet) {
        Invoke-Step "[补跑 $i/$maxExtra] 交叉引用尚未稳定，再编译一次..." "xelatex" $xelatexArgs
    } else {
        break
    }
}

Write-Host "编译完成：$(Join-Path $PSScriptRoot 'main.pdf')" -ForegroundColor Green
