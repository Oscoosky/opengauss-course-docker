# 冒烟测试（只保留末尾，便于截图里看到“通过 27 项”）
Set-Location $PSScriptRoot\..\..
& .\scripts\smoke.ps1 6>&1 | Select-Object -Last 15
