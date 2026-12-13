# 把整套 Docker 环境打成离线包：镜像 + 编排文件 + 源码 + 一键脚本
# 用法：powershell -ExecutionPolicy Bypass -File scripts/package.ps1
param(
    [string]$OutDir = "",
    [string]$Version = (Get-Date -Format "yyyyMMdd")
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot          # opengauss-course
if (-not $OutDir) { $OutDir = Join-Path $root "dist" }

$stage = Join-Path $env:TEMP ("ogpkg_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
$pkg = Join-Path $stage "opengauss-course-docker"
New-Item -ItemType Directory -Force -Path $pkg | Out-Null

try {
    # 1. 导出镜像
    Write-Host "[1/4] 导出镜像（约 1.1 GB）..." -ForegroundColor Cyan
    $images = @("enmotech/opengauss:5.0.1", "opengauss-course-app:latest", "opengauss-course-web:latest")
    foreach ($i in $images) {
        docker image inspect $i *> $null
        if ($LASTEXITCODE -ne 0) { throw "本地缺少镜像 $i，请先 docker compose up -d --build" }
    }
    docker save -o (Join-Path $pkg "images.tar") @images
    if ($LASTEXITCODE -ne 0) { throw "docker save 失败" }

    # 2. 复制部署所需文件
    Write-Host "[2/4] 收集文件..." -ForegroundColor Cyan
    Copy-Item (Join-Path $root "compose.yaml"), (Join-Path $root ".env.example"),
              (Join-Path $root "README.md") $pkg
    foreach ($d in @("app", "web", "scripts")) {
        Copy-Item (Join-Path $root $d) $pkg -Recurse -Force
    }
    # 清理不该进包的文件
    Get-ChildItem $pkg -Recurse -Include "__pycache__", "*.pyc", ".venv" -Force |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Copy-Item (Join-Path $PSScriptRoot "offline\OFFLINE-DEPLOY.md"), (Join-Path $PSScriptRoot "offline\load-and-run.ps1"),
              (Join-Path $PSScriptRoot "offline\load-and-run.sh") $pkg
    # bash 脚本换成 LF 换行
    $sh = Join-Path $pkg "load-and-run.sh"
    $text = [System.IO.File]::ReadAllText($sh, [System.Text.Encoding]::UTF8) -replace "`r`n", "`n"
    [System.IO.File]::WriteAllText($sh, $text, (New-Object System.Text.UTF8Encoding($false)))

    # 3. 校验 compose 可用
    Write-Host "[3/4] 校验 compose.yaml..." -ForegroundColor Cyan
    Push-Location $pkg
    docker compose --env-file .env.example config --quiet
    if ($LASTEXITCODE -ne 0) { throw "compose.yaml 校验失败" }
    Pop-Location

    # 4. 打包
    Write-Host "[4/4] 压缩打包（几分钟，取决于磁盘速度）..." -ForegroundColor Cyan
    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
    $tar = Join-Path $OutDir "opengauss-course-docker-$Version.tar.gz"
    if (Test-Path $tar) { Remove-Item $tar -Force }
    tar -czf $tar -C $stage "opengauss-course-docker"
    if ($LASTEXITCODE -ne 0) { throw "tar 打包失败" }

    $sizeMB = [math]::Round((Get-Item $tar).Length / 1MB, 1)
    Write-Host ""
    Write-Host "打包完成：$tar（$sizeMB MB）" -ForegroundColor Green
    Write-Host "校验：tar -tzf `"$tar`" | Select-Object -First 12"
}
finally {
    if (Test-Path $stage) { Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue }
}
