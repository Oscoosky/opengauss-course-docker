# 用真实终端窗口抓四张命令行截图（X: 短路径 + PrintWindow 不受遮挡）
$ErrorActionPreference = "Stop"
$root = "D:\college\00study\大三上学期\数据库原理（双语）\opengauss-course"
$doc = Join-Path $root "docs"
$cap = Join-Path $doc "capture_real.ps1"
$drive = "X:"

if (Test-Path "$drive\") { cmd /c "subst $drive /d" | Out-Null }
cmd /c "subst $drive `"$root`"" | Out-Null
Start-Sleep -Milliseconds 500
if (-not (Test-Path "$drive\compose.yaml")) { Write-Host "subst 失败"; exit 1 }

$shots = @(
    @{ Out = "term_ps.png";           Tag = "shot-ps";    Rows = 14; Cmd = ".\docs\shots\ps.ps1" },
    @{ Out = "term_gsql.png";         Tag = "shot-gsql";  Rows = 14; Cmd = ".\docs\shots\gsql.ps1" },
    @{ Out = "term_smoke.png";        Tag = "shot-smoke"; Rows = 26; Cmd = ".\docs\shots\smoke.ps1" },
    @{ Out = "term_concurrency.png";  Tag = "shot-conc";  Rows = 18; Cmd = ".\docs\shots\conc.ps1" }
)

foreach ($s in $shots) {
    $out = Join-Path $doc $s.Out
    Remove-Item $out -ErrorAction SilentlyContinue
    & powershell -NoProfile -ExecutionPolicy Bypass -File $cap -Out $out -Command $s.Cmd `
        -WorkDir "$drive\" -Tag $s.Tag -Cols 74 -Rows $s.Rows -WaitSeconds 10
    if (Test-Path $out) { Write-Host ("OK  {0}  {1} KB" -f $s.Out, [math]::Round((Get-Item $out).Length / 1KB)) }
    else { Write-Host ("FAIL {0}" -f $s.Out) }
}

cmd /c "subst $drive /d" | Out-Null
