# 02 Docker Compose 编排

> **文档版本:** v1.0
>
> **所属阶段:** Phase 07 — Deployment
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 05 01_SCOPE_SIMPLIFICATION.md / Phase 07 01_DOCKER.md
>
> **冻结原则:** 本文档定义的服务拓扑、端口映射、卷挂载、网络隔离不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增或删除 Compose 服务（固定 5 个：backend / frontend / mysql / redis / minio）。
严禁修改端口映射（80 / 3306 / 6379 / 9000 / 9001）。
严禁修改网络拓扑（purchase-network bridge 网络）。
严禁在 compose 文件中硬编码密码（一律通过 .env 注入）。
严禁使用 host 网络模式（必须使用自定义 bridge 网络）。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台 Docker Compose 编排方案，包括：

- 5 个服务的完整 compose 定义
- 网络隔离与通信
- 数据卷持久化
- 健康检查机制
- 环境变量注入
- 启动顺序控制

---

## 2. 服务拓扑

```
┌─────────────────────────────────────────────────────┐
│               purchase-network (bridge)              │
│                                                      │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐         │
│  │  mysql   │   │  redis   │   │  minio   │         │
│  │  :3306   │   │  :6379   │   │:9000:9001│         │
│  └────┬─────┘   └────┬─────┘   └────┬─────┘         │
│       │               │               │              │
│       └───────────────┼───────────────┘              │
│                       │                              │
│                 ┌─────┴──────┐                       │
│                 │  backend   │                       │
│                 │  :8000     │                       │
│                 └─────┬──────┘                       │
│                       │                              │
│                 ┌─────┴──────┐                       │
│                 │  frontend  │                       │
│                 │  :80       │ ←── 用户访问           │
│                 └────────────┘                       │
│                                                      │
│  Volumes:  mysql_data / redis_data / minio_data       │
└─────────────────────────────────────────────────────┘
```

---

## 3. docker-compose.yml

```yaml
# docker/docker-compose.yml
# ──────────────────────────────────────────────
# 采购智能 AI Agent 平台 — Docker Compose 编排
# 适用环境: Linux x86_64 + Docker 24+ + Compose v2
# ──────────────────────────────────────────────

version: "3.8"

# ==============================================
# 服务定义
# ==============================================
services:

  # ── MySQL 8 ──
  mysql:
    image: mysql:8.0
    container_name: purchase-mysql
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: ${MYSQL_DATABASE:-purchase_db}
      MYSQL_USER: ${MYSQL_USER:-purchase}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
      TZ: Asia/Shanghai
    ports:
      - "${MYSQL_PORT:-3306}:3306"
    volumes:
      - mysql_data:/var/lib/mysql
      - ./docker/mysql/init.sql:/docker-entrypoint-initdb.d/01-init.sql:ro
    command:
      - --character-set-server=utf8mb4
      - --collation-server=utf8mb4_unicode_ci
      - --default-authentication-plugin=mysql_native_password
      - --max_connections=200
      - --max_allowed_packet=64M
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost", "-u", "root", "-p${MYSQL_ROOT_PASSWORD}"]
      interval: 10s
      timeout: 5s
      start_period: 30s
      retries: 5
    networks:
      - purchase-network

  # ── Redis 7 ──
  redis:
    image: redis:7-alpine
    container_name: purchase-redis
    restart: unless-stopped
    command:
      - redis-server
      - --appendonly yes
      - --requirepass ${REDIS_PASSWORD}
      - --maxmemory 256mb
      - --maxmemory-policy allkeys-lru
    ports:
      - "${REDIS_PORT:-6379}:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "--raw", "incr", "ping"]
      interval: 10s
      timeout: 5s
      start_period: 10s
      retries: 5
    networks:
      - purchase-network

  # ── MinIO ──
  minio:
    image: minio/minio:latest
    container_name: purchase-minio
    restart: unless-stopped
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ROOT_USER:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD}
      TZ: Asia/Shanghai
    ports:
      - "${MINIO_API_PORT:-9000}:9000"
      - "${MINIO_CONSOLE_PORT:-9001}:9001"
    volumes:
      - minio_data:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 15s
      timeout: 5s
      start_period: 15s
      retries: 3
    networks:
      - purchase-network

  # ── Backend (FastAPI) ──
  backend:
    build:
      context: .
      dockerfile: docker/Dockerfile.backend
    image: purchase-backend:latest
    container_name: purchase-backend
    restart: unless-stopped
    environment:
      # 数据库
      DATABASE_URL: mysql+pymysql://${MYSQL_USER:-purchase}:${MYSQL_PASSWORD}@mysql:3306/${MYSQL_DATABASE:-purchase_db}
      # Redis
      REDIS_URL: redis://:${REDIS_PASSWORD}@redis:6379/0
      # MinIO
      MINIO_ENDPOINT: minio:9000
      MINIO_ACCESS_KEY: ${MINIO_ROOT_USER:-minioadmin}
      MINIO_SECRET_KEY: ${MINIO_ROOT_PASSWORD}
      MINIO_BUCKET: ${MINIO_BUCKET:-purchase-files}
      # DeepSeek LLM
      DEEPSEEK_API_KEY: ${DEEPSEEK_API_KEY}
      DEEPSEEK_BASE_URL: ${DEEPSEEK_BASE_URL:-https://api.siliconflow.cn/v1}
      DEEPSEEK_MODEL: ${DEEPSEEK_MODEL:-deepseek-ai/DeepSeek-V3}
      # Qwen-VL (文件解析)
      QWEN_VL_API_KEY: ${QWEN_VL_API_KEY:-${DEEPSEEK_API_KEY}}
      QWEN_VL_BASE_URL: ${QWEN_VL_BASE_URL:-https://api.siliconflow.cn/v1}
      QWEN_VL_MODEL: ${QWEN_VL_MODEL:-Qwen/Qwen2-VL-72B-Instruct}
      # JWT
      JWT_SECRET_KEY: ${JWT_SECRET_KEY}
      JWT_ALGORITHM: ${JWT_ALGORITHM:-HS256}
      JWT_ACCESS_TOKEN_EXPIRE_MINUTES: ${JWT_ACCESS_TOKEN_EXPIRE_MINUTES:-120}
      JWT_REFRESH_TOKEN_EXPIRE_DAYS: ${JWT_REFRESH_TOKEN_EXPIRE_DAYS:-7}
      # App
      APP_NAME: ${APP_NAME:-采购智能 AI Agent}
      APP_VERSION: ${APP_VERSION:-1.0.0}
      APP_ENV: ${APP_ENV:-production}
      TZ: Asia/Shanghai
    ports:
      - "${BACKEND_PORT:-8000}:8000"
    depends_on:
      mysql:
        condition: service_healthy
      redis:
        condition: service_healthy
      minio:
        condition: service_healthy
    volumes:
      - uploads_data:/app/uploads
    networks:
      - purchase-network

  # ── Frontend (Nginx + SPA) ──
  frontend:
    build:
      context: .
      dockerfile: docker/Dockerfile.frontend
    image: purchase-frontend:latest
    container_name: purchase-frontend
    restart: unless-stopped
    ports:
      - "80:80"
      - "${HTTPS_PORT:-443}:443"
    depends_on:
      - backend
    volumes:
      # 证书挂载（HTTPS 时使用）
      - ${CERT_PATH:-./docker/nginx/certs}:/etc/nginx/certs:ro
    networks:
      - purchase-network

# ==============================================
# 数据卷
# ==============================================
volumes:
  mysql_data:
    name: purchase-mysql-data
    driver: local
  redis_data:
    name: purchase-redis-data
    driver: local
  minio_data:
    name: purchase-minio-data
    driver: local
  uploads_data:
    name: purchase-uploads
    driver: local

# ==============================================
# 网络
# ==============================================
networks:
  purchase-network:
    name: purchase-network
    driver: bridge
```

---

## 4. 网络设计

### 4.1 网络隔离

| 网络 | 类型 | 范围 | 服务 |
|------|------|------|------|
| purchase-network | bridge | 容器间通信 | 全部 5 个服务 |
| host（不推荐） | host | 宿主机 | 仅调试 |

### 4.2 内部通信

| 方向 | 方式 | 地址 |
|------|------|------|
| Frontend → Backend | proxy_pass | `backend:8000` |
| Backend → MySQL | pymysql | `mysql:3306` |
| Backend → Redis | redis-py | `redis:6379` |
| Backend → MinIO | boto3 | `minio:9000` |

### 4.3 外部暴露

| 端口 | 服务 | 用途 | 公网暴露 |
|------|------|------|---------|
| 80 | frontend | HTTP 入口（+ 静态文件） | 是 |
| 443 | frontend | HTTPS 入口 | 是 |
| 3306 | mysql | 数据库连接（仅调试用） | 否（防火墙限制） |
| 6379 | redis | 缓存（仅调试用） | 否 |
| 9000 | minio | 对象存储 API | 否 |
| 9001 | minio | MinIO 管理控制台 | 否 |

---

## 5. 数据卷

| 卷 | 映射 | 大小预估 | 备份策略 |
|-----|------|---------|---------|
| mysql_data | MySQL 数据文件 | 1~10GB | 每日 `mysqldump` |
| redis_data | AOF 持久化文件 | 100MB~1GB | 非关键，可重建 |
| minio_data | 上传文件 | 1~50GB | 每日同步到备用存储 |
| uploads_data | 应用级上传目录 | 100MB~5GB | 随 minio_data 一起备份 |

---

## 6. 健康检查

| 服务 | 检查方式 | 间隔 | 超时 | 重试 | 启动等待 |
|------|---------|------|------|------|---------|
| mysql | `mysqladmin ping` | 10s | 5s | 5 | 30s |
| redis | `redis-cli incr ping` | 10s | 5s | 5 | 10s |
| minio | `curl /minio/health/live` | 15s | 5s | 3 | 15s |
| backend | `curl /api/v1/health` | 30s | 10s | 3 | 20s |
| frontend | `curl /` | 30s | 5s | 3 | 10s |

### 6.1 启动依赖链

```
mysql (healthy) ──┐
redis (healthy) ──┼──→ backend (start) ──→ frontend (start)
minio (healthy) ──┘
```

---

## 7. MySQL 初始化脚本

```sql
-- docker/mysql/init.sql
-- MySQL 初始化：创建数据库 + 预置用户 + 初始化表结构

-- 创建数据库（如未自动创建）
CREATE DATABASE IF NOT EXISTS purchase_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE purchase_db;

-- 预置管理员账号
-- 密码: admin123（bcrypt 哈希）
INSERT INTO sys_user (username, email, hashed_password, is_active, created_at)
VALUES (
    'admin',
    'admin@purchase.local',
    '$2b$12$LJ3m4ys3Lk0TSwHCpNqrQu8H0YGZPxYHGhHCsMjkFNQqCKzVh.KCu',
    1,
    NOW()
) ON DUPLICATE KEY UPDATE username = username;

-- 全文本索引（对话记忆检索）
ALTER TABLE conversation_memory
    ADD FULLTEXT INDEX ft_memory_content (content) WITH PARSER ngram;
```

---

## 8. 操作命令

### 8.1 常用命令

```bash
# 启动所有服务
docker compose -f docker/docker-compose.yml up -d

# 查看运行状态
docker compose -f docker/docker-compose.yml ps

# 查看日志
docker compose -f docker/docker-compose.yml logs -f --tail=50

# 查看特定服务日志
docker compose -f docker/docker-compose.yml logs -f backend

# 重启单个服务
docker compose -f docker/docker-compose.yml restart backend

# 停止所有服务
docker compose -f docker/docker-compose.yml down

# 停止并清除数据卷（危险）
docker compose -f docker/docker-compose.yml down -v
```

### 8.2 进入容器调试

```bash
# Backend
docker exec -it purchase-backend bash

# MySQL
docker exec -it purchase-mysql mysql -u root -p

# Redis
docker exec -it purchase-redis redis-cli -a ${REDIS_PASSWORD}
```

---

## 9. 资源限制

```yaml
# 在 docker-compose.yml 每个服务下添加（生产环境推荐）
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 512M

  mysql:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G

  redis:
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M
```

---

## 10. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，Compose 5 服务编排设计 |
