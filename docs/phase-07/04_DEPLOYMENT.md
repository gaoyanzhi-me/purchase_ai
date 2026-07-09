# 04 部署指南

> **文档版本:** v1.0
>
> **所属阶段:** Phase 07 — Deployment
>
> **文档类型:** AI Coding Specification（部署操作手册）
>
> **前置依赖:** Phase 07 01_DOCKER.md / 02_DOCKER_COMPOSE.md / 03_NGINX.md / 05_HTTPS.md
>
> **冻结原则:** 本文档定义的部署流程、端口映射、目录结构不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改部署目标环境要求（Docker 24+ + Compose v2 + Linux x86_64）。
严禁修改目录结构（/opt/purchase-project）。
严禁修改 .env 变量名称（只能修改值）。
```

---

## 1. 文档目标

定义生产环境完整部署流程，从零开始到服务可访问，覆盖：

- 环境准备
- 代码部署
- .env 配置
- 一键启动
- HTTPS 签发
- 部署验证

---

## 2. 环境要求

### 2.1 硬件

| 指标 | 最低配置 | 推荐配置 |
|------|---------|---------|
| CPU | 2 核 | 4 核 |
| 内存 | 4 GB | 8 GB |
| 磁盘 | 40 GB SSD | 100 GB SSD |
| 网络 | 公网 IP + 开放 80/443 端口 | 公网 IP + 域名 |

### 2.2 软件

| 软件 | 版本 | 安装方式 |
|------|------|---------|
| Linux | Ubuntu 22.04 / CentOS 8 / Debian 12 | 云服务器默认 |
| Docker | 24.0+ | `curl -fsSL https://get.docker.com \| sh` |
| Docker Compose | v2.20+ | Docker 内置（`docker compose`） |
| Git | 2.40+ | `apt install git` |

### 2.3 端口

| 端口 | 用途 | 必须开放 |
|------|------|---------|
| 80 | HTTP 入口 | 是（公网） |
| 443 | HTTPS 入口 | 是（公网） |
| 3306 | MySQL | 否（仅内网） |
| 6379 | Redis | 否（仅内网） |
| 9000 | MinIO API | 否（仅内网） |
| 9001 | MinIO Console | 否（可选，管理用） |

---

## 3. 部署步骤

### 步骤 1：安装 Docker

```bash
# Ubuntu 22.04 一键安装
curl -fsSL https://get.docker.com | sh

# 添加当前用户到 docker 组
sudo usermod -aG docker $USER

# 重新登录或刷新组权限
newgrp docker

# 验证
docker --version
docker compose version
```

### 步骤 2：创建项目目录

```bash
# 标准部署路径
sudo mkdir -p /opt/purchase-project
sudo chown $USER:$USER /opt/purchase-project
cd /opt/purchase-project
```

### 步骤 3：克隆代码

```bash
git clone <仓库地址> .
# 或从 tar.gz 解压
```

### 步骤 4：配置 .env

```bash
# 复制模板
cp .env.example .env

# 编辑 .env 文件（必须修改带 ⚠️ 的项）
vim .env
```

```env
# .env — 生产环境变量模板
# ⚠️ 标记的项必须修改，其余保持默认

# ── ⚠️ 安全密钥（必须修改，建议 openssl rand -hex 32）──
JWT_SECRET_KEY=change-me-to-a-random-64-char-string
MYSQL_ROOT_PASSWORD=change-me-root-password
MYSQL_PASSWORD=change-me-user-password
REDIS_PASSWORD=change-me-redis-password
MINIO_ROOT_PASSWORD=change-me-minio-password

# ── ⚠️ AI API 密钥（必须配置）──
DEEPSEEK_API_KEY=sk-your-deepseek-api-key
QWEN_VL_API_KEY=sk-your-qwen-vl-api-key

# ── 数据库配置 ──
MYSQL_DATABASE=purchase_db
MYSQL_USER=purchase
MYSQL_PORT=3306

# ── Redis 配置 ──
REDIS_PORT=6379

# ── MinIO 配置 ──
MINIO_ROOT_USER=minioadmin
MINIO_BUCKET=purchase-files
MINIO_API_PORT=9000
MINIO_CONSOLE_PORT=9001

# ── App 配置 ──
APP_NAME=采购智能 AI Agent
APP_VERSION=1.0.0
APP_ENV=production

# ── JWT 配置 ──
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=120
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# ── HTTPS 证书路径（使用 Let's Encrypt 时设置）──
CERT_PATH=./docker/nginx/certs

# ── 服务端口 ──
BACKEND_PORT=8000
HTTPS_PORT=443
```

### 步骤 5：创建必要目录

```bash
# 创建上传目录和证书目录
mkdir -p docker/nginx/certs
mkdir -p docker/mysql

# 创建 MySQL 初始化脚本（参考 02_DOCKER_COMPOSE.md 第7节）
vim docker/mysql/init.sql
```

### 步骤 6：构建并启动

```bash
# 构建镜像
docker compose -f docker/docker-compose.yml build

# 后台启动所有服务
docker compose -f docker/docker-compose.yml up -d

# 查看启动日志（等待所有服务 healthy）
docker compose -f docker/docker-compose.yml logs -f
```

### 步骤 7：配置 HTTPS（详见 05_HTTPS.md）

```bash
# 使用 Let's Encrypt 签发证书（需要域名 + DNS 解析到本机）
# 先确保 HTTP 80 端口可访问

# 安装 certbot
sudo apt install certbot

# 签发证书
sudo certbot certonly --standalone -d your-domain.com

# 复制证书到 Nginx 挂载目录
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem docker/nginx/certs/
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem docker/nginx/certs/

# 重启 Frontend 容器加载证书
docker compose -f docker/docker-compose.yml restart frontend
```

### 步骤 8：部署验证

```bash
# 1. 健康检查
curl http://localhost/api/v1/health
# 预期: {"code":0,"message":"ok"}

# 2. 登录测试
curl -X POST http://localhost/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
# 预期: {"code":0,"data":{"access_token":"eyJ...",...}}

# 3. 验证前端
curl http://localhost/
# 预期: HTTP 200 + HTML 内容

# 4. 查看所有容器状态
docker compose -f docker/docker-compose.yml ps
# 预期: 全部 5 个服务状态为 "Up (healthy)"
```

---

## 4. 一键部署脚本

```bash
#!/bin/bash
# deploy.sh — 一键部署脚本
# ──────────────────────────────────────────
set -euo pipefail

PROJECT_DIR="/opt/purchase-project"
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

echo_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
echo_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# 1. 环境检查
echo_info "检查 Docker 环境..."
if ! command -v docker &>/dev/null; then
    echo_error "请先安装 Docker"
    exit 1
fi

# 2. 进入项目目录
cd "$PROJECT_DIR"

# 3. 检查 .env
if [ ! -f .env ]; then
    echo_error ".env 文件不存在，请先创建"
    echo_info "cp .env.example .env && vim .env"
    exit 1
fi

# 4. 创建必要目录
echo_info "创建必要目录..."
mkdir -p docker/nginx/certs docker/mysql

# 5. 停止旧服务
echo_info "停止旧服务..."
docker compose -f docker/docker-compose.yml down 2>/dev/null || true

# 6. 构建镜像
echo_info "构建 Docker 镜像..."
docker compose -f docker/docker-compose.yml build --no-cache

# 7. 启动服务
echo_info "启动服务..."
docker compose -f docker/docker-compose.yml up -d

# 8. 等待健康检查
echo_info "等待服务就绪..."
sleep 10

# 9. 验证
echo_info "验证部署..."
if curl -sf http://localhost/api/v1/health > /dev/null; then
    echo_info "部署成功！访问 http://$(hostname -I | awk '{print $1}')"
else
    echo_error "部署可能存在问题，请检查日志"
    echo_info "docker compose -f docker/docker-compose.yml logs --tail=50"
fi
```

---

## 5. 云平台适配

### 5.1 阿里云 ECS

```bash
# 安全组规则
入方向: 80/443 → 0.0.0.0/0
入方向: 22 → 办公 IP（SSH）

# 推荐配置
ecs.c6.large（2vCPU 4GB）+ 40GB ESSD PL0 云盘
```

### 5.2 腾讯云 CVM

```bash
# 安全组规则
入方向: TCP:80, TCP:443 → 0.0.0.0/0
入方向: TCP:22 → 特定 IP

# 推荐配置
S5.MEDIUM4（2vCPU 4GB）+ 50GB 高性能云硬盘
```

---

## 6. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整部署流程 |
