# 部署状态：容器健康 + 项目镜像
Set-Location $PSScriptRoot\..\..
docker compose ps --format "table {{.Name}}\t{{.Status}}"
$imgs = docker images --format "table {{.Repository}}:{{.Tag}}\t{{.Size}}"
$imgs[0]
$imgs | Select-String "opengauss|course"
