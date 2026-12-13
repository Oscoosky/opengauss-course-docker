# openGauss 三层架构选课系统（Docker Compose）

一个可以直接跑起来的三层架构 Web 应用：**表示层 / 业务逻辑层 / 数据层**各自独立成容器，由 Docker Compose 编排，数据层用国产数据库 openGauss。

![界面截图](docs/screenshot.png)

```
                    浏览器
                      │  HTTP :8080
        ┌─────────────▼──────────────┐
        │  web（表示层）              │  Nginx + 原生 JS 页面
        │  nginxinc/nginx-unprivileged│  只做：发静态文件、反代 /api
        └─────────────┬──────────────┘
                      │  /api/** → http://app:8000
        ┌─────────────▼──────────────┐
        │  app（业务逻辑层）          │  FastAPI + psycopg2
        │  python:3.12-slim           │  校验、事务、并发控制
        └─────────────┬──────────────┘
                      │  TCP :5432
        ┌─────────────▼──────────────┐
        │  db（数据层）               │  openGauss 5.0.1
        │  enmotech/opengauss:5.0.1   │  表结构、约束、聚合查询
        └────────────────────────────┘
```

## 1. 三层分别负责什么

| 层次 | 容器 | 技术 | 职责 | 不该做的事 |
|---|---|---|---|---|
| 表示层 | `web` | Nginx 1.27 + 原生 JS | 渲染页面、转发 `/api`、静态缓存、gzip | 不拼 SQL、不判断业务规则 |
| 业务逻辑层 | `app` | FastAPI + psycopg2 | 参数校验、事务边界、容量/重复校验、错误码 | 不返回 HTML，不直接对外暴露 |
| 数据层 | `db` | openGauss 5.0.1 | 表结构、主外键、唯一约束、CHECK、聚合 | 不做业务判断 |

代码里是三层结构，不是三层架构一张皮：

```
app/main.py        # HTTP 接口层：解析请求 → 调 service → 错误映射
app/service.py     # 业务层：规则、事务（选课加锁）、领域异常
app/repository.py  # 仓储层：只写 SQL
app/db.py          # 基础设施：连接池、事务上下文
```

## 2. 目录结构

```
opengauss-course/
├─ compose.yaml              # 编排：3 个服务、2 个网络、1 个数据卷
├─ .env.example              # 环境变量模板（复制成 .env）
├─ app/
│  ├─ Dockerfile             # 多阶段思路：先装依赖再拷代码，非 root 运行
│  ├─ requirements.txt
│  ├─ main.py                # 接口层
│  ├─ service.py             # 业务层
│  ├─ repository.py          # 仓储层
│  ├─ db.py                  # 连接池 / 事务
│  ├─ bootstrap.py           # 启动时装表结构 + 种子数据（幂等）
│  └─ sql/{schema.sql,seed.sql}
├─ web/
│  ├─ Dockerfile             # 非 root Nginx，监听 8080
│  ├─ nginx.conf             # 静态站点 + /api 反向代理
│  └─ static/{index.html,app.js,style.css}
└─ scripts/smoke.ps1         # 27 项冒烟测试
```

## 3. 快速开始

```powershell
cd opengauss-course
copy .env.example .env          # 按需改端口/密码
docker compose up -d --build
docker compose ps               # 等到三个服务都是 healthy
```

首次启动要拉 openGauss 镜像（约 736 MB）并初始化数据库，约 **1~3 分钟**；之后启动只要十几秒。

打开：

| 地址 | 说明 |
|---|---|
| <http://localhost:8080> | 应用页面 |
| <http://localhost:8080/docs> | FastAPI 交互式文档（经 Nginx 反代） |
| `localhost:15432` | openGauss，供 DBeaver / gsql 调试（可在 compose 里删掉） |

数据库连接（调试用）：`host=127.0.0.1 port=15432 user=gaussdb password=OpenGauss@2026 dbname=postgres`

停止 / 彻底清除：

```powershell
docker compose down        # 停容器，保留数据卷
docker compose down -v     # 连数据卷一起删（下次启动重新建库+种子数据）
```

## 4. 接口一览

| 方法 | 路径 | 说明 | 关键状态码 |
|---|---|---|---|
| GET | `/api/health` | 服务 + 数据库健康 | 200 / 503 |
| GET | `/api/students` | 学生列表（含选课门数） | 200 |
| POST | `/api/students` | 新增学生 | 201 / 409 / 422 |
| DELETE | `/api/students/{id}` | 删除学生（级联删选课） | 204 / 404 |
| GET | `/api/students/{id}/transcript` | 成绩单 + 加权平均 | 200 / 404 |
| GET | `/api/courses` | 课程列表（含已选人数） | 200 |
| POST | `/api/courses` | 新增课程 | 201 / 409 / 422 |
| DELETE | `/api/courses/{id}` | 删除课程 | 204 / 404 |
| GET | `/api/courses/{id}/enrollments` | 课程名单 | 200 / 404 |
| POST | `/api/enrollments` | 选课（事务 + 容量校验） | 201 / 404 / 409 |
| PATCH | `/api/enrollments/{id}` | 录入/清空成绩 | 200 / 404 / 422 |
| DELETE | `/api/enrollments/{id}` | 退课 | 204 / 404 |
| GET | `/api/stats/courses` | 课程维度统计（满员率、平均分…） | 200 |

错误统一返回 `{"detail": "人话描述"}`：`404` 不存在、`409` 冲突（重复学号/重复选课/课程已满）、`422` 参数不合法。

## 5. 数据模型

```
students 1 ──< enrollments >── 1 courses
```

- `enrollments` 上有 `UNIQUE(student_id, course_id)`：数据库层兜底「同一门课只能选一次」。
- `CHECK(score BETWEEN 0 AND 100)`、`CHECK(capacity > 0)`：约束写在库里，不只写在代码里。
- 外键 `ON DELETE CASCADE`：删学生/课程时选课记录自动清理，业务层不用手写级联。
- 选课用 `SELECT ... FOR UPDATE` 锁住课程行再数人数，避免并发下超选。
- 种子数据全部为虚构数据：学号从 20240001 起、姓名统一为 `U+学号`、课程编号 C01～C11，不对应任何真实学生。

## 6. 容器化的几个关键设计

1. **分层构建缓存**：`app/Dockerfile` 先 `COPY requirements.txt` 再 `pip install`，最后才拷代码——改业务代码不会重装依赖（本机实测改代码重建 3 秒内）。
2. **非 root 运行**：`app` 用 `uid=10001`，`web` 用 `nginxinc/nginx-unprivileged` 镜像（`uid=101`，容器内监听 8080）。`docker exec course-web id` 可验证。
3. **健康检查 + 启动顺序**：`app` 依赖 `db: condition: service_healthy`，`web` 依赖 `app: service_healthy`，所以不会出现「应用先起来、数据库还没好」的经典翻车。`db` 的 `start_period` 给到 90s（openGauss 首次 initdb 慢）。
4. **网络隔离**：`frontend`（web+app）和 `backend`（app+db）两个网络，`db` 不在 `frontend` 里，所以 web 容器连 `db` 的名字都解析不到——表示层无法绕过业务层直连数据库。
5. **数据持久化**：命名卷 `opengauss_course_data` 挂在 `/var/lib/opengauss`，`down` 不丢数据，`down -v` 才清库。
6. **配置外置**：密码、端口走 `.env`，`compose.yaml` 里用 `${DB_PASSWORD:?...}`，缺变量直接报错而不是静默用弱口令；`.env` 已在 `.gitignore`。
7. **幂等初始化**：`bootstrap.py` 启动时执行 `CREATE TABLE IF NOT EXISTS`，只在表为空时灌种子数据，重复 `up` 不会重复插入。

## 7. 常用命令

```powershell
docker compose ps                       # 状态
docker compose logs -f app              # 业务层日志
docker compose logs -f db               # 数据库日志
docker compose up -d --build app        # 只重建业务层
docker compose restart app              # 重启业务层

# 进容器里用 gsql 查数据
docker exec -it course-db bash
LD_LIBRARY_PATH=/usr/local/opengauss/lib /usr/local/opengauss/bin/gsql -d postgres -U gaussdb -W 'OpenGauss@2026' -c '\dt'

# 重新初始化数据库（清空所有数据）
docker compose down -v; docker compose up -d
```

## 8. 验证

```powershell
powershell -ExecutionPolicy Bypass -File scripts/smoke.ps1
```

当前实测结果：**通过 27 项，失败 0 项**，覆盖首页、`/docs`、健康检查、openGauss 版本、中文编码、学号唯一约束、非法参数、重复选课、超容量拒绝、成绩越界、级联删除等。

## 9. 踩坑记录（都是实测踩出来的）

| 现象 | 原因 | 解决 |
|---|---|---|
| `could not start server`，容器反复重启 | openGauss 要读 cgroup、预留 >3GB 共享内存 | `privileged: true` + `shm_size: "1gb"` |
| `ERROR: role "gaussdb" already exists`，退出码 3 | 又显式设了 `GS_USERNAME=gaussdb`，镜像重复建角色 | 不设 `GS_USERNAME`，镜像默认用户就是 `gaussdb` |
| 健康检查一直 unhealthy，退出码 127 | `gsql` 不在 PATH，且缺 `LD_LIBRARY_PATH`（报 `libxml2.so.2` 找不到） | 用绝对路径 `/usr/local/opengauss/bin/gsql` 并设 `LD_LIBRARY_PATH=/usr/local/opengauss/lib` |
| `docker pull` 超时 | Docker Hub 直连不可用 | 配置镜像加速（本机用的是 `docker.1ms.run` / `docker.1panel.live` / `hub.rat.dev`） |
| 页面中文显示成 `å­å` | 客户端按 Latin-1 解码，服务端其实是对的 | 用 UTF-8 解码响应，或直接看浏览器 |
| `.ps1` 脚本报语法错 | Windows PowerShell 5.1 把无 BOM 的 UTF-8 当 GBK 读 | 脚本存为 **UTF-8 with BOM** |

## 10. 可以继续加的东西

- 表示层换 Vue/React + Vite 多阶段构建（`npm run build` → `COPY --from=build /dist`）
- 业务层加 JWT 鉴权、Redis 缓存、限流
- 数据层加读写分离 / 备份容器（`gs_dump` 定时任务）
- 加 `healthcheck` 到 CI，用 GitHub Actions 跑 `scripts/smoke.ps1`
- openGauss 换成主备（`gs_ctl build`）演示高可用

## 11. 打包成离线 tar.gz 环境

目标机器不联网、不重新构建镜像也能跑起来：

```powershell
# 源机器：打包（镜像 + 编排 + 源码 + 一键脚本）
powershell -ExecutionPolicy Bypass -File scripts/package.ps1
# 产物：dist/opengauss-course-docker-YYYYMMDD.tar.gz（约 245 MB）

# 目标机器：一条命令部署
tar -xzf opengauss-course-docker-YYYYMMDD.tar.gz
cd opengauss-course-docker
powershell -ExecutionPolicy Bypass -File load-and-run.ps1   # Windows
bash load-and-run.sh                                        # Linux / macOS
```

包内核是由 `docker save` 导出的三个镜像（`images.tar`），`docker load` 后配合 `docker compose up -d --no-build`
直接启动，不会触发重新构建。镜像合计约 1.06 GB，压缩后约 245 MB。

详细说明见包内 `OFFLINE-DEPLOY.md`（环境要求、手工步骤、数据迁移、常见问题）。