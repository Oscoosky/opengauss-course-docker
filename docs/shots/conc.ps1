# 并发选课测试
Set-Location $PSScriptRoot\..\..
$py = "D:\DevEnv\anaconda3\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
& $py "$PSScriptRoot\..\concurrency_test.py"
