#!/usr/bin/env bash
# 一键部署：导入镜像 -> 准备 .env -> 启动 -> 等待 healthy
set -e
cd "$(dirname "$0")"

if [ ! -f images.tar ]; then
  echo "找不到 images.tar，请确认已解压完整压缩包" >&2
  exit 1
fi

echo "[1/4] 导入镜像（约 1~3 分钟）..."
docker load -i images.tar

echo "[2/4] 准备环境变量..."
if [ ! -f .env ]; then
  cp .env.example .env
  echo "  已从 .env.example 生成 .env（端口 8080，口令 OpenGauss@2026）"
else
  echo "  已存在 .env，保持不变"
fi

echo "[3/4] 启动容器（首次需 30~60 秒初始化数据库）..."
docker compose up -d --no-build

echo "[4/4] 等待服务就绪..."
ok=0
for i in $(seq 1 40); do
  sleep 5
  if curl -sf http://localhost:8080/api/health >/dev/null 2>&1; then ok=1; break; fi
  echo "  等待中... $((i * 5))s"
done

docker compose ps
if [ "$ok" = "1" ]; then
  echo ""
  echo "部署完成：http://localhost:8080"
  echo "接口文档：http://localhost:8080/docs"
else
  echo ""
  echo "服务尚未就绪，请执行 docker compose logs -f 检查"
  exit 1
fi
