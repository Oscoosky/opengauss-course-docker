# 离线部署包说明（Docker 三层架构选课系统）

本包把整套环境打成一个压缩包，**目标机器不需要联网、不需要重新构建镜像**，`docker load` 之后即可运行。

## 1. 包内容

```
opengauss-course/
├─ images.tar                 # 三个镜像的完整快照（docker save 产物）
├─ compose.yaml               # 编排文件（已带 image: 名称，配合离线镜像）
├─ .env.example               # 环境变量模板
├─ load-and-run.ps1           # Windows 一键：导入镜像 + 启动
├─ load-and-run.sh            # Linux/macOS 一键：导入镜像 + 启动
├─ OFFLINE-DEPLOY.md          # 本文件
├─ README.md                  # 项目说明（架构、接口、设计）
├─ app/  web/                 # 源码，便于在目标机重新构建
└─ scripts/                   # 冒烟测试与打包脚本
```

三个镜像及大小：`enmotech/opengauss:5.0.1`（736 MB）、`opengauss-course-app:latest`（250 MB）、
`opengauss-course-web:latest`（73.7 MB），合计约 1.06 GB。

## 2. 目标机要求

| 项目 | 要求 |
|---|---|
| Docker | Docker Engine 24+ 或 Docker Desktop（Windows/macOS） |
| Compose | Docker Compose v2（`docker compose` 子命令） |
| 架构 | **linux/amd64**（三个镜像均为 x86_64；ARM 机器需开启模拟，会很慢） |
| 资源 | 内存 ≥ 8 GB（openGauss 要预留约 3.5 GB），磁盘 ≥ 10 GB |
| 权限 | Linux 上需能执行 `docker`；openGauss 容器需要 `privileged` |

## 3. 部署步骤

### Windows

```powershell
# 解压后进入目录，执行
powershell -ExecutionPolicy Bypass -File load-and-run.ps1
```

### Linux / macOS

```bash
tar -xzf opengauss-course-docker-YYYYMMDD.tar.gz
cd opengauss-course-docker && bash load-and-run.sh
```

### 手工执行（等价于上面脚本）

```bash
docker load -i images.tar              # 导入三个镜像，约 1~3 分钟
cp .env.example .env                   # 按需修改端口与口令
docker compose up -d --no-build        # 关键：--no-build 保证不重新构建
docker compose ps                      # 等到三个服务都是 healthy
```

打开 <http://localhost:8080>，接口文档在 <http://localhost:8080/docs>。

> 首次启动时数据库要执行 initdb，约 30~60 秒；应用会在启动时自动建表并写入种子数据，无需手工执行 SQL。

## 4. 验证清单

```bash
docker compose ps                                   # app/db/web 均 healthy
curl http://localhost:8080/api/health               # 返回 openGauss 版本
powershell -File scripts/smoke.ps1                  # 27 项冒烟测试（Windows）
bash -c "curl -s http://localhost:8080/api/students | head -c 200"
```

## 5. 数据说明

- 数据库数据保存在命名卷 `opengauss_course_data`，**不随镜像走**。
- 目标机首次启动会重新建表并导入 8 名学生、6 门课程、16 条选课记录。
- 想把当前数据带走，先在源机器导出：

```bash
docker exec course-db bash -c "LD_LIBRARY_PATH=/usr/local/opengauss/lib \
  /usr/local/opengauss/bin/gs_dump -U gaussdb -W 'OpenGauss@2026' postgres -f /tmp/postgres.sql"
docker cp course-db:/tmp/postgres.sql ./postgres.sql
```

目标机导入：

```bash
docker cp ./postgres.sql course-db:/tmp/postgres.sql
docker exec course-db bash -c "LD_LIBRARY_PATH=/usr/local/opengauss/lib \
  /usr/local/opengauss/bin/gsql -d postgres -U gaussdb -W 'OpenGauss@2026' -f /tmp/postgres.sql"
```

## 6. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `docker load` 报 `exec format error` / 容器起不来 | 目标机是 ARM（Apple Silicon） | 用 `--platform linux/amd64` 或换 x86 机器 |
| `docker compose up` 开始重新构建 | 本地没有同名镜像 | 用 `--no-build`；确认 `docker images` 里三个镜像都在 |
| db 容器反复重启 | 未启用 privileged 或 /dev/shm 太小 | 用包内 `compose.yaml`，不要手工改 |
| 8080 端口被占用 | 本机已有服务 | 改 `.env` 的 `WEB_PORT` 后重新 `up -d` |
| 页面中文乱码 | 客户端按 Latin-1 解码 | 用浏览器访问 |
| `Cannot connect to the Docker daemon` | Docker Desktop 未启动 | 先启动 Docker Desktop |

## 7. 卸载

```bash
docker compose down            # 停容器，保留数据卷
docker compose down -v         # 连数据一起删除
docker rmi enmotech/opengauss:5.0.1 opengauss-course-app:latest opengauss-course-web:latest
```
