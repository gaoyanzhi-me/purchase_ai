# 数据准备清单 — PurchaseProject

> 生成日期：2026-07-10 | 基于全部 41 份文档 + 后端代码全面梳理

---

## 总览

| 类别 | 数据项数量 | P0 (最高) | P1 (高) | P2 (中) | P3 (低) |
|------|-----------|----------|---------|---------|---------|
| 数据库表结构 | 24 张表 | 24 | - | - | - |
| 种子数据/初始化数据 | 11 项 | 7 | 4 | - | - |
| MCP Tool 接口数据 | 20 个 Tool | 12 | 6 | 2 | - |
| Prompt 模板文件 | 30 个 | 4 | - | 26 | - |
| MinIO 文件存储 | 10 项 | 3 | - | 4 | 3 |
| Redis 缓存项 | 7 项 | 3 | 4 | - | - |
| 环境配置 (.env) | 18 项 | 14 | 4 | - | - |
| Docker 容器服务 | 5 个 | 5 | - | - | - |
| 外部数据缺口 | 10 项 | 2 | 5 | 3 | - |
| **合计** | **~135 项** | | | | |

---

## 一、基础设施（P0 — 必须最先准备）

### 1.1 Docker 容器服务

| # | 服务 | 镜像 | 端口 | 预计数据来源 |
|---|------|------|------|-------------|
| 1 | MySQL 8.0 | `mysql:8.0` | 3306 | Docker Hub 官方镜像 |
| 2 | Redis 7 | `redis:7-alpine` | 6379 | Docker Hub 官方镜像 |
| 3 | MinIO | `minio/minio:latest` | 9000 (API) / 9001 (Console) | Docker Hub 官方镜像 |
| 4 | Backend | 自定义 Dockerfile | 8000 | 项目本地构建 |
| 5 | Frontend | 自定义 Dockerfile | 80 | 项目本地构建 |

> 配置来源：`docker/docker-compose.yml`

### 1.2 环境配置 (.env)

| # | 配置键 | 示例值 | 预计来源 |
|---|--------|--------|---------|
| 1 | `MYSQL_HOST` | `127.0.0.1` | 本地/Docker 内网 |
| 2 | `MYSQL_PORT` | `3306` | 固定值 |
| 3 | `MYSQL_USER` | `root` | 自行设定 |
| 4 | `MYSQL_PASSWORD` | - | 自行生成 |
| 5 | `MYSQL_DATABASE` | `purchase_platform` | 建库脚本 |
| 6 | `REDIS_HOST` | `127.0.0.1` | 本地/Docker 内网 |
| 7 | `REDIS_PORT` | `6379` | 固定值 |
| 8 | `REDIS_PASSWORD` | - | 可选 |
| 9 | `MINIO_ENDPOINT` | `127.0.0.1:9000` | 本地/Docker 内网 |
| 10 | `MINIO_ACCESS_KEY` | `minioadmin` | Docker 环境变量 |
| 11 | `MINIO_SECRET_KEY` | `minioadmin` | Docker 环境变量 |
| 12 | `MINIO_BUCKET_NAME` | `purchase-files` | 代码自动创建 |
| 13 | `OPENAI_API_KEY` | - | **[硅基流动](https://siliconflow.cn)** 申请 |
| 14 | `OPENAI_API_BASE` | `https://api.siliconflow.cn/v1` | 硅基流动 API 地址 |
| 15 | `LLM_DEFAULT_MODEL` | `deepseek-chat` | 硅基流动模型列表 |
| 16 | `QwenVL_API_KEY` | - | **[硅基流动](https://siliconflow.cn)** 申请 |
| 17 | `QwenVL_BASE_URL` | `https://api.siliconflow.cn/v1` | 硅基流动 API 地址 |
| 18 | `JWT_SECRET_KEY` | - | 自行生成（`openssl rand -hex 32`） |

---

## 二、数据库表结构（P0 — 共 24 张表）

### 2.1 系统基础表（8 张）

| # | 表名 | 说明 | 预计数据来源 |
|---|------|------|-------------|
| 1 | `sys_user` | 用户表 | 初始化脚本（预置 admin 账号） |
| 2 | `sys_role` | 角色表 | SQL 种子脚本（6 个角色） |
| 3 | `sys_permission` | 权限表 | SQL 种子脚本（完整权限树） |
| 4 | `sys_user_role` | 用户-角色关联 | SQL 种子脚本 |
| 5 | `sys_role_permission` | 角色-权限关联 | SQL 种子脚本 |
| 6 | `login_log` | 登录日志 | 运行时自动记录（空表即可） |
| 7 | `system_config` | 系统配置 | SQL 种子脚本（键值对配置） |
| 8 | `conversation_memory` | 对话记忆 | 运行时自动记录（空表即可） |

### 2.2 业务交易表（13 张）

| # | 表名 | 说明 | 预计数据来源 |
|---|------|------|-------------|
| 9 | `purchase_order` | 采购订单主表 | **种子脚本模拟** / 后期对接 ERP |
| 10 | `purchase_order_item` | 采购订单明细 | **种子脚本模拟** / 后期对接 ERP |
| 11 | `contract` | 合同表 | **种子脚本模拟** / 后期对接 ERP |
| 12 | `invoice` | 发票表 | **种子脚本模拟** / 后期对接 ERP |
| 13 | `supplier` | 供应商信息表 | **种子脚本模拟** / 后期对接 SRM |
| 14 | `supplier_qualification` | 供应商资质 | **种子脚本模拟** / 后期对接 SRM |
| 15 | `supplier_quotation` | 供应商报价 | **种子脚本模拟** / 后期对接 SRM |
| 16 | `supplier_delivery_record` | 供应商交付记录 | **种子脚本模拟** / 后期对接 SRM |
| 17 | `supplier_quality_metric` | 供应商质量指标 | **种子脚本模拟** / 后期对接 SRM |
| 18 | `stock` | 库存表 | **种子脚本模拟** / 后期对接 WMS |
| 19 | `stock_transaction` | 库存出入库记录 | **种子脚本模拟** / 后期对接 WMS |
| 20 | `budget` | 预算表 | **种子脚本模拟** / 后期对接财务系统 |
| 21 | `budget_transaction` | 预算使用记录 | **种子脚本模拟** / 后期对接财务系统 |

### 2.3 三单匹配专用表（3 张）

| # | 表名 | 说明 | 预计数据来源 |
|---|------|------|-------------|
| 22 | `match_batch` | 三单匹配批次主表 | 运行时按需创建（空表即可） |
| 23 | `match_document` | 匹配文档解析结果 | Qwen-VL 解析后写入（空表即可） |
| 24 | `match_discrepancy` | 匹配差异明细 | 匹配引擎输出（空表即可） |

---

## 三、种子数据 — 详细规格（P0/P1）

### 3.1 管理员预置账号（P0）

| 字段 | 值 | 来源 |
|------|-----|------|
| username | `admin` | 硬编码预置 |
| password | `admin123`（bcrypt 加密） | 初始化脚本生成 |
| email | `admin@example.com` | 硬编码预置 |
| is_active | `true` | 硬编码预置 |

### 3.2 角色种子数据（P0）

| 角色编码 | 角色名称 | 说明 |
|---------|---------|------|
| `ROLE_ADMIN` | 超级管理员 | 全部权限 |
| `ROLE_PURCHASE_MANAGER` | 采购经理 | 审批权限 |
| `ROLE_PURCHASER` | 采购员 | 创建/查看订单 |
| `ROLE_FINANCE` | 财务审计 | 预算/发票/三单匹配 |
| `ROLE_WAREHOUSE` | 仓管员 | 库存管理 |
| `ROLE_USER` | 普通用户 | 只读查看 |

### 3.3 权限种子数据（P0）

按 `menu → button → api` 三层树形结构，覆盖以下模块：

| 模块 | 权限范围 | 数量（约） |
|------|---------|-----------|
| 采购管理 | `purchase:*` | ~12 条 |
| 供应商管理 | `supplier:*` | ~10 条 |
| 库存管理 | `inventory:*` | ~6 条 |
| 预算管理 | `budget:*` | ~6 条 |
| 三单匹配 | `match:*` | ~8 条 |
| 系统管理 | `system:*` | ~8 条 |

> 共计约 50 条权限记录

### 3.4 业务种子数据（P1 — 各 5~30 条）

| # | 种子数据 | 建议数量 | 预计来源 |
|---|---------|---------|---------|
| 1 | 供应商信息 | 5-10 个 | **SQL 脚本模拟**，含名称/联系人/地址/银行账户等 |
| 2 | 供应商资质 | 供应商 × 2-3 条 | SQL 脚本，含 ISO9001/CCC 等证书信息 |
| 3 | 供应商报价 | 供应商 × 3-5 条 | SQL 脚本，不同物料/批量的历史报价 |
| 4 | 采购订单 | 10-20 条 | SQL 脚本，覆盖待审批/执行中/已完成/已取消状态 |
| 5 | 采购订单明细 | 订单 × 2-5 行 | SQL 脚本，关联物料的品名/数量/单价 |
| 6 | 合同 | 5-10 份 | SQL 脚本，关联订单的合同信息 |
| 7 | 发票 | 5-10 张 | SQL 脚本，关联订单的发票信息 |
| 8 | 库存 | 20-30 条 | SQL 脚本，含安全库存/当前库存/仓库位置 |
| 9 | 库存出入库记录 | 库存 × 3-5 条 | SQL 脚本 |
| 10 | 部门预算 | 5-8 个 | SQL 脚本，含年度预算总额/已使用/可用余额 |
| 11 | 预算使用记录 | 预算 × 5-10 条 | SQL 脚本 |

---

## 四、MCP Tool 数据接口（P0/P1）

所有 MCP Tool 在当前阶段均读取 MySQL 种子数据，后期可切换为对接真实外部系统。

### 4.1 ERP MCP（5 个 Tool）

| # | Tool 名称 | 功能 | 数据来源（当前） | 数据来源（远期） |
|---|----------|------|----------------|----------------|
| 1 | `erp.get_purchase_order` | 查询采购订单详情 | MySQL `purchase_order` + `purchase_order_item` | 企业 ERP 系统 API |
| 2 | `erp.query_purchase_history` | 查询历史采购记录 | MySQL 聚合查询 | 企业 ERP 系统 API |
| 3 | `erp.get_contract` | 查询合同详情 | MySQL `contract` | 企业 ERP 系统 API |
| 4 | `erp.get_invoice` | 查询发票详情 | MySQL `invoice` | 企业 ERP 系统 API |
| 5 | `erp.get_order_statistics` | 采购订单统计 | MySQL 聚合查询 | 企业 ERP 系统 API |

### 4.2 SRM MCP（6 个 Tool）

| # | Tool 名称 | 功能 | 数据来源（当前） |
|---|----------|------|----------------|
| 6 | `srm.query_supplier` | 供应商基本信息 | MySQL `supplier` |
| 7 | `srm.query_supplier_detail` | 供应商详细信息（含资质） | MySQL `supplier` + `supplier_qualification` |
| 8 | `srm.get_supplier_list` | 供应商分页列表 | MySQL `supplier` |
| 9 | `srm.query_quotations` | 供应商报价记录 | MySQL `supplier_quotation` |
| 10 | `srm.query_delivery_records` | 供应商交付记录 | MySQL `supplier_delivery_record` |
| 11 | `srm.query_quality_metrics` | 供应商质量指标 | MySQL `supplier_quality_metric` |

### 4.3 Inventory MCP（3 个 Tool）

| # | Tool 名称 | 功能 | 数据来源（当前） |
|---|----------|------|----------------|
| 12 | `inventory.query_stock` | 库存信息查询 | MySQL `stock` |
| 13 | `inventory.get_stock_alert` | 库存预警（低于安全库存） | MySQL `stock` WHERE 条件查询 |
| 14 | `inventory.query_stock_history` | 出入库历史 | MySQL `stock_transaction` |

### 4.4 Budget MCP（2 个 Tool）

| # | Tool 名称 | 功能 | 数据来源（当前） |
|---|----------|------|----------------|
| 15 | `budget.query_budget` | 预算信息查询 | MySQL `budget` |
| 16 | `budget.validate_budget` | 预算充足性校验 | MySQL `budget` (available >= amount) |

### 4.5 Supplier MCP（4 个 Tool）

| # | Tool 名称 | 功能 | 数据来源（当前） |
|---|----------|------|----------------|
| 17 | `supplier.evaluate_supplier` | 供应商综合评估（6 维度打分） | MySQL 多表汇总 + 算法计算 |
| 18 | `supplier.rank_suppliers` | 供应商排名 | 多表聚合排序 |
| 19 | `supplier.query_qualifications` | 供应商资质查询 | MySQL `supplier_qualification` |
| 20 | `supplier.query_after_service` | 售后服务记录 | 交付记录 + 质量指标间接评估 |

---

## 五、Prompt 模板文件（P0/P2）

### 5.1 已实现的 Prompt（P0 — 4 个 .txt）

| # | 文件 | 用途 | 变量 |
|---|------|------|------|
| 1 | `backend/prompt/intent_router.txt` | 意图路由分发 | 无 |
| 2 | `backend/prompt/requirement_clarify.txt` | 需求澄清 | `{user_input}`, `{purchase_history}`, `{inventory}`, `{budget}` |
| 3 | `backend/prompt/supplier_evaluate.txt` | 供应商评估 | `{user_input}`, `{supplier_data}` |
| 4 | `backend/prompt/three_way_match.txt` | 三单匹配 | `{user_input}`, `{po_data}`, `{receipt_data}`, `{invoice_data}` |

### 5.2 规划的 Jinja2 模板（P2 — 26 个 .j2）

| 分类 | 模板文件 | 用途 |
|------|---------|------|
| Main Graph | `main_graph/intent_router_system.j2` | 意图路由 System Prompt |
| | `main_graph/intent_router_user.j2` | 意图路由 User Prompt |
| Requirement Graph | `requirement_graph/context_analysis_system.j2` | 上下文分析 System |
| | `requirement_graph/requirement_clarify_system.j2` | 需求澄清 System |
| | `requirement_graph/requirement_clarify_user.j2` | 需求澄清 User |
| | `requirement_graph/result_summary_system.j2` | 结果汇总 System |
| | `requirement_graph/result_summary_user.j2` | 结果汇总 User |
| Supplier Graph | `supplier_graph/supplier_search_system.j2` | 供应商搜索 System |
| | `supplier_graph/supplier_evaluate_system.j2` | 供应商评估 System |
| | `supplier_graph/supplier_evaluate_user.j2` | 供应商评估 User |
| | `supplier_graph/supplier_compare_system.j2` | 供应商对比 System |
| | `supplier_graph/supplier_compare_user.j2` | 供应商对比 User |
| ThreeWayMatch Graph | `three_way_match_graph/document_parse_system.j2` | 文档解析 System |
| | `three_way_match_graph/field_extract_system.j2` | 字段提取 System |
| | `three_way_match_graph/field_extract_user.j2` | 字段提取 User |
| | `three_way_match_graph/match_compare_system.j2` | 匹配比对 System |
| | `three_way_match_graph/match_compare_user.j2` | 匹配比对 User |
| | `three_way_match_graph/discrepancy_report_system.j2` | 差异报告 System |
| | `three_way_match_graph/discrepancy_report_user.j2` | 差异报告 User |
| Common | `common/persona.j2` | 通用角色人设 |
| | `common/format_instruction.j2` | 通用输出格式指令 |
| | `common/safety_guard.j2` | 通用安全护栏 |

---

## 六、MinIO 文件存储项（P0/P2/P3）

| # | 存储项 | Bucket/路径 | 优先级 | 预计来源 |
|---|--------|------------|--------|---------|
| 1 | Bucket 创建 | `purchase-files` | P0 | 代码 `_ensure_bucket()` 自动创建 |
| 2 | 管理员凭证 | `minioadmin / minioadmin` | P0 | Docker Compose 环境变量 |
| 3 | Console 访问 | 端口 9001 | P0 | Docker Compose 端口映射 |
| 4 | 采购订单文件（三单匹配） | `purchase-files/po/` | P2 | 用户前端上传 |
| 5 | 入库单文件（三单匹配） | `purchase-files/receipt/` | P2 | 用户前端上传 |
| 6 | 发票文件（三单匹配） | `purchase-files/invoice/` | P2 | 用户前端上传 |
| 7 | 合同扫描件 | `purchase-files/contract/` | P2 | 用户前端上传 |
| 8 | 资质证书扫描件 | `purchase-files/qualification/` | P3 | 用户上传 / SRM 同步 |
| 9 | 三单匹配报告 PDF | `purchase-files/reports/` | P3 | 系统 `pdf_generator.py` 生成 |
| 10 | 知识文档 | `purchase-files/knowledge/` | P3（砍掉） | 人工上传（RAG 已砍） |

---

## 七、Redis 缓存项（P0/P1）

| # | 缓存 Key 模式 | 用途 | 优先级 | TTL |
|---|-------------|------|--------|-----|
| 1 | `mcp_cache:{server}:{tool}:{params_md5}` | MCP Tool 调用缓存 | P0 | 30-600s |
| 2 | JWT Token 黑名单 / Session | 用户登录状态 | P0 | Access 120min / Refresh 7天 |
| 3 | LangGraph Checkpoint | 对话流程检查点 | P0 | 运行时生命周期 |
| 4 | `user_permissions:{user_id}` | 用户权限缓存 | P1 | 300s |
| 5 | `supplier_score:{supplier_id}` | 供应商评分缓存 | P1 | 7 天 |
| 6 | 幂等 Key | 接口幂等性校验 | P1 | 300s |
| 7 | `tool:{tool_name}` / `user:{user_id}` | MCP 限流计数器 | P1 | 实时滑动窗口 |

---

## 八、外部数据缺口（P1/P2 — 当前未覆盖）

以下数据项在文档中标注为「需补充」，当前数据库和 MCP Tool 未覆盖：

| # | 缺口数据 | 所需操作 | 优先级 | 预计来源 |
|---|---------|---------|--------|---------|
| 1 | 物料主数据 | ERP MCP 新增 `erp.query_material` Tool | P0 | 企业物料编码体系 / 模拟数据 |
| 2 | 入库单 (receipt) | ERP MCP 新增 `erp.query_receipt` Tool | P0 | 三单匹配核心三单之一 |
| 3 | 验收规则 | ERP 或 Knowledge MCP 新增 Tool | P1 | 企业质量验收标准 |
| 4 | 工商信用数据 | 新增 ExternalDataService 适配器 | P1 | 企查查 / 天眼查 API |
| 5 | 市场行情数据 | 新增 ExternalDataService 适配器 | P2 | 行业价格指数 / 大宗商品 API |
| 6 | 组织架构数据 | 新增组织 MCP | P2 | 企业 HR 系统 |
| 7 | 汇率数据 | 新增 ExternalDataService | P2 | 中国外汇交易中心 / 第三方 API |
| 8 | 物料价格指数 | 新增 ExternalDataService | P2 | 行业数据平台 |
| 9 | 供应商风险数据 | 新增 ExternalDataService | P2 | 第三方征信平台 |
| 10 | 法律法规库 | 知识库对接（P1 已砍） | P3 | 企业内部知识库 |

---

## 九、准备路线图（建议顺序）

### 阶段 A：基础就绪（P0）

```
1. 启动 Docker 服务 → MySQL + Redis + MinIO
2. 配置 .env → 数据库连接 + LLM API Key + JWT Secret
3. 执行建表脚本 → 24 张表全部创建
4. 运行种子脚本 → 管理员 + 角色 + 权限（约 60 条记录）
5. 验证 Prompt 模板 → 4 个 .txt 文件确认可用
6. 启动后端 → 验证健康检查通过
```

### 阶段 B：核心业务就绪（P1）

```
7. 插入供应商种子数据（5-10 个供应商 + 关联表）
8. 插入采购订单种子数据（10-20 条订单 + 明细）
9. 插入合同种子数据（5-10 份）
10. 插入发票种子数据（5-10 张）
11. 插入库存种子数据（20-30 条 + 出入库记录）
12. 插入预算种子数据（5-8 个部门）
13. 补充物料主数据 + 入库单 ERP Tool
14. 验证全部 20 个 MCP Tool 可调用
```

### 阶段 C：体验完善（P2）

```
15. 实现 26 个 Jinja2 Prompt 模板
16. 系统配置表数据初始化
17. 外部数据适配器（工商信用/市场行情/汇率）
18. 前端接入联调
```

### 阶段 D：远期扩展（P3）

```
19. 知识文档准备（如后期恢复 RAG 功能）
20. 接入企业真实 ERP/SRM/WMS/财务系统
21. 数据质量监控与治理
```

---

## 附录：相关文档索引

| 文档 | 路径 |
|------|------|
| 项目总览 | `docs/project_prompt.md` |
| 数据库架构 | `docs/phase-01/05_DATABASE_ARCHITECTURE.md` |
| 认证模块 | `docs/phase-02/01_AUTH_MODULE.md` |
| MCP 架构 | `docs/phase-04/01_MCP_ARCHITECTURE.md` |
| ERP MCP | `docs/phase-04/02_ERP_MCP.md` |
| SRM MCP | `docs/phase-04/03_SRM_MCP.md` |
| Inventory MCP | `docs/phase-04/04_INVENTORY_MCP.md` |
| Budget MCP | `docs/phase-04/05_BUDGET_MCP.md` |
| Supplier MCP | `docs/phase-04/06_SUPPLIER_MCP.md` |
| 数据评估 | `docs/phase-05/00_DATA_ASSESSMENT.md` |
| 范围精简 | `docs/phase-05/01_SCOPE_SIMPLIFICATION.md` |
| Docker Compose | `docs/phase-07/02_DOCKER_COMPOSE.md` |
| Prompt 规范 | `docs/phase-08/02_PROMPT_SPECIFICATION.md` |
