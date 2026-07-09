# 01 SCOPE SIMPLIFICATION — 最终范围

> **文档版本:** v3.0
>
> **所属阶段:** Phase 05 — 前置规划
>
> **文档类型:** 架构决策记录 (ADR)
>
> **决策依据:** 需求文档仅 3 个业务场景，以最快速度跑通功能。

---

## 1. 最终范围

```
┌──────────────────────────────────────────────────────────┐
│                 最终架构: 3 Graph + 5 MCP                 │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  前端 (Vue3 SPA)                                         │
│    │                                                     │
│    ▼                                                     │
│  FastAPI Gateway (JWT 登录)                               │
│    │                                                     │
│    ▼                                                     │
│  Main Graph (session / login / intent_router / streaming)│
│    │                                                     │
│    ├──→ Requirement Graph ──→ ERP + Inventory + Budget   │
│    ├──→ Supplier Graph    ──→ SRM + Supplier             │
│    └──→ ThreeWayMatch     ──→ ERP + Qwen-VL (文件解析)    │
│                                                          │
│  数据层: MySQL + Redis                                    │
│  文件解析: pdfplumber (数字PDF) → Qwen-VL (扫描件降级)    │
│  记忆:   MySQL 存摘要，对话开头取最近 5 条                  │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

---

## 2. 保留清单

### Sub Graph（3 个）

| 文档 | 模块 | 场景 |
|------|------|------|
| 03_REQUIREMENT_GRAPH.md | 需求澄清 | 对接历史采购、库存、预算和验收规则 |
| 04_SUPPLIER_GRAPH.md | 供应商评估 | 六维度评分 + 风险识别 |
| 06_THREE_WAY_MATCH_GRAPH.md | 三单匹配 | 双入口：数据库查询 PO/入库单/发票 + 文件上传(pdfplumber + Qwen-VL 字段提取) → 四维比对 |

Main Graph 意图路由: `requirement` / `supplier` / `three_way_match` / `unknown`

### MCP Server（5 个）

| 文档 | Server | 核心 Tool |
|------|--------|----------|
| 02_ERP_MCP.md | ERP | query_purchase_order / query_contract / query_invoice |
| 03_SRM_MCP.md | SRM | query_supplier / query_supplier_detail / get_supplier_list |
| 04_INVENTORY_MCP.md | Inventory | query_stock / get_stock_alert / query_stock_history |
| 05_BUDGET_MCP.md | Budget | query_budget / validate_budget |
| 06_SUPPLIER_MCP.md | Supplier | evaluate_supplier / rank_suppliers |

### 平台模块（2 个）

| 功能 | 说明 |
|------|------|
| JWT 登录 | `POST /api/auth/login` + `POST /api/auth/refresh`，中间件校验 |
| 预置账号 | 数据库初始化脚本写入，无注册功能 |
| 文件解析 | pdfplumber 提取数字 PDF 文本/表格 → Qwen-VL 处理扫描件降级 |

### 基础设施

| 组件 | 用途 |
|------|------|
| MySQL 8 | 业务数据 + 对话记忆（FULLTEXT ngram 索引） |
| Redis | Session 缓存 + LangGraph Checkpoint |

### 记忆

```
写入: 每个对话结束 → MemoryManager Node 提取摘要 + LLM 生成 3-5 个关键词
      → 写入 conversation_memory 表

召回: 每个对话开始 → 按关键词 + 时间取最近 5 条
      → 塞入 System Prompt: "用户之前关注过: [摘要1], [摘要2]..."

升级路径: 仅当记忆量 > 5000 条时 → 改 .env 切换到 ES
```

---

## 3. 砍掉清单

以下模块**不做实现，不留接口，不考虑扩展**：

| 模块 | 砍掉理由 |
|------|---------|
| Contract Graph（合同智能管理） | 需求文档无此场景 |
| QA Graph（智能问答） | 需求文档无此场景 |
| Knowledge MCP（知识库 RAG） | 三个场景均不需要非结构化文档检索 |
| RBAC / 注册 / 用户管理 | 个人项目，登录即用 |
| Dashboard | 非核心功能 |
| System Setting UI | .env 硬编码够用 |
| ExternalDataService | 无工商/行情/汇率需求 |
| Milvus | 无向量检索需求 |
| BGE-M3 / BGE-Reranker | 无 Embedding/Rerank 需求 |

---

## 4. 扩展点

```
扩展点 1: 记忆检索
  MySQL FULLTEXT ──(量大了改 .env)──→ Elasticsearch

扩展点 2: 文件解析
  Qwen-VL (云端) ──(数据安全需求)──→ MinerU (本地部署)
  企业阶段: 本地 MinerU 替代 Qwen-VL，数据不出内网

切换方式: 改 .env + pip install，Graph 层零改动。
```

---

## 5. 依赖清单

```toml
[project]
dependencies = [
    "fastapi>=0.136.3",
    "uvicorn[standard]>=0.48.0",
    "sqlalchemy[asyncio]>=2.0.0",
    "pydantic>=2.0.0",
    "pymysql>=1.1.0",
    "redis>=5.0.0",
    "langgraph>=1.2.2",
    "langchain>=1.3.2",
    "langchain-openai>=0.4.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "python-dotenv>=1.0.0",
    "loguru>=0.7.0",
    "httpx>=0.28.0",
    "pdfplumber>=0.11.0",
]
```

---

## 6. Phase 05 产出

```
✅ 00_DATA_ASSESSMENT.md — 数据全景评估
✅ 01_SCOPE_SIMPLIFICATION.md — 范围精简 + 扩展设计（本文档）
⏭  RAG 整体跳过

三单匹配文件解析方案:
  当前: pdfplumber (数字PDF) + Qwen-VL (扫描件降级)
  扩展: MinerU 本地部署 (企业数据安全)
```
