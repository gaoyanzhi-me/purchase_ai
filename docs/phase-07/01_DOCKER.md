# 01 Dockerfile 设计

> **文档版本:** v1.0
>
> **所属阶段:** Phase 07 — Deployment
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 06 全部文档 / Phase 05 01_SCOPE_SIMPLIFICATION.md
>
> **冻结原则:** 本文档定义的 Dockerfile、基础镜像、构建参数不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改基础镜像版本（Python 3.12 / Node 22 / Nginx 1.25）。
严禁修改容器内端口映射（backend:8000, nginx:80）。
严禁新增或删除构建阶段。
严禁在 Dockerfile 中硬编码密码或密钥（一律通过环境变量注入）。
严禁在镜像中保留构建缓存（所有 pip/apt 步骤后必须清理）。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台全部 Docker 镜像的构建规范，包括：

- Backend Dockerfile（FastAPI + uv 包管理）
- Frontend Dockerfile（多阶段构建：Node build → Nginx serve）
- 镜像优化策略
- 构建命令与产物

---

## 2. 镜像全景图

```
┌──────────────────────────────────────────────┐
│                  Nginx (Frontend)             │
│  端口: 80                                     │
│  ┌─────────────────────────────────────┐      │
│  │  /            → SPA 静态文件          │      │
│  │  /api/*       → Backend:8000 代理    │      │
│  └─────────────────────────────────────┘      │
└──────────┬───────────────────────────────────┘
           │ proxy_pass
           ▼
┌──────────────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
│  Backend:8000    │  │ MySQL:8  │  │ Redis:7  │  │ MinIO    │
│  FastAPI +       │  │          │  │          │  │ :9000    │
│  LangGraph       │  │          │  │          │  │ :9001    │
└──────────────────┘  └──────────┘  └──────────┘  └──────────┘
```

---

## 3. Backend Dockerfile

### 3.1 完整 Dockerfile

```dockerfile
# docker/Dockerfile.backend
# ──────────────────────────────────────
# Backend: FastAPI + LangGraph + MCP
# 基础镜像: python:3.12-slim
# 包管理: uv (pip)
# ──────────────────────────────────────

# ===== Stage 1: 构建依赖 =====
FROM python:3.12-slim AS builder

# 设置工作目录
WORKDIR /app

# 安装 uv（快速包管理器）
RUN pip install --no-cache-dir uv

# 复制依赖文件
COPY pyproject.toml uv.lock ./

# 安装生产依赖到虚拟环境
RUN uv sync --frozen --no-dev

# ===== Stage 2: 运行镜像 =====
FROM python:3.12-slim AS runtime

# 设置时区和语言
ENV TZ=Asia/Shanghai \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# 安装运行时系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    # MySQL 客户端库（pymysql 需要）
    libmariadb-dev \
    # 系统工具
    curl \
    # 清理缓存
    && rm -rf /var/lib/apt/lists/*

# 创建非 root 用户
RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

# 从 builder 复制虚拟环境
COPY --from=builder /app/.venv /app/.venv

# 复制后端源代码
COPY backend/ ./backend/
COPY .env.example ./.env.example

# 设置环境变量
ENV PATH="/app/.venv/bin:$PATH"

# 切换到非 root 用户
USER appuser

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### 3.2 镜像分层策略

```
Layer 1: python:3.12-slim          ← 基础镜像 (~80MB)
Layer 2: apt-get install 系统依赖    ← mariadb-dev + curl
Layer 3: 创建 appuser               ← 安全用户
Layer 4: .venv 虚拟环境              ← 从 builder 复制 (~200MB)
Layer 5: backend/ 源代码             ← 业务代码 (~5MB)
```

### 3.3 优化要点

| 优化项 | 策略 | 效果 |
|--------|------|------|
| 多阶段构建 | builder + runtime 分离 | 不包含 uv/pip 等构建工具 |
| slim 镜像 | `python:3.12-slim` 而非 `python:3.12` | 镜像体积减少 60% |
| 非 root 运行 | `USER appuser` | 安全性提升 |
| .dockerignore | 排除 `__pycache__`, `.venv`, `tests/` | 减少构建上下文 |
| 缓存利用 | 先复制 pyproject.toml，再复制源码 | 依赖未变时复用缓存层 |
| 清理 apt | `rm -rf /var/lib/apt/lists/*` | 减少镜像体积 |

### 3.4 .dockerignore

```text
# .dockerignore — 后端构建忽略文件

# Python
__pycache__/
*.pyc
*.pyo
.venv/
venv/
*.egg-info/
dist/
build/

# 测试
tests/
.pytest_cache/
.coverage
htmlcov/

# IDE
.vscode/
.idea/
*.swp
*.swo

# 文档
docs/

# 环境变量（构建时不应包含真实 .env）
.env
.env.local
.env.production

# Git
.git/
.gitignore

# 其他
*.md
LICENSE
docker/
README.md
```

---

## 4. Frontend Dockerfile

### 4.1 完整 Dockerfile（多阶段构建）

```dockerfile
# docker/Dockerfile.frontend
# ──────────────────────────────────────
# Frontend: Vue3 + Vite → Nginx
# Stage 1: Node 构建 → dist/
# Stage 2: Nginx 运行
# ──────────────────────────────────────

# ===== Stage 1: 构建前端 =====
FROM node:22-alpine AS builder

WORKDIR /app

# 复制依赖文件（利用缓存）
COPY frontend/package.json frontend/package-lock.json* ./

# 安装依赖
RUN npm ci --only=production=false

# 复制源码
COPY frontend/ ./

# 构建
RUN npm run build

# ===== Stage 2: Nginx 运行 =====
FROM nginx:1.25-alpine AS runtime

# 设置时区
RUN apk add --no-cache tzdata curl && \
    cp /usr/share/zoneinfo/Asia/Shanghai /etc/localtime && \
    echo "Asia/Shanghai" > /etc/timezone && \
    apk del tzdata

# 从 builder 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 复制 Nginx 配置
COPY docker/nginx/nginx.conf /etc/nginx/nginx.conf
COPY docker/nginx/default.conf /etc/nginx/conf.d/default.conf

# 健康检查
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:80/ || exit 1

# 暴露端口
EXPOSE 80

# 启动 Nginx
CMD ["nginx", "-g", "daemon off;"]
```

### 4.2 前端 .dockerignore

```text
# .dockerignore — 前端构建忽略文件

node_modules/
dist/
.vite/
*.local
.env
.env.*.local
```

### 4.3 构建优化

| 优化项 | 策略 |
|--------|------|
| alpine 镜像 | `node:22-alpine` + `nginx:1.25-alpine` ≈ 整体 < 60MB |
| npm ci | 比 `npm install` 快且可复现 |
| 无 devDependencies | 最终镜像仅含构建产物 + Nginx |

---

## 5. 构建命令

### 5.1 构建镜像

```bash
# 项目根目录执行

# 构建 Backend 镜像
docker build \
    -t purchase-backend:latest \
    -f docker/Dockerfile.backend \
    .

# 构建 Frontend 镜像
docker build \
    -t purchase-frontend:latest \
    -f docker/Dockerfile.frontend \
    .
```

### 5.2 验证镜像

```bash
# 查看镜像大小
docker images purchase-backend purchase-frontend

# 预期：
# purchase-backend    latest    ~350MB
# purchase-frontend   latest    ~50MB

# 启动 Backend 快速验证（需要 MySQL + Redis 运行中）
docker run --rm -it --network host purchase-backend:latest

# 启动 Frontend 快速验证
docker run --rm -it -p 80:80 purchase-frontend:latest
```

### 5.3 推送镜像（可选）

```bash
# 打标签
docker tag purchase-backend:latest registry.example.com/purchase-backend:v1.0
docker tag purchase-frontend:latest registry.example.com/purchase-frontend:v1.0

# 推送
docker push registry.example.com/purchase-backend:v1.0
docker push registry.example.com/purchase-frontend:v1.0
```

---

## 6. 镜像版本策略

| 标签 | 含义 | 场景 |
|------|------|------|
| `latest` | 最新稳定版 | 快速部署 |
| `v{MAJOR}.{MINOR}` | 版本标签 | 生产环境 |
| `v{MAJOR}.{MINOR}.{COMMIT}` | 精确版本 | 回滚 |
| `dev` | 开发分支 | 测试环境 |

---

## 7. 安全基线

| 要求 | 实现 |
|------|------|
| 非 root 运行 | Backend: `USER appuser`（UID 1000） |
| 最小基础镜像 | `slim` / `alpine` 变体 |
| 不暴露敏感端口 | 仅 EXPOSE 80 / 8000 |
| 健康检查 | 所有镜像包含 HEALTHCHECK 指令 |
| 基础镜像固定版本 | `python:3.12-slim` / `node:22-alpine` / `nginx:1.25-alpine`（非 `latest`） |
| 无密钥硬化 | 全部通过环境变量注入 |

---

## 8. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，Backend + Frontend Dockerfile 设计 |
