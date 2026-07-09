# 03 本地开发指南

> **文档版本:** v1.0
>
> **所属阶段:** Phase 08 — Development Specification
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 07 全部文档（部署）
>
> **冻结原则:** 本文档定义的开发环境、依赖安装、启动流程为最终版本，所有开发者严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改 Python 版本要求（3.12）。
严禁修改 Node.js 版本要求（22.x LTS）。
严禁修改包管理器（Python: uv / Node: pnpm）。
严禁修改虚拟环境管理方式（uv venv）。
严禁修改 .env 文件的结构和必填项。
严禁使用 pip install 替代 uv add。
严禁在本地开发中使用生产环境配置。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台的本地开发环境搭建、运行、调试的完整指南，包括：

- 开发环境要求（操作系统 / 工具 / 版本）
- 项目克隆与初始化
- 后端开发环境搭建
- 前端开发环境搭建
- 数据库与缓存配置
- 环境变量配置
- 开发服务启动
- 调试配置
- 常见问题排查

---

## 2. 开发环境要求

### 2.1 硬件建议

| 配置项 | 最低要求 | 推荐配置 |
|--------|----------|----------|
| CPU | 4 核 | 8 核 |
| 内存 | 8 GB | 16 GB |
| 磁盘 | 20 GB 可用 | 50 GB SSD |
| 网络 | 可访问外网 | 稳定宽带 |

### 2.2 软件要求

| 工具 | 版本 | 用途 | 安装方式 |
|------|------|------|----------|
| Python | 3.12.x | 后端运行时 | [python.org](https://www.python.org/downloads/) |
| uv | >= 0.3.x | Python 包管理 | `pip install uv` 或 [astral.sh](https://docs.astral.sh/uv/) |
| Node.js | 22.x LTS | 前端运行时 | [nodejs.org](https://nodejs.org/) |
| pnpm | >= 9.x | 前端包管理 | `npm install -g pnpm` |
| MySQL | 8.0.x | 主数据库 | [mysql.com](https://dev.mysql.com/downloads/) 或 Docker |
| Redis | 7.x | 缓存 / Session | [redis.io](https://redis.io/download/) 或 Docker |
| Git | >= 2.40 | 版本控制 | [git-scm.com](https://git-scm.com/) |
| VS Code | latest | IDE（推荐） | [code.visualstudio.com](https://code.visualstudio.com/) |

### 2.3 环境检查脚本

```bash
#!/bin/bash
# scripts/check_env.sh

echo "=== 开发环境检查 ==="

echo -n "Python 3.12: "
python3 --version 2>/dev/null | grep -q "3.12" && echo "✓ OK" || echo "✗ 缺少或版本不匹配"

echo -n "uv: "
uv --version 2>/dev/null && echo "✓ OK" || echo "✗ 未安装"

echo -n "Node.js 22: "
node --version 2>/dev/null | grep -q "v22" && echo "✓ OK" || echo "✗ 缺少或版本不匹配"

echo -n "pnpm: "
pnpm --version 2>/dev/null && echo "✓ OK" || echo "✗ 未安装"

echo -n "MySQL 8: "
mysql --version 2>/dev/null | grep -q "8.0" && echo "✓ OK" || echo "✗ 缺少或版本不匹配"

echo -n "Redis: "
redis-cli --version 2>/dev/null && echo "✓ OK" || echo "✗ 未安装"

echo -n "Git: "
git --version 2>/dev/null && echo "✓ OK" || echo "✗ 未安装"

echo "=== 检查完成 ==="
```

---

## 3. 项目初始化

### 3.1 克隆项目

```bash
# 克隆仓库
git clone <repository_url> PurchaseProject
cd PurchaseProject

# 切换到开发分支
git checkout develop
```

### 3.2 项目结构概览

```text
PurchaseProject/
├── backend/                    # Python 后端（FastAPI + LangGraph）
│   ├── main.py                 # 应用入口
│   ├── settings.py             # 全局配置
│   ├── pyproject.toml          # 项目依赖
│   ├── prompt/                 # Prompt 模板
│   ├── api/                    # API 路由层
│   ├── graph/                  # LangGraph 层
│   ├── service/                # 业务逻辑层
│   ├── repository/             # 数据访问层
│   ├── model/                  # SQLAlchemy Model
│   ├── dto/                    # Pydantic DTO
│   ├── mcp/                    # MCP Gateway
│   └── utils/                  # 工具函数
│
├── frontend/                   # Vue3 前端
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   ├── components/         # 通用组件
│   │   ├── stores/             # Pinia Store
│   │   ├── router/             # Vue Router
│   │   ├── utils/              # 工具函数
│   │   └── assets/             # 静态资源
│   ├── package.json
│   └── vite.config.ts
│
├── docs/                       # 项目文档
├── docker/                     # Docker 配置
├── scripts/                    # 脚本工具
├── .env.example                # 环境变量模板
├── .gitignore
├── pyproject.toml              # 项目元信息
└── README.md
```

---

## 4. 后端开发环境

### 4.1 创建虚拟环境

```bash
# 进入后端目录
cd backend

# 使用 uv 创建虚拟环境
uv venv --python 3.12

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 确认 Python 版本
python --version  # 应输出 Python 3.12.x
```

### 4.2 安装依赖

```bash
# 同步安装所有依赖（根据 pyproject.toml 和 uv.lock）
uv sync

# 仅安装生产依赖
uv sync --no-dev

# 新增依赖
uv add package_name          # 生产依赖
uv add --dev package_name    # 开发依赖

# 移除依赖
uv remove package_name
```

### 4.3 后端 pyproject.toml 配置

```toml
# backend/pyproject.toml

[project]
name = "purchase-backend"
version = "0.1.0"
description = "Purchase AI Agent Platform Backend"
requires-python = ">=3.12,<3.13"

dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy[asyncio]>=2.0.30",
    "aiomysql>=0.2.0",
    "aiosqlite>=0.20.0",
    "pydantic>=2.7.0",
    "pydantic-settings>=2.3.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "redis>=5.0.0",
    "langgraph>=0.2.0",
    "langchain>=0.3.0",
    "langchain-community>=0.3.0",
    "httpx>=0.27.0",
    "jinja2>=3.1.0",
    "loguru>=0.7.0",
    "pdfplumber>=0.11.0",
    "python-multipart>=0.0.9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=5.0.0",
    "httpx>=0.27.0",
    "ruff>=0.5.0",
    "mypy>=1.10.0",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = [
    "E",   # pycodestyle errors
    "W",   # pycodestyle warnings
    "F",   # pyflakes
    "I",   # isort
    "N",   # pep8-naming
    "UP",  # pyupgrade
    "B",   # flake8-bugbear
]

[tool.ruff.lint.isort]
known-first-party = ["backend"]

[tool.mypy]
python_version = "3.12"
strict = true
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

### 4.4 环境变量配置

```bash
# 复制环境变量模板
cp .env.example .env
```

`.env.example` 内容：

```env
# ============================================================
# Purchase AI Agent Platform — 环境变量
# ============================================================

# ── 应用配置 ──
APP_NAME=PurchaseAgent
APP_ENV=development
APP_DEBUG=true
APP_PORT=8000

# ── JWT 认证 ──
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# ── MySQL 数据库 ──
DATABASE_URL=mysql+aiomysql://root:password@localhost:3306/purchase_db
DATABASE_POOL_SIZE=10
DATABASE_POOL_RECYCLE=3600

# ── Redis ──
REDIS_URL=redis://localhost:6379/0
REDIS_PASSWORD=

# ── DeepSeek API（硅基流动）──
DEEPSEEK_API_KEY=sk-your-deepseek-api-key
DEEPSEEK_BASE_URL=https://api.siliconflow.cn/v1
DEEPSEEK_MODEL=deepseek-ai/DeepSeek-V3

# ── Qwen-VL API（文件解析）──
QWEN_VL_API_KEY=sk-your-qwen-api-key
QWEN_VL_BASE_URL=https://api.siliconflow.cn/v1
QWEN_VL_MODEL=Qwen/Qwen2-VL-72B-Instruct

# ── MCP Server 地址 ──
MCP_ERP_URL=http://localhost:9001
MCP_SRM_URL=http://localhost:9002
MCP_INVENTORY_URL=http://localhost:9003
MCP_BUDGET_URL=http://localhost:9004
MCP_SUPPLIER_URL=http://localhost:9005

# ── 日志 ──
LOG_LEVEL=DEBUG
LOG_FILE=logs/app.log
LOG_ROTATION=10 MB
LOG_RETENTION=7 days

# ── MCP 超时 ──
MCP_TIMEOUT_SECONDS=30
MCP_MAX_RETRIES=3
```

### 4.5 数据库初始化

```bash
# 方案 A: 使用 Docker 快速启动 MySQL
docker run -d \
  --name purchase-mysql \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=password \
  -e MYSQL_DATABASE=purchase_db \
  mysql:8.0

# 方案 B: 本地 MySQL，手动创建数据库
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS purchase_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 方案 A: 使用 Docker 快速启动 Redis
docker run -d \
  --name purchase-redis \
  -p 6379:6379 \
  redis:7-alpine

# 初始化数据库表
cd backend
python -c "from model.base import Base; from settings import settings; import asyncio; from sqlalchemy.ext.asyncio import create_async_engine; engine = create_async_engine(settings.database_url); asyncio.run(Base.metadata.create_all(bind=engine))"

# 插入预置账号
python scripts/seed_data.py
```

### 4.6 启动后端服务

```bash
# 开发模式（热重载）
cd backend
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

# 或使用配置
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000 --log-level debug
```

### 4.7 访问 API 文档

```text
Swagger UI:  http://localhost:8000/docs
ReDoc:       http://localhost:8000/redoc
Health:      http://localhost:8000/api/v1/health
```

---

## 5. 前端开发环境

### 5.1 安装依赖

```bash
# 进入前端目录
cd frontend

# 安装依赖
pnpm install

# 新增依赖
pnpm add package_name           # 生产依赖
pnpm add -D package_name        # 开发依赖
```

### 5.2 前端 package.json 配置

```json
{
  "name": "purchase-frontend",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc --noEmit && vite build",
    "preview": "vite preview",
    "lint": "eslint src/ --ext .ts,.vue",
    "lint:fix": "eslint src/ --ext .ts,.vue --fix",
    "format": "prettier --write \"src/**/*.{ts,vue,css,scss}\"",
    "format:check": "prettier --check \"src/**/*.{ts,vue,css,scss}\"",
    "type-check": "vue-tsc --noEmit",
    "test": "vitest",
    "test:coverage": "vitest run --coverage",
    "test:e2e": "playwright test"
  }
}
```

### 5.3 环境变量

```bash
# frontend/.env.development
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_TITLE=采购智能AI平台
VITE_SSE_TIMEOUT=30000
```

```bash
# frontend/.env.production
VITE_API_BASE_URL=/api
VITE_APP_TITLE=采购智能AI平台
VITE_SSE_TIMEOUT=30000
```

### 5.4 启动前端服务

```bash
# 开发模式（热重载）
cd frontend
pnpm dev

# 访问地址: http://localhost:5173
```

### 5.5 Vite 配置

```typescript
// frontend/vite.config.ts

import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { resolve } from "path";

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      "@": resolve(__dirname, "src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
```

---

## 6. VS Code 配置

### 6.1 推荐插件

```json
// .vscode/extensions.json

{
  "recommendations": [
    "ms-python.python",            // Python 语言支持
    "ms-python.vscode-pylance",   // Python 类型检查
    "charliermarsh.ruff",         // Ruff Linter & Formatter
    "vue.volar",                  // Vue 语言支持
    "dbaeumer.vscode-eslint",     // ESLint
    "esbenp.prettier-vscode",     // Prettier
    "bradlc.vscode-tailwindcss",  // Tailwind CSS（如果使用）
    "ms-azuretools.vscode-docker" // Docker 支持
  ]
}
```

### 6.2 工作区设置

```json
// .vscode/settings.json

{
  // Python
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
      "source.organizeImports": "explicit"
    }
  },

  // TypeScript / Vue
  "[typescript]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode",
    "editor.formatOnSave": true
  },
  "[vue]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode",
    "editor.formatOnSave": true
  },

  // 文件排除
  "files.exclude": {
    "**/__pycache__": true,
    "**/.venv": true,
    "**/node_modules": true,
    "**/.pytest_cache": true,
    "**/dist": true,
    "**/.coverage": true
  },

  // 搜索排除
  "search.exclude": {
    "**/uv.lock": true,
    "**/pnpm-lock.yaml": true,
    "**/.coverage": true
  }
}
```

### 6.3 调试配置

```json
// .vscode/launch.json

{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: FastAPI",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "main:app",
        "--reload",
        "--host", "0.0.0.0",
        "--port", "8000"
      ],
      "jinja": true,
      "cwd": "${workspaceFolder}/backend",
      "envFile": "${workspaceFolder}/backend/.env"
    },
    {
      "name": "Python: Pytest Current File",
      "type": "debugpy",
      "request": "launch",
      "module": "pytest",
      "args": [
        "${file}",
        "-v",
        "--tb=short"
      ],
      "cwd": "${workspaceFolder}/backend"
    },
    {
      "name": "Vue: Dev Server",
      "type": "chrome",
      "request": "launch",
      "url": "http://localhost:5173",
      "webRoot": "${workspaceFolder}/frontend/src",
      "sourceMapPathOverrides": {
        "webpack:///./src/*": "${webRoot}/*"
      }
    }
  ]
}
```

---

## 7. 开发工作流

### 7.1 日常开发流程

```mermaid
graph LR
    PULL["1. git pull<br/>拉取最新代码"]
    BRANCH["2. git checkout -b<br/>创建功能分支"]
    CODE["3. 编写代码<br/>开发功能"]
    TEST["4. 运行测试<br/>确保通过"]
    LINT["5. Lint & Format<br/>代码规范检查"]
    COMMIT["6. git commit<br/>提交代码"]
    PUSH["7. git push<br/>推送到远程"]
    PR["8. 创建 PR<br/>请求 Code Review"]

    PULL --> BRANCH
    BRANCH --> CODE
    CODE --> TEST
    TEST --> LINT
    LINT --> COMMIT
    COMMIT --> PUSH
    PUSH --> PR

    style CODE fill:#e8f5e9
    style TEST fill:#fff3e0
    style LINT fill:#e3f2fd
```

### 7.2 开发前检查清单

```text
□ 确认在正确的分支上工作（develop 或 feature/*）
□ 确认 .env 配置正确且不包含生产环境敏感信息
□ 确认数据库和 Redis 服务正在运行
□ 确认后端依赖已安装（uv sync）
□ 确认前端依赖已安装（pnpm install）
□ 确认 IDE 插件正确加载
```

### 7.3 提交前检查清单

```text
□ 所有单元测试通过
□ 所有集成测试通过
□ Lint 检查通过（ruff check / eslint）
□ Format 检查通过（ruff format --check / prettier --check）
□ Type Check 通过（mypy / vue-tsc）
□ 没有遗留的 print / console.log 调试代码
□ .env 敏感信息没有被提交到 Git
□ Commit Message 符合规范
```

---

## 8. 常用开发命令速查

```bash
# ═══════════ 后端 ═══════════

# 启动开发服务器
cd backend && uv run uvicorn main:app --reload --port 8000

# 运行所有测试
cd backend && uv run pytest tests/ -v

# 运行特定模块测试
cd backend && uv run pytest tests/unit/repository/ -v

# 检查代码规范
cd backend && uv run ruff check .

# 自动修复代码规范
cd backend && uv run ruff check . --fix

# 格式化代码
cd backend && uv run ruff format .

# 类型检查
cd backend && uv run mypy .

# 查看测试覆盖率
cd backend && uv run pytest --cov=backend --cov-report=html

# 新增依赖
cd backend && uv add package_name

# ═══════════ 前端 ═══════════

# 启动开发服务器
cd frontend && pnpm dev

# 运行测试
cd frontend && pnpm test

# Lint 检查
cd frontend && pnpm lint

# 格式化代码
cd frontend && pnpm format

# 类型检查
cd frontend && pnpm type-check

# 构建生产版本
cd frontend && pnpm build

# 新增依赖
cd frontend && pnpm add package_name

# ═══════════ Docker ═══════════

# 启动 MySQL
docker run -d --name purchase-mysql -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=password \
  -e MYSQL_DATABASE=purchase_db \
  mysql:8.0

# 启动 Redis
docker run -d --name purchase-redis -p 6379:6379 redis:7-alpine

# 停止容器
docker stop purchase-mysql purchase-redis

# 启动已存在的容器
docker start purchase-mysql purchase-redis

# ═══════════ Git ═══════════

# 创建功能分支
git checkout -b feature/xxx-功能描述

# 暂存修改
git add -A

# 提交（遵循 Conventional Commits）
git commit -m "feat(graph): add requirement clarification node"

# 推送分支
git push origin feature/xxx-功能描述

# 合并 develop 到当前分支
git fetch origin develop && git merge origin/develop
```

---

## 9. 调试技巧

### 9.1 后端调试

```python
# 方式 1: Loguru 日志
from loguru import logger

logger.debug(f"Session ID: {session_id}")
logger.info(f"Graph invoked: {graph_name}")
logger.error(f"Failed: {error}", exc_info=True)

# 方式 2: VS Code Debugger
# 在代码中添加断点，按 F5 启动调试

# 方式 3: ipdb（交互式调试）
import ipdb; ipdb.set_trace()
```

### 9.2 前端调试

```typescript
// Vue DevTools（浏览器插件）
// 查看组件树、Pinia Store 状态、Router 状态

// Console 日志（开发环境）
if (import.meta.env.DEV) {
  console.log("[ChatStore]", state);
}

// 断点调试
// 在 VS Code 中按 F5 启动 Chrome Debugger
// 或在浏览器 DevTools Source 面板中设置断点
```

### 9.3 Graph 调试

```python
# LangGraph 调试模式
from langgraph.checkpoint.memory import MemorySaver

graph = StateGraph(State)
graph.add_node(...)

# 逐步骤调用
config = {"configurable": {"thread_id": "debug-session"}}
async for event in graph.astream(input_state, config):
    logger.debug(f"Graph Event: {event}")
```

---

## 10. 常见问题排查

### 10.1 后端问题

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| `ModuleNotFoundError` | 虚拟环境未激活 / 依赖未安装 | `uv sync` 重新安装 |
| `Connection refused` | MySQL / Redis 未启动 | `docker start purchase-mysql` |
| `Access denied for user` | 数据库密码错误 | 检查 .env 中的 DATABASE_URL |
| `401 Unauthorized` | Token 过期或密钥不匹配 | 检查 SECRET_KEY 配置 |
| LLM 调用失败 | API Key 错误或额度不足 | 检查 DEEPSEEK_API_KEY |
| Port 8000 already in use | 端口被占用 | `lsof -i :8000` 找到并 kill |

### 10.2 前端问题

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| 白屏 / 空白页面 | 依赖未安装 | `pnpm install` |
| API 请求 404 | 代理配置错误 | 检查 vite.config.ts proxy |
| SSE 连接失败 | 后端未启动 | 先启动后端 `uv run uvicorn` |
| 热更新不生效 | Vite 缓存问题 | 删除 `node_modules/.vite` 重启 |
| Element Plus 样式丢失 | ESM 导入问题 | 确认在 main.ts 中正确引入 |

### 10.3 Git 问题

| 问题 | 解决方案 |
|------|----------|
| 合并冲突 | `git status` 查看冲突文件，手动解决后 `git add` + `git commit` |
| 错误提交到错误分支 | `git reset --soft HEAD~1` 撤销最近一次提交 |
| 需要放弃本地修改 | `git checkout -- <file>` 或 `git stash` |
| .env 被意外提交 | 确认 .gitignore 中包含 .env |

---

## 11. 安全注意事项

```
1. .env 文件绝不提交到 Git 仓库。
2. API Key 和密码不在代码中硬编码。
3. 本地开发不使用生产环境的 API Key。
4. 测试数据不包含真实的用户信息。
5. 数据库备份包含在 .gitignore 中。
6. 开发环境的 SECRET_KEY 与生产环境不同。
7. 不将公司内部代码上传到公开仓库。
```

---

## 12. AI Coding Constraints

```
开发环境搭建必须严格遵循本文档定义的软件版本和安装方式。
.env 文件结构不得修改，只能新增可选变量。
前后端启动命令不得修改。
IDE 配置（.vscode/）作为项目一部分，任何人不得删除。
数据库初始化脚本必须幂等（可重复执行）。
开发命令速查表必须保持最新。
```
