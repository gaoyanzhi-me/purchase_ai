# Purchase AI Agent Platform

> 基于 LangGraph Multi Graph + MCP 的采购智能体平台

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136+-green.svg)](https://fastapi.tiangolo.com/)
[![Vue 3](https://img.shields.io/badge/Vue-3.4-brightgreen.svg)](https://vuejs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 📖 项目简介

Purchase AI Agent Platform 是一个面向企业采购场景的智能 AI Agent 平台。它不是简单的聊天机器人，而是基于 **LangGraph Multi Graph** 架构和 **MCP (Model Context Protocol)** 工具协议构建的多智能体系统，能够协助企业完成采购需求澄清、供应商评估和三单匹配等核心采购业务。

### ✨ 核心特性

- 🤖 **多智能体协作** - 基于 LangGraph 的 Main Graph + Sub Graph 架构
- 🔌 **MCP 工具协议** - 统一的工具调用网关，支持缓存、熔断、限流和重试
- 🔄 **流式对话** - 基于 SSE (Server-Sent Events) 的实时流式输出
- 📊 **可观测性** - 集成 Langfuse + Prometheus + Grafana 监控体系
- 🐳 **容器化部署** - 完整的 Docker Compose 编排方案

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Vue3 前端 (Element Plus)                │
└─────────────────────────────────────────────────────────────┘
                              │
                        REST API + SSE
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 FastAPI Gateway (中间件层)                    │
│            CORS / RequestID / Log / Metrics                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              LangGraph Manager (Main Graph)                  │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐      │
│  │ session_check│───▶│login_check │───▶│intent_router│      │
│  └─────────────┘    └─────────────┘    └─────────────┘      │
│                              │                               │
│          ┌───────────────────┼───────────────────┐          │
│          ▼                   ▼                   ▼          │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐    │
│  │  requirement │   │   supplier   │   │three_way_match│    │
│  │   sub_graph  │   │  sub_graph   │   │  sub_graph    │    │
│  └──────────────┘   └──────────────┘   └──────────────┘    │
│                              │                               │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐      │
│  │stream_output│◀───│ checkpoint  │◀───│   memory    │      │
│  └─────────────┘    └─────────────┘    └─────────────┘      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    MCP Gateway (工具层)                       │
│         缓存 / 熔断器 / 限流器 / 重试策略 / 指标              │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌────────┐│
│  │ ERP MCP │ │ SRM MCP │ │Inventory│ │ Budget  │ │Supplier││
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └────────┘│
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    数据存储层                                 │
│              MySQL 8 + Redis + MinIO                         │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 核心功能

### 1. 采购需求澄清助手 (Requirement Agent)

- 对接历史采购、库存、预算和验收规则
- 识别缺失字段、规格歧义和异常采购需求
- 生成需要业务方补充确认的澄清问题
- 输出完整性评分 + 异常检测 + 预算评估

**处理流程**: `context_prepare` → `reasoning` → `result_format`

### 2. 供应商综合评估助手 (Supplier Agent)

- 汇总报价、资质、交付记录和服务条款
- 输出供应商评分和风险项
- 评估维度: 质量/交付/价格/服务/合规/风险
- 使用 jieba 分词进行中文文本分析

**处理流程**: `context_prepare` → `reasoning` → `result_format`

### 3. 采购三单匹配助手 (Three-Way Match Agent)

- 从非结构化合同、订单和发票中识别字段 (视觉模型)
- 自动比对数量、金额、物料、供应商信息
- 标记差异并生成 PDF 对账报告

**处理流程**: `file_parse` → `data_prepare` → `match_compare` → `report_generate`

## 📊 数据来源

### 当前状态：模拟数据

本项目目前使用**模拟数据**进行开发和演示，包括：

- 供应商信息（资质、报价、交付记录）
- 采购订单和合同数据
- 库存和预算数据
- 历史采购记录

模拟数据位于 `scripts/` 目录下，可通过以下命令初始化：

```bash
python scripts/seed_suppliers.py    # 初始化供应商数据
python scripts/reset_suppliers.py   # 重置供应商数据
```

### 生产环境：企业系统对接

在生产环境中，系统设计为**对接企业现有 IT 系统**，通过 MCP (Model Context Protocol) 工具层实现与以下系统的集成：

| 系统类型 | 说明 | MCP 服务 |
|----------|------|----------|
| **ERP** | 企业资源计划系统（采购订单、物料主数据） | `erp_mcp.py` |
| **SRM** | 供应商关系管理系统（供应商信息、资质、报价） | `srm_mcp.py` |
| **WMS** | 仓储管理系统（库存数据） | `inventory_mcp.py` |
| **财务系统** | 预算和发票管理 | `budget_mcp.py` |
| **供应商门户** | 供应商自助服务 | `supplier_mcp.py` |

### MCP 工具层扩展

MCP 网关支持灵活扩展，可快速对接企业已有的 SaaS、ERP 等系统：

```python
# 示例：扩展新的 MCP 服务
from backend.mcp.base import MCPBaseTool

class CustomERPMCP(MCPBaseTool):
    """对接企业自定义 ERP 系统"""
    async def get_purchase_orders(self, params):
        # 调用企业 ERP API
        pass
```

## 🔐 权限管理系统

系统内置了完整的 **RBAC (Role-Based Access Control)** 权限管理体系，支持企业级多角色、多权限的精细化访问控制。目前前端未实现对应权限管理界面，后端已配置好，后续可自行拓展加入。

### 数据模型

```
User (用户)
  │
  └──▶ UserRole (用户角色关联)
         │
         └──▶ Role (角色)
                │
                └──▶ RolePermission (角色权限关联)
                       │
                       └──▶ Permission (权限)
```

### 核心功能

| 功能 | 说明 | 状态 |
|------|------|------|
| 用户管理 | 用户 CRUD、状态管理 | ✅ 已实现 |
| 角色管理 | 角色创建、权限分配 | ✅ 已实现 |
| 权限管理 | 细粒度权限控制 | ✅ 已实现 |
| 登录日志 | 用户登录审计 | ✅ 已实现 |
| 接口权限 | API 级别权限校验 | ✅ 已实现 |

### 当前状态

> **演示模式**: 当前系统使用默认 `admin` 账号登录，拥有全部权限，适合快速体验和开发调试。

> **生产就绪**: 权限系统已完整实现，可直接用于企业多角色场景。只需：
> 1. 在数据库中创建角色和权限数据
> 2. 为用户分配相应角色
> 3. 在 `api/permissions.py` 中配置接口所需权限

### 权限扩展示例

```python
# 在 api/permissions.py 中定义权限检查
from backend.api.permissions import check_permission

@router.get("/sensitive-data")
async def get_sensitive_data(current_user = Depends(check_permission("data:read"))):
    # 只有拥有 data:read 权限的用户才能访问
    pass
```

### 多角色场景

系统支持灵活的多角色配置，适用于企业复杂组织架构：

| 角色 | 典型权限 | 使用场景 |
|------|----------|----------|
| **管理员** | 全部权限 | 系统管理、配置 |
| **采购经理** | 需求管理、供应商评估、审批 | 采购业务决策 |
| **采购专员** | 需求提交、三单匹配 | 日常采购操作 |
| **财务人员** | 发票查看、预算管理 | 财务审核 |
| **供应商** | 报价提交、资质上传 | 供应商协作 |

## 🛠️ 技术栈

### 后端

| 类别 | 技术 |
|------|------|
| **运行时** | Python 3.12 |
| **Web 框架** | FastAPI + Uvicorn |
| **ORM** | SQLAlchemy 2.x (异步) |
| **数据库** | MySQL 8 + aiomysql |
| **缓存** | Redis 5.x |
| **对象存储** | MinIO |
| **AI 框架** | LangGraph + LangChain |
| **LLM** | XiaoMi-mimo-2.5-pro |
| **视觉模型** | XiaoMi-mimo-2.5 |
| **认证** | JWT (python-jose + passlib + bcrypt) |
| **日志** | Loguru + structlog |
| **监控** | Prometheus + Langfuse |
| **PDF 处理** | pdfplumber + weasyprint + xhtml2pdf |
| **中文分词** | jieba |
| **流式传输** | SSE (Server-Sent Events) |
| **数据库迁移** | Alembic |

### 前端

| 类别 | 技术 |
|------|------|
| **框架** | Vue 3.4 + TypeScript |
| **构建工具** | Vite 5 |
| **UI 组件库** | Element Plus |
| **状态管理** | Pinia |
| **路由** | Vue Router 4 |
| **HTTP 客户端** | Axios |
| **Markdown 渲染** | markdown-it |
| **样式** | Sass |

### 部署/运维

| 类别 | 技术 |
|------|------|
| **容器化** | Docker + Docker Compose |
| **反向代理** | Nginx |
| **指标采集** | Prometheus |
| **可视化** | Grafana |
| **日志聚合** | Loki + Promtail |
| **LLM 可观测性** | Langfuse |

## 📁 项目结构

```
PurchaseProject/
├── backend/                     # Python 后端
│   ├── main.py                  # FastAPI 应用入口
│   ├── settings.py              # 全局配置
│   ├── api/                     # API 路由层
│   │   └── v1/                  # API v1 版本
│   ├── model/                   # SQLAlchemy ORM 模型
│   ├── repository/              # 数据访问层 (Repository 模式)
│   ├── service/                 # 业务逻辑层
│   ├── graph/                   # LangGraph 图定义
│   │   ├── main/                # Main Graph 节点
│   │   └── sub/                 # Sub Graph (业务图)
│   ├── mcp/                     # MCP 工具层
│   ├── ai/                      # AI 客户端
│   ├── dto/                     # 数据传输对象
│   ├── core/                    # 核心基础设施
│   ├── middleware/               # 中间件
│   ├── prompt/                  # Prompt 模板
│   └── migrations/              # Alembic 数据库迁移
│
├── frontend/                    # Vue3 前端
│   └── src/
│       ├── api/                 # API 调用层
│       ├── views/               # 页面视图
│       ├── components/          # 组件
│       ├── stores/              # Pinia 状态管理
│       └── router/              # 路由配置
│
├── docker/                      # Docker 部署配置
├── docs/                        # 项目文档
├── scripts/                     # 工具脚本
└── pyproject.toml               # Python 依赖管理
```

## 🚀 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+
- MySQL 8.0+
- Redis 7.0+
- MinIO (可选，用于文件存储)

### 1. 克隆项目

```bash
git clone https://github.com/your-org/purchase-ai-agent.git
cd purchase-ai-agent
```

### 2. 后端配置

```bash
# 复制环境变量配置
cp .env.example .env

# 编辑 .env 文件，配置以下必要项:
# - DATABASE_URL: MySQL 连接字符串
# - REDIS_URL: Redis 连接字符串
# - SECRET_KEY: JWT 密钥
# - LLM_API_KEY: DeepSeek API Key
# - LLM_BASE_URL: 硅基流动 API 地址

# 安装 Python 依赖 (使用 uv)
pip install uv
uv sync

# 或使用 pip
pip install -e .

# 运行数据库迁移
cd backend
alembic upgrade head

# 启动后端服务
python main.py
```

后端服务将在 `http://localhost:13801` 启动。

### 3. 前端配置

#### 开发环境

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端开发服务器将在 `http://localhost:5173` 启动，并自动代理 API 请求到后端。

#### 生产环境部署

**方式一：直接打包部署（推荐）**

```bash
cd frontend

# 安装依赖
npm install

# 打包生产版本
npm run build
```

打包完成后，将 `frontend/dist` 文件夹上传到服务器，然后配置 Nginx：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态资源
    location / {
        root /path/to/dist;  # 指向上传的 dist 目录
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://localhost:13701;  # 后端地址
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # SSE 支持（流式对话必须）
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 86400s;
        proxy_send_timeout 86400s;
        chunked_transfer_encoding on;
    }
}
```

**方式二：Docker 部署**

```bash
cd docker
docker-compose up -d frontend
```

Docker 会自动构建并部署前端，包含 Nginx 配置。

### 4. 访问应用

- 前端地址: http://localhost:5173
- API 文档: http://localhost:13801/docs
- 健康检查: http://localhost:13801/health

## 🐳 Docker 部署

使用 Docker Compose 一键部署整个应用栈：

```bash
cd docker

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
```

### 服务端口

| 服务 | 端口 | 说明 |
|------|------|------|
| backend | 13701 | FastAPI 后端 |
| frontend | 13702 | Nginx 前端 |
| prometheus | 13703 | 指标采集 |
| grafana | 13704 | 可视化面板 |
| langfuse | 13705 | LLM 可观测性 |
| loki | 13706 | 日志聚合 |

## 📚 API 文档

所有 API 路由前缀: `/api/v1`

### 认证模块

```
POST   /api/v1/auth/login      # 用户登录
POST   /api/v1/auth/refresh    # 刷新 Token
POST   /api/v1/auth/logout     # 用户登出
GET    /api/v1/auth/me         # 获取当前用户信息
```

### 对话模块

```
POST   /api/v1/chat/stream     # SSE 流式对话
GET    /api/v1/chat/history    # 获取对话历史
```

### 会话管理

```
POST   /api/v1/sessions        # 创建会话
GET    /api/v1/sessions        # 获取会话列表
GET    /api/v1/sessions/{id}   # 获取会话详情
DELETE /api/v1/sessions/{id}   # 删除会话
```

### 需求分析

```
POST   /api/v1/requirement/save           # 保存需求分析
GET    /api/v1/requirement/{id}           # 获取需求详情
GET    /api/v1/requirement/history/list   # 获取历史记录
POST   /api/v1/requirement/{id}/lock      # 锁定需求
```

### 三单匹配

```
POST   /api/v1/match/upload    # 上传文件进行匹配
```

### 系统

```
GET    /api/v1/health          # 健康检查
GET    /api/v1/metrics         # Prometheus 指标
```

## 🔧 配置说明

### 环境变量 (.env)

```bash
# 数据库配置
DATABASE_URL=mysql+aiomysql://user:password@localhost:3306/purchase_db

# Redis 配置
REDIS_URL=redis://localhost:6379/0

# JWT 配置
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# LLM 配置 (DeepSeek via 硅基流动)
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://api.siliconflow.cn/v1
LLM_MODEL=deepseek-ai/DeepSeek-V3

# VLM 配置 (Qwen2-VL)
VLM_API_KEY=your-api-key
VLM_BASE_URL=https://api.siliconflow.cn/v1
VLM_MODEL=Qwen/Qwen2-VL-72B-Instruct

# MinIO 配置 (可选)
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=purchase

# Langfuse 配置 (可选)
LANGFUSE_PUBLIC_KEY=your-public-key
LANGFUSE_SECRET_KEY=your-secret-key
LANGFUSE_HOST=https://cloud.langfuse.com
```

## 📊 监控与可观测性

### Prometheus 指标

访问 `http://localhost:13703` 查看 Prometheus 指标面板。

### Grafana 可视化

访问 `http://localhost:13704` 查看 Grafana 监控面板（默认账号: admin/admin）。

### Langfuse LLM 监控

访问 `http://localhost:13705` 查看 LLM 调用链路和性能分析。

## 🧪 开发指南

### 运行测试

```bash
# 后端测试
cd backend
pytest

# 前端测试
cd frontend
npm run test
```

### 代码规范

后端使用 Ruff 进行代码格式化和检查：

```bash
# 格式化代码
ruff format .

# 检查代码
ruff check .
```

### 数据库迁移

```bash
cd backend

# 生成迁移文件
alembic revision --autogenerate -m "描述信息"

# 执行迁移
alembic upgrade head

# 回滚迁移
alembic downgrade -1
```

## 📝 文档

项目文档位于 `docs/` 目录：

- `需求文档.md` - 业务需求说明
- `部署文档.md` - 详细部署指南
- `project_prompt.md` - 项目概述
- `phase-01/` 至 `phase-09/` - 分阶段设计文档

## 🤝 贡献指南

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/your-feature`)
3. 提交更改 (`git commit -m 'Add some feature'`)
4. 推送到分支 (`git push origin feature/your-feature`)
5. 创建 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 👥 团队

- 项目维护者: [Your Name]
- 联系邮箱: your.email@example.com

## 🙏 致谢

- [LangGraph](https://github.com/langchain-ai/langgraph) - 多智能体编排框架
- [FastAPI](https://fastapi.tiangolo.com/) - 高性能 Python Web 框架
- [Vue.js](https://vuejs.org/) - 渐进式 JavaScript 框架
- [Element Plus](https://element-plus.org/) - Vue 3 UI 组件库

---

**⭐ 如果这个项目对你有帮助，请给个 Star 支持一下！**
