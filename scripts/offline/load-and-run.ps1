# 一键部署：导入镜像 -> 准备 .env -> 启动 -> 等待 healthy
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

if (-not (Test-Path "images.tar")) {
    Write-Host "找不到 images.tar，请确认已解压完整压缩包" -ForegroundColor Red
    exit 1
}

Write-Host "[1/4] 导入镜像（约 1~3 分钟，请耐心等待）..." -ForegroundColor Cyan
docker load -i images.tar
if ($LASTEXITCODE -ne 0) { Write-Host "镜像导入失败" -ForegroundColor Red; exit 1 }

Write-Host "[2/4] 准备环境变量..." -ForegroundColor Cyan
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "  已从 .env.example 生成 .env（端口 8080，口令 OpenGauss@2026）"
} else {
    Write-Host "  已存在 .env，保持不变"
}

Write-Host "[3/4] 启动容器（首次需 30~60 秒初始化数据库）..." -ForegroundColor Cyan
docker compose up -d --no-build
if ($LASTEXITCODE -ne 0) { Write-Host "启动失败，请查看 docker compose logs" -ForegroundColor Red; exit 1 }

Write-Host "[4/4] 等待服务就绪..." -ForegroundColor Cyan
$ok = $false
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Seconds 5
    try {
        $r = Invoke-WebRequest "http://localhost:8080/api/health" -UseBasicParsing -TimeoutSec 3
        if ($r.StatusCode -eq 200) { $ok = $true; break }
    } catch { }
    Write-Host "  等待中... ($((($i + 1) * 5))s)"
}

docker compose ps
if ($ok) {
    Write-Host "`n部署完成：http://localhost:8080" -ForegroundColor Green
    Write-Host "接口文档：http://localhost:8080/docs" -ForegroundColor Green
    Start-Process "http://localhost:8080"
} else {
    Write-Host "`n服务尚未就绪，请执行 docker compose logs -f 检查" -ForegroundColor Yellow
}
