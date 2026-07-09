# PurchaseProject — 项目记忆

## 项目定位
采购智能 AI Agent 平台，基于 LangGraph Multi Graph + MCP 的个人采购智能体系统。

## 技术栈（精简后）
- 后端: Python 3.12 + FastAPI + SQLAlchemy 2.x + Pydantic v2 + Loguru
- AI: LangGraph + LangChain + MCP + DeepSeek (硅基流动) + Qwen-VL (文件解析)
- 前端: Vue3 + TypeScript + Vite + Element Plus + Pinia + Vue Router + Axios + SSE
- 存储: MySQL 8 + Redis

## 核心范围（2026-07-09 最终确定）
- 3 Sub Graph: Requirement / Supplier / ThreeWayMatch
- 5 MCP Server: ERP / SRM / Inventory / Budget / Supplier
- 1 平台模块: Auth (JWT 登录，无注册/用户管理)
- 三单匹配文件解析: Qwen-VL (当前), MinerU (扩展)
- 记忆: MySQL 存摘要 + 关键词，对话开头取最近 5 条
- 砍掉: Contract Graph / QA Graph / Knowledge MCP / RBAC / Dashboard / SystemSetting / 外部数据 / Milvus / BGE-M3 / BGE-Reranker
- 扩展点:
  1. 记忆检索 MySQL → ES (量大了改配置切换)
  2. 文件解析 Qwen-VL → MinerU (企业本地部署，数据安全)

## 架构核心规则
1. 四层架构严格分层：Repository → Service → Graph → API，不可跨层调用
2. Main Graph 仅负责 6 项职责：Session / Login / Intent Router / Streaming / Checkpoint / Memory
3. 所有 MCP Tool 调用必须通过 MCP Gateway
4. 所有 Prompt 存储在 prompt/ 目录，禁止写死在 Python 中
5. 所有日志使用 Loguru，禁止 print/logging
6. 所有异常使用全局异常体系 (ErrorCodes)
7. 完整类型注解，Pydantic v2 语法，SQLAlchemy 2.x 风格

## 开发阶段
- [x] Phase 01 — 架构基础（2026-07-09 完成）
- [x] Phase 02 — 平台基础（2026-07-09 完成）
- [x] Phase 03 — LangGraph（2026-07-09 完成，7 份文档 8910 行）
- [x] Phase 04 — MCP（2026-07-09 完成，8 份文档 8003 行）
- [x] Phase 05 — 范围精简 + 数据评估（2026-07-09 完成）
- [x] project_prompt.md — 已同步精简后内容（2026-07-09）
- [ ] Phase 06 — 前端
- [ ] Phase 07 — 部署
- [ ] Phase 08 — 开发规范
- [ ] Phase 09 — 路线图
