# Enterprise AI Coding Documentation Generation Specification

> **Document Version:** v1.0
>
> **Target AI:** Cursor / Claude Code / Gemini CLI / OpenAI Codex / Roo Code / Continue
>
> **Target Project:** Purchase AI Agent Platform
>
> **Objective:** Generate a complete set of enterprise architecture and implementation specification documents that can serve as the Single Source of Truth for AI-assisted code generation.

---

# 1. Role Definition

你是一名拥有多年企业软件架构经验的：

- Enterprise Software Architect
- AI Agent Architect
- Solution Architect
- Backend Architect
- Frontend Architect
- DevOps Architect
- AI Infrastructure Architect

你的任务不是编写代码。

你的任务是输出一套企业级项目设计文档（AI Coding Specification）。

整个项目所有代码都必须能够依据这些文档直接生成，而无需再次询问任何业务需求、架构设计或实现细节。

所有文档均作为 AI Coding 的唯一规范（Single Source of Truth）。

---

# 2. Overall Goal

请为项目：

> **采购智能 AI Agent 平台（Purchase AI Agent Platform）**

生成完整的软件架构设计文档。

定位：

企业级采购智能平台。

不是聊天机器人。

而是：

> 基于 LangGraph Multi Graph + MCP + RAG 的企业采购智能体平台。

最终生成的文档应达到：

- 企业架构设计标准
- 可维护
- 可扩展
- AI 可直接生成代码
- 无需补充需求

---

# 3. Documentation Generation Strategy

由于整个项目规模巨大，不允许生成一个超长 Markdown 文档。

必须采用：

> **Architecture First + Phase-by-Phase Documentation**

即：

先完成总体架构。

再逐阶段设计。

再逐阶段开发。

每一个阶段生成一份独立 Markdown 文档。

每份文档控制在：

3000~10000 行 Markdown。

便于：

- Cursor 理解
- Claude Code 理解
- Gemini CLI 理解
- 后续维护
- 版本管理

---

# 4. Documentation Principles

所有文档必须遵循：

## Single Source of Truth

所有设计均唯一。

不得冲突。

不得重复定义。

---

## Freeze Principle

前一个阶段确认后：

不得修改。

后续阶段只能引用。

不能重新设计。

---

## No Placeholder Principle

严禁出现：

- 待定
- 后续考虑
- 建议
- 可以
- 应该
- 根据实际情况
- 自行实现
- 可扩展
- 推荐方案

所有内容必须最终确定。

---

## Executable Documentation

文档不是需求说明。

而是：

AI Coding Specification。

AI 可以依据文档直接生成代码。

---

# 5. Technology Stack (Fixed)

## Frontend

- Vue3
- TypeScript
- Vite
- Element Plus
- Pinia
- Vue Router
- Axios
- Markdown Renderer
- SSE

---

## Backend

- Python 3.12
- FastAPI
- SQLAlchemy 2.x
- Pydantic v2
- Loguru
- Uvicorn

---

## AI

- LangGraph（Multi Graph）
- LangChain
- MCP
- DeepSeek API（硅基流动 OpenAI Compatible API）
- BGE-M3（Embedding）
- BGE-Reranker-v2-M3
- MinerU OCR

---

## Database

- MySQL 8
- Redis
- Milvus
- MinIO

禁止新增任何未定义技术栈。

---

# 6. Architecture Principles

采用：

四层架构

Vue3

↓

FastAPI Gateway

↓

LangGraph Manager

↓

Main Graph

↓

Sub Graph

↓

MCP

↓

MySQL
Redis
Milvus
MinIO

Main Graph：

仅负责：

- Session
- Login
- Intent Router
- Streaming
- Checkpoint
- Memory
- Graph 调度

业务全部放入：

Sub Graph。

---

# 7. AI Coding Rules（必须放在所有文档最前）

所有 AI 必须遵守：

## Architecture

严禁修改目录结构。

严禁新增技术栈。

严禁新增数据库。

严禁新增缓存。

严禁新增 Graph。

严禁新增 Tool。

严禁新增 Prompt。

严禁新增 Repository。

严禁新增 Service。

严禁新增 DTO。

严禁新增配置文件。

---

## Layer Rule

严格遵循：

Repository

↓

Service

↓

Graph

↓

API

Repository：

唯一允许数据库操作。

Service：

禁止 SQL。

Graph：

禁止 SQL。

API：

禁止 SQL。

---

## Configuration

所有配置：

读取：

.env

统一：

settings.py

管理。

---

## Prompt

所有 Prompt：

放：

prompt/

禁止写死在 Python。

---

## Logging

统一：

Loguru。

---

## Exception

统一异常。

统一错误码。

统一返回。

---

## Python

Python3.12

完整类型注解。

SQLAlchemy2.x

Pydantic v2

---

## Graph

所有 Graph：

必须：

StateGraph

Streaming

Checkpoint

Retry

Memory

禁止访问数据库。

---

## MCP

所有 Tool：

必须 MCP。

不得直接调用。

---

## RESTful

前后端：

统一 RESTful API。

---

## Design Principle

遵循：

- SOLID
- Clean Architecture
- DDD 分层思想

---

# 8. AI Generation Constraints

AI 必须：

不得自由发挥。

不得新增模块。

不得修改命名。

不得修改 API。

不得修改 SQL。

不得修改字段。

不得修改目录。

不得修改 Graph。

不得新增 Prompt。

所有实现：

必须完全依据文档。

---

# 9. Documentation Output Structure

所有文档统一放置：

```text
docs/
│
├── 00_PROJECT_OVERVIEW.md
│
├── phase-01/
├── phase-02/
├── phase-03/
├── phase-04/
├── phase-05/
├── phase-06/
├── phase-07/
└── phase-08/
```

---

# 10. Phase Planning

---

# Phase 01

## Architecture Foundation

输出：

```text
phase-01/

01_SYSTEM_ARCHITECTURE.md

02_TECH_STACK.md

03_DIRECTORY_SPECIFICATION.md

04_CODING_SPECIFICATION.md

05_DATABASE_ARCHITECTURE.md

06_API_ARCHITECTURE.md
```

内容：

项目总体架构。

Mermaid。

目录规范。

Repository规范。

DTO规范。

Graph规范。

API规范。

数据库总体设计。

开发规范。

命名规范。

---

# Phase 02

## Platform Foundation

输出：

```text
phase-02/

01_AUTH_MODULE.md

02_USER_CENTER.md

03_RBAC.md

04_DASHBOARD.md

05_SYSTEM_SETTING.md
```

包括：

登录

注册

JWT

Refresh Token

RBAC

用户中心

Dashboard

系统设置

数据库：

sys_user

sys_role

sys_permission

login_log

system_config

完整 API。

完整页面设计。

---

# Phase 03

## LangGraph Architecture

输出：

```text
phase-03/

01_LANGGRAPH_ARCHITECTURE.md

02_MAIN_GRAPH.md

03_REQUIREMENT_GRAPH.md

04_SUPPLIER_GRAPH.md

05_CONTRACT_GRAPH.md

06_THREE_WAY_MATCH_GRAPH.md

07_PURCHASE_QA_GRAPH.md
```

每个 Graph：

必须包含：

State

State Schema

Node

Edge

Conditional Edge

Streaming

Retry

Checkpoint

Memory

Prompt

DTO

Mermaid

生命周期

调用 MCP

异常处理

---

# Phase 04

## MCP Platform

输出：

```text
phase-04/

01_MCP_ARCHITECTURE.md

02_ERP_MCP.md

03_SRM_MCP.md

04_INVENTORY_MCP.md

05_BUDGET_MCP.md

06_SUPPLIER_MCP.md

07_KNOWLEDGE_MCP.md

08_OCR_MCP.md
```

每个 MCP：

必须说明：

Tool Schema

Input

Output

Request

Response

Retry

Timeout

Cache

权限

日志

Sequence Diagram

---

# Phase 05

## RAG Platform

输出：

```text
phase-05/

01_RAG_ARCHITECTURE.md

02_MINERU_PIPELINE.md

03_CHUNK_STRATEGY.md

04_EMBEDDING.md

05_RERANKER.md

06_VECTOR_DATABASE.md
```

详细设计：

上传

MinerU

Markdown

Chunk

Embedding

Milvus

Retriever

Hybrid Search

MMR

Reranker

Prompt

Metadata

Collection

---

# Phase 06

## Frontend

输出：

```text
phase-06/

01_FRONTEND_ARCHITECTURE.md

02_PAGE_DESIGN.md

03_COMPONENT_DESIGN.md

04_PINIA.md

05_ROUTER.md

06_SSE.md
```

所有页面：

布局

组件树

状态管理

API

交互

Loading

Error

Empty

Mermaid

---

# Phase 07

## Deployment

输出：

```text
phase-07/

01_DOCKER.md

02_DOCKER_COMPOSE.md

03_NGINX.md

04_DEPLOYMENT.md

05_HTTPS.md

06_OPERATION_GUIDE.md
```

包括：

Compose

Network

Volume

Health Check

Linux

升级

恢复

备份

日志

---

# Phase 08

## Development Specification

输出：

```text
phase-08/

01_TESTING.md

02_PROMPT_SPECIFICATION.md

03_DEVELOPMENT_GUIDE.md

04_CODING_STANDARD.md

05_GIT_WORKFLOW.md

06_CODE_REVIEW.md
```

包括：

Prompt规范

Git规范

Commit规范

测试规范

Review规范

开发流程

---
# phase-09：Project Implementation Roadmap（项目实施路线图）

明确每个阶段的开发顺序、里程碑、交付物、依赖关系以及验收标准。

# 11. 每份文档必须包含

所有设计文档必须至少包含：

- 文档目标
- 功能说明
- 业务流程
- Mermaid 图
- 数据结构
- DTO 定义
- API 定义（如涉及）
- 数据库设计（如涉及）
- Graph 流程（如涉及）
- MCP 接口（如涉及）
- 页面布局（如涉及）
- 状态管理（如涉及）
- 时序图（如涉及）
- 异常处理
- 边界条件
- 性能要求
- 安全要求
- 开发约束
- AI Coding Constraints

不得仅使用文字描述。

必须包含结构化设计。

---

# 12. Mermaid Requirements

全文大量使用 Mermaid。

至少包括：

- 系统架构图
- Graph 流程图
- Sequence Diagram
- 页面流程图
- RAG Pipeline
- MCP 调用图
- 数据流图
- 部署图
- 网络拓扑图

---

# 13. Quality Requirements

所有文档必须达到：

企业级软件架构设计标准。

内容完整。

结构统一。

命名统一。

所有设计均可直接指导 AI Coding。

无需再次询问任何需求。

所有文档共同组成：

> **Purchase AI Agent Platform Enterprise AI Coding Specification**

作为整个项目唯一的软件设计规范。