# 02 技术栈文档

> **文档版本:** v1.0
>
> **所属阶段:** Phase 01 — Architecture Foundation
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** 01_SYSTEM_ARCHITECTURE.md
>
> **冻结原则:** 本文档定义的技术栈为最终版本，后续阶段不得新增任何技术栈。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增技术栈。
严禁新增第三方库（除非本文档明确列出）。
严禁修改版本号。
严禁替换同类库（如用 Fastify 替代 FastAPI）。
所有依赖必须在 pyproject.toml 或 package.json 中声明。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的完整技术栈，包含：

- 前后端所有技术选型
- 精确版本号
- 选型理由
- 依赖关系
- AI / 数据库 / DevOps 工具链

本文档是技术选型的唯一依据。所有开发严格遵循本文档定义。

---

## 2. 后端技术栈

### 2.1 Python 运行时

| 项目 | 选型 | 版本 | 说明 |
|------|------|------|------|
| 语言 | Python | 3.12 | 最低 3.12，利用新语法特性 |
| 包管理 | uv | latest | Rust 实现，替代 pip/poetry |
| 虚拟环境 | venv | 内置 | 标准库虚拟环境 |

### 2.2 Web 框架

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| Web 框架 | FastAPI | >=0.136.3 | 异步原生支持、自动 OpenAPI 文档、Pydantic v2 集成、SSE 原生支持 |
| ASGI 服务器 | Uvicorn | >=0.48.0 | FastAPI 官方推荐，uvloop + httptools 高性能 |

### 2.3 数据层

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| ORM | SQLAlchemy | 2.x | Python 最成熟的 ORM，2.x 风格声明式映射 |
| 数据校验 | Pydantic | v2 | FastAPI 原生集成，Rust 核心高性能 |
| MySQL 驱动 | PyMySQL | latest | 纯 Python 实现，兼容性好 |
| Redis 驱动 | redis-py | latest | Redis 官方推荐 Python 客户端 |

### 2.4 AI 框架

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| Agent 框架 | LangGraph | >=1.2.2 | Multi Graph 原生支持、Checkpoint、Streaming、Memory |
| LLM 编排 | LangChain | >=1.3.2 | 与 LangGraph 深度集成，Tool 抽象 |
| LLM SDK | langchain-openai | >=1.3.4 | DeepSeek OpenAI Compatible API |
| LLM API | openai | >=2.44.0 | 底层 OpenAI Python SDK |
| LLM 模型 | DeepSeek | latest | 硅基流动 OpenAI Compatible API |

### 2.5 Embedding & RAG

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| Embedding 模型 | BGE-M3 | latest | 混合向量（Dense 1024d + Sparse），中文最优 |
| Embedding 框架 | sentence-transformers | 2.2.2 | BGE-M3 加载与推理 |
| Embedding 工具 | FlagEmbedding | >=1.3.5 | BAAI 官方封装 |
| Reranker | BGE-Reranker-v2-M3 | latest | 与 BGE-M3 配合最优，精排效果 SOTA |
| 文档解析 | MinerU | >=3.2.1 | PDF/文档转 Markdown，表格/公式保留 |
| 向量数据库 | PyMilvus | >=3.0.0 | Milvus Python SDK，支持混合检索 |

### 2.6 对象存储

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| 对象存储 | MinIO | >=7.2.20 | S3 兼容、本地化部署、高性能 |

### 2.7 工具库

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| 日志 | Loguru | latest | 比 logging 更简洁，结构化日志 |
| 环境变量 | python-dotenv | >=1.2.2 | .env 文件加载 |
| HTTP 客户端 | httpx | latest | 异步 HTTP 客户端，MCP 内部调用 |
| JWT | PyJWT | latest | JWT Token 生成与验证 |
| 密码哈希 | bcrypt | latest | 安全哈希算法 |
| 测试 | pytest | latest | Python 事实标准测试框架 |
| 异步测试 | pytest-asyncio | latest | FastAPI 异步测试支持 |

### 2.8 后端依赖清单（pyproject.toml）

```toml
[project]
name = "purchaseproject"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.136.3",
    "uvicorn>=0.48.0",
    "sqlalchemy>=2.0",
    "pydantic>=2.0",
    "pymysql>=1.1",
    "redis>=5.0",
    "langgraph>=1.2.2",
    "langchain>=1.3.2",
    "langchain-openai>=1.3.4",
    "openai>=2.44.0",
    "sentence-transformers==2.2.2",
    "transformers>=4.51.1",
    "flagembedding>=1.3.5",
    "pymilvus>=3.0.0",
    "minio>=7.2.20",
    "mineru>=3.2.1",
    "python-dotenv>=1.2.2",
    "loguru>=0.7",
    "httpx>=0.27",
    "pyjwt>=2.8",
    "bcrypt>=4.1",
    "python-multipart>=0.0.9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "httpx>=0.27",
]
```

---

## 3. 前端技术栈

### 3.1 核心框架

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| 框架 | Vue3 | 3.x | Composition API、TypeScript 原生支持 |
| 语言 | TypeScript | 5.x | 类型安全 |
| 构建工具 | Vite | 5.x | 极速 HMR、ESBuild 预构建 |

### 3.2 UI & 状态管理

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| UI 组件库 | Element Plus | 2.x | Vue3 生态最成熟的企业级组件库 |
| 状态管理 | Pinia | 2.x | Vue3 官方推荐，替代 Vuex |
| 路由 | Vue Router | 4.x | Vue3 官方路由 |

### 3.3 通信与工具

| 项目 | 选型 | 版本 | 选型理由 |
|------|------|------|----------|
| HTTP 客户端 | Axios | latest | 拦截器、取消请求、SSE 解析 |
| Markdown 渲染 | markdown-it | latest | 轻量级 Markdown 解析器 |
| 图标 | @element-plus/icons-vue | latest | Element Plus 官方图标库 |
| CSS 预处理 | SCSS | latest | 变量、嵌套、Mixin |

### 3.4 前端依赖清单（package.json）

```json
{
  "dependencies": {
    "vue": "^3.4",
    "vue-router": "^4.3",
    "pinia": "^2.1",
    "element-plus": "^2.7",
    "@element-plus/icons-vue": "^2.3",
    "axios": "^1.7",
    "markdown-it": "^14.1",
    "sass": "^1.77"
  },
  "devDependencies": {
    "typescript": "^5.4",
    "vite": "^5.2",
    "@vitejs/plugin-vue": "^5.0",
    "vue-tsc": "^2.0",
    "@types/markdown-it": "^14.1"
  }
}
```

---

## 4. AI 技术栈

### 4.1 LLM

| 项目 | 选型 | 配置 |
|------|------|------|
| 大语言模型 | DeepSeek (硅基流动) | `OPENAI_API_BASE` / `OPENAI_API_KEY` 配置 |
| API 协议 | OpenAI Compatible | Chat Completions API |
| 默认模型 | `deepseek-chat` | 通过 `LLM_DEFAULT_MODEL` 环境变量配置 |

### 4.2 Embedding & Reranker

| 项目 | 选型 | 配置 |
|------|------|------|
| Embedding 模型 | BGE-M3 | 本地部署，`BGE_M3_PATH` 环境变量 |
| 推理设备 | CUDA / CPU | `BGE_DEVICE` 环境变量 |
| 精度 | FP16 | `BGE_FP16` 环境变量 |
| 批处理大小 | 32 | `EMBEDDING_BATCH_SIZE` 环境变量 |
| Reranker 模型 | BGE-Reranker-v2-M3 | 本地部署，`BGE_RERANKER_LARGE` 环境变量 |
| Reranker 设备 | CUDA / CPU | `BGE_RERANKER_DEVICE` 环境变量 |
| Reranker 精度 | FP16 | `BGE_RERANKER_FP16` 环境变量 |
| Reranker 批处理 | 32 | `RERANKER_BATCH_SIZE` 环境变量 |

### 4.3 OCR

| 项目 | 选型 | 配置 |
|------|------|------|
| 文档解析 | MinerU | 本地部署 |
| 输入格式 | PDF / DOCX / IMG | 通过 `mime_type` 判断 |
| 输出格式 | Markdown | 保留表格、公式、图片引用 |

---

## 5. 数据库技术栈

### 5.1 MySQL 8

| 配置项 | 值 |
|--------|-----|
| 版本 | 8.0 |
| 字符集 | utf8mb4 |
| 排序规则 | utf8mb4_unicode_ci |
| 存储引擎 | InnoDB |
| 连接池 | SQLAlchemy QueuePool |
| 连接池大小 | 20 |
| 最大溢出 | 10 |
| 环境变量 | `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE` |

### 5.2 Redis

| 配置项 | 值 |
|--------|-----|
| 版本 | 7.x |
| 持久化 | RDB + AOF |
| 最大内存 | 2GB |
| 淘汰策略 | allkeys-lru |
| 环境变量 | `REDIS_HOST` / `REDIS_PORT` / `REDIS_PASSWORD` / `REDIS_DB` |

### 5.3 Milvus

| 配置项 | 值 |
|--------|-----|
| 版本 | 2.4.x |
| 部署模式 | Standalone |
| Dense Index | AUTOINDEX (HNSW) |
| Sparse Index | SPARSE_INVERTED_INDEX |
| Dense Metric | COSINE |
| Sparse Metric | IP |
| 环境变量 | `MILVUS_URL` / `MILVUS_DB_NAME` |

### 5.4 MinIO

| 配置项 | 值 |
|--------|-----|
| 版本 | latest |
| 部署模式 | Single Node |
| 协议 | HTTP（内网） |
| Bucket | 由 `MINIO_BUCKET_NAME` 环境变量指定 |
| 环境变量 | `MINIO_ENDPOINT` / `MINIO_ACCESS_KEY` / `MINIO_SECRET_KEY` / `MINIO_BUCKET_NAME` |

---

## 6. DevOps 技术栈

| 项目 | 选型 | 版本 | 说明 |
|------|------|------|------|
| 容器化 | Docker | 24+ | 应用容器化 |
| 编排 | Docker Compose | v2 | 本地开发与单机部署 |
| 反向代理 | Nginx | 1.25+ | HTTPS 终结、静态资源、反向代理 |
| 版本控制 | Git | 2.40+ | 代码版本管理 |
| CI/CD | GitHub Actions / 工蜂 CI | - | 自动化构建与部署 |
| 代码质量 | Ruff | latest | Python Lint + Format |
| 前端质量 | ESLint + Prettier | latest | TypeScript Lint + Format |
| 类型检查 | Pyright / mypy | latest | Python 类型检查 |

---

## 7. 环境变量配置清单

### 7.1 完整 .env 模板

```env
# ======== AI / LLM ========
OPENAI_API_KEY=your_api_key
OPENAI_API_BASE=https://api.siliconflow.cn/v1
LLM_DEFAULT_MODEL=deepseek-chat

# ======== BGE-M3 Embedding ========
BGE_M3_PATH=/models/bge-m3
BGE_DEVICE=cpu
BGE_FP16=false
EMBEDDING_BATCH_SIZE=32

# ======== BGE Reranker ========
BGE_RERANKER_LARGE=/models/bge-reranker-v2-m3
BGE_RERANKER_DEVICE=cpu
BGE_RERANKER_FP16=false
RERANKER_BATCH_SIZE=32

# ======== MySQL ========
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=purchase_platform

# ======== Redis ========
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# ======== Milvus ========
MILVUS_URL=http://127.0.0.1:19530
MILVUS_DB_NAME=purchase_platform

# ======== MinIO ========
MINIO_ENDPOINT=127.0.0.1:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=purchase-documents

# ======== JWT ========
JWT_SECRET_KEY=your_jwt_secret_key_change_in_production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=120
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# ======== Application ========
APP_NAME=Purchase AI Agent Platform
APP_VERSION=0.1.0
APP_DEBUG=false
APP_LOG_LEVEL=INFO
```

---

## 8. 技术栈禁止清单

以下技术明确禁止使用：

| 禁止项 | 原因 |
|--------|------|
| Django / Flask | 已选定 FastAPI |
| MongoDB | 已选定 MySQL 为业务数据库 |
| Elasticsearch | 已选定 Milvus 为向量数据库 |
| Pinecone / Weaviate / Chroma | 已选定 Milvus |
| Celery / RabbitMQ | 当前阶段无需消息队列 |
| GraphQL | 已选定 RESTful + SSE |
| React / Angular | 已选定 Vue3 |
| Ant Design / Naive UI | 已选定 Element Plus |
| Vuex | 已选定 Pinia |
| WebSocket | 已选定 SSE |
| TensorFlow / PyTorch (直接调用) | 通过 sentence-transformers / FlagEmbedding 间接使用 |

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整技术栈定义 |
