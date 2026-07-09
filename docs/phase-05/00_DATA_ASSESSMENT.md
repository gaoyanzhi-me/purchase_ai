# 00 DATA ASSESSMENT — 项目数据全景评估与来源规划

> **文档版本:** v1.0
>
> **所属阶段:** Phase 05 — RAG (前置规划文档)
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01-04 全部文档

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增本文档定义的数据域分类。
严禁修改各业务场景的数据依赖关系。
严禁在后续设计中遗漏本文档列出的必需数据表。
```

---

## 1. 文档目标

基于 PurchaseProject 的四大业务场景（供应商综合评估、采购需求澄清、三单匹配、智能问答），系统评估：

- 项目全生命周期所需的**全部数据**
- 每类数据的**来源、格式、更新频率**
- 获取/处理每类数据所需的**工具与组件**
- 数据之间的**依赖关系**与**流转路径**

---

## 2. 数据全景图

按数据域将全部数据划分为 **7 大域、29 类数据**：

```
┌──────────────────────────────────────────────────────────────────────┐
│                       PurchaseProject 数据全景图                       │
├────────────┬────────────┬────────────┬────────────┬──────────────────┤
│  主数据域   │  交易数据域 │  评估数据域 │  知识数据域 │  系统数据域       │
├────────────┼────────────┼────────────┼────────────┼──────────────────┤
│ 供应商主数据 │ 采购订单    │ 供应商评分  │ 采购政策    │ 用户/角色/权限    │
│ 物料主数据   │ 采购合同    │ 交付记录    │ 法律法规    │ 登录日志         │
│ 仓库主数据   │ 发票数据    │ 质量指标    │ 操作手册    │ 系统配置         │
│ 组织主数据   │ 入库单      │ 售后服务    │ 合同模板    │ 会话记录         │
│ 用户主数据   │ 出库记录    │ 风险事件    │ FAQ       │ Checkpoint      │
│            │ 预算数据    │ 资质证书    │ 验收规则    │ 审计日志         │
│            │ 需求单      │            │ 行业标准    │                  │
├────────────┼────────────┼────────────┼────────────┼──────────────────┤
│  外部数据域 │  文件数据域 │            │            │                  │
├────────────┼────────────┤            │            │                  │
│ 市场行情    │ 合同文件    │            │            │                  │
│ 工商信息    │ 发票文件    │            │            │                  │
│ 汇率数据    │ 资质扫描件  │            │            │                  │
│ 行业对标    │ 验收报告    │            │            │                  │
└────────────┴────────────┴────────────┴────────────┴──────────────────┘
```

### 2.1 数据域详细说明

| 序号 | 数据域 | 说明 | 存储位置 | 更新频率 |
|------|--------|------|---------|---------|
| D1 | **主数据域** | 企业的核心基础数据，跨业务共享 | MySQL | 日/周级 |
| D2 | **交易数据域** | 采购业务流程产生的单据数据 | MySQL + MinIO | 实时/日级 |
| D3 | **评估数据域** | 供应商表现的多维度评价数据 | MySQL + Redis | 月/季级 |
| D4 | **知识数据域** | 采购领域的非结构化知识与规则 | MinIO + Milvus | 不定期 |
| D5 | **系统数据域** | 平台自身运行所需的元数据 | MySQL + Redis | 实时 |
| D6 | **外部数据域** | 来自第三方系统的外部数据 | 外部 API 调用 | 日/实时 |
| D7 | **文件数据域** | 以文件形式存在的原始文档 | MinIO | 按需上传 |

---

## 3. 四大业务场景 × 数据需求矩阵

### 3.1 供应商综合评估 — 数据需求

```
用户输入: 采购品类 / 物料名称 / 预算范围
          │
          ▼
    ┌─────────────────────────────────────────────────────┐
    │              Supplier Graph — ContextPrepare        │
    ├─────────────────────────────────────────────────────┤
    │  数据需求                    │  数据来源             │
    ├──────────────────────────────┼───────────────────────┤
    │  供应商基本信息               │  supplier 表 (MySQL)  │
    │  供应商资质证书               │  supplier_cert 表 +   │
    │                              │  MinIO 扫描件         │
    │  历史报价记录                 │  quotation 表 (MySQL) │
    │  历史交付记录(准时率)          │  delivery_record 表   │
    │  历史质量指标(合格率/退货率)    │  quality_metric 表    │
    │  售后服务记录(响应/解决时间)    │  after_sale_record 表  │
    │  合同履行历史(是否违约/延期)    │  contract 表 (MySQL)  │
    │  工商信用信息(可选)            │  外部 API (企查查等)   │
    └─────────────────────────────────────────────────────┘
          │
          ▼
    ┌─────────────────────────────────────────────────────┐
    │              Supplier Graph — Reasoning             │
    ├─────────────────────────────────────────────────────┤
    │  评分维度       │ 权重  │ 所需数据字段               │
    ├─────────────────┼───────┼───────────────────────────┤
    │  价格竞争力       │ 25%  │ 报价单价、历史成交价、市场均价│
    │  交付能力         │ 20%  │ 准时交付率、平均交期、产能   │
    │  质量水平         │ 20%  │ 合格率、退货率、质量认证     │
    │  售后服务         │ 15%  │ 响应时间、解决率、满意度     │
    │  企业资质         │ 10%  │ 注册资本、ISO认证、专利     │
    │  历史合作         │ 10%  │ 合作年限、履约率、违约记录   │
    └─────────────────┴───────┴───────────────────────────┘
```

### 3.2 采购需求澄清 — 数据需求

```
用户输入: 模糊/不完整的采购需求描述
          │
          ▼
    ┌─────────────────────────────────────────────────────┐
    │           Requirement Graph — ContextPrepare        │
    ├─────────────────────────────────────────────────────┤
    │  数据需求                    │  数据来源             │
    ├──────────────────────────────┼───────────────────────┤
    │  历史同类采购记录             │  purchase_order 表     │
    │  当前库存水平                 │  inventory_stock 表    │
    │  年度/季度预算余额             │  budget 表 (MySQL)    │
    │  已审批未执行预算              │  budget 表 (MySQL)    │
    │  物料目录/编码体系             │  material 表 (MySQL)  │
    │  验收规则/质量标准             │  acceptance_rule 表   │
    │  供应商目录(可选品类供应商)     │  supplier 表 (MySQL)  │
    │  采购政策(金额/品类审批规则)    │  知识库 (Milvus RAG)  │
    └─────────────────────────────────────────────────────┘
          │
          ▼
    ┌─────────────────────────────────────────────────────┐
    │            Requirement Graph — Reasoning            │
    ├─────────────────────────────────────────────────────┤
    │  澄清维度       │ 判断逻辑                           │
    ├─────────────────┼────────────────────────────────────┤
    │  品类/规格       │ 物料编码是否存在？规格是否完整？     │
    │  数量           │ 是否超出库存+预算可覆盖？            │
    │  交期           │ 是否合理？是否与已有订单冲突？        │
    │  预算           │ 是否在剩余预算范围内？               │
    │  供应商         │ 是否有历史合作供应商？               │
    │  验收标准        │ 是否明确？是否符合公司规则？          │
    └─────────────────┴────────────────────────────────────┘
```

### 3.3 三单匹配 — 数据需求

```
用户输入: 合同号 + 订单号 + 发票号（或上传三份文件）
          │
          ▼
    ┌─────────────────────────────────────────────────────┐
    │           Three-Way Match Graph — DataPrepare       │
    ├─────────────────────────────────────────────────────┤
    │  数据需求                    │  数据来源             │
    ├──────────────────────────────┼───────────────────────┤
    │  采购订单(PO)                 │  purchase_order 表     │
    │  ├─ 订单号/供应商/物料/数量    │  + OCR 解析文件        │
    │  ├─ 单价/总金额/交期/付款条件  │                       │
    │  └─ 审批状态/签订日期          │                       │
    │                              │                       │
    │  入库单(Receipt)              │  receipt 表 (MySQL)   │
    │  ├─ 入库单号/关联订单号       │  + OCR 解析文件        │
    │  ├─ 物料/实收数量/仓库         │                       │
    │  └─ 入库日期/质检结果          │                       │
    │                              │                       │
    │  发票(Invoice)                │  invoice 表 (MySQL)   │
    │  ├─ 发票号/关联订单号         │  + OCR 解析文件        │
    │  ├─ 供应商/物料/数量/金额      │                       │
    │  └─ 税率/开票日期/发票类型     │                       │
    └─────────────────────────────────────────────────────┘
          │
          ▼
    ┌─────────────────────────────────────────────────────┐
    │            Three-Way Match Graph — MatchCompare     │
    ├─────────────────────────────────────────────────────┤
    │  匹配维度        │ 容差         │ 差异级别            │
    ├──────────────────┼──────────────┼────────────────────┤
    │  数量匹配         │ ±5%         │ >10%: Critical     │
    │  金额匹配         │ ±1%         │ >3%: Critical      │
    │  物料匹配         │ 精确匹配     │ 不匹配: Critical    │
    │  日期逻辑         │ 发票≥入库≥订单│ 颠倒: Critical      │
    └──────────────────┴──────────────┴────────────────────┘
```

### 3.4 智能问答 — 数据需求

```
用户输入: 采购相关问题
          │
          ▼
    ┌─────────────────────────────────────────────────────┐
    │              Purchase QA Graph — RAG Pipeline       │
    ├─────────────────────────────────────────────────────┤
    │  数据需求                    │  数据来源              │
    ├──────────────────────────────┼───────────────────────┤
    │  采购管理制度/政策文件         │  MinIO → MinerU →     │
    │                              │  Milvus (知识库)      │
    │  招投标法律法规               │  同上                 │
    │  供应商管理规范               │  同上                 │
    │  合同模板/范本                 │  同上                 │
    │  采购操作手册/SOP             │  同上                 │
    │  历史问题FAQ                  │  同上                 │
    │  历史采购案例                 │  purchase_order 表     │
    │  验收标准文档                 │  MinIO → Milvus       │
    │  行业标准/政策法规             │  外部抓取 → Milvus    │
    └─────────────────────────────────────────────────────┘
```

---

## 4. 数据结构化定义

### 4.1 主数据域 (D1)

#### 4.1.1 供应商主数据 — `supplier`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 供应商ID | 系统生成 |
| supplier_code | VARCHAR(64) | 供应商编码 | SRM 系统 |
| supplier_name | VARCHAR(256) | 供应商全称 | SRM 系统 |
| short_name | VARCHAR(128) | 简称 | SRM 系统 |
| credit_code | VARCHAR(32) | 统一社会信用代码 | 工商数据 |
| legal_person | VARCHAR(64) | 法定代表人 | 工商数据 |
| registered_capital | DECIMAL(18,2) | 注册资本(万元) | 工商数据 |
| established_date | DATE | 成立日期 | 工商数据 |
| business_scope | TEXT | 经营范围 | 工商数据 |
| supplier_type | VARCHAR(32) | 类型(生产/贸易/服务) | SRM 系统 |
| supplier_status | VARCHAR(32) | 状态(正常/冻结/黑名单) | SRM 系统 |
| contact_name | VARCHAR(64) | 联系人 | SRM 系统 |
| contact_phone | VARCHAR(32) | 联系电话 | SRM 系统 |
| contact_email | VARCHAR(128) | 联系邮箱 | SRM 系统 |
| address | TEXT | 注册地址 | 工商数据 |
| tenant_id | BIGINT | 租户ID | 系统 |
| created_at | DATETIME | 创建时间 | 系统 |
| updated_at | DATETIME | 更新时间 | 系统 |

**数据来源工具:** `srm.query_supplier` MCP Tool

---

#### 4.1.2 供应商资质证书 — `supplier_cert`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 证书ID | 系统生成 |
| supplier_id | BIGINT FK | 供应商ID | supplier 表 |
| cert_type | VARCHAR(64) | 证书类型(ISO9001/3C/专利等) | SRM 系统 |
| cert_number | VARCHAR(128) | 证书编号 | SRM 系统 |
| issuing_authority | VARCHAR(256) | 发证机构 | SRM 系统 |
| issue_date | DATE | 发证日期 | SRM 系统 |
| expire_date | DATE | 有效期至 | SRM 系统 |
| cert_file_url | VARCHAR(512) | 证书扫描件 MinIO URL | MinIO |
| cert_status | VARCHAR(32) | 状态(有效/过期/吊销) | 系统计算 |

**数据来源工具:** `srm.query_supplier_cert` MCP Tool; MinIO 存储

---

#### 4.1.3 物料主数据 — `material`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 物料ID | 系统生成 |
| item_code | VARCHAR(64) | 物料编码 | ERP 系统 |
| item_name | VARCHAR(256) | 物料名称 | ERP 系统 |
| item_category | VARCHAR(64) | 物料类别 | ERP 系统 |
| spec | TEXT | 规格型号 | ERP 系统 |
| unit | VARCHAR(32) | 单位 | ERP 系统 |
| unit_price_ref | DECIMAL(18,4) | 参考单价 | 历史交易 |
| procurement_type | VARCHAR(32) | 采购方式(招标/询价/单一来源) | 系统配置 |
| is_key_material | TINYINT | 是否关键物料 | 业务规则 |
| tenant_id | BIGINT | 租户ID | 系统 |

**数据来源工具:** `erp.query_material` MCP Tool (如不存在需扩展)

---

#### 4.1.4 仓库主数据 — `warehouse`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 仓库ID | 系统生成 |
| warehouse_code | VARCHAR(64) | 仓库编码 | WMS/ERP |
| warehouse_name | VARCHAR(128) | 仓库名称 | WMS/ERP |
| warehouse_type | VARCHAR(32) | 类型(原料/成品/备件) | WMS/ERP |
| location | VARCHAR(256) | 仓库地址 | WMS/ERP |
| manager_name | VARCHAR(64) | 负责人 | WMS/ERP |
| status | VARCHAR(32) | 状态(启用/停用) | WMS/ERP |

**数据来源工具:** `inventory.get_warehouse_list` MCP Tool (已规划)

---

### 4.2 交易数据域 (D2)

#### 4.2.1 采购订单 — `purchase_order`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 订单ID | ERP 系统 |
| po_number | VARCHAR(64) UNIQUE | 订单号 | ERP 系统 |
| contract_id | BIGINT FK | 关联合同ID | contract 表 |
| supplier_id | BIGINT FK | 供应商ID | supplier 表 |
| material_id | BIGINT FK | 物料ID | material 表 |
| quantity | DECIMAL(18,4) | 采购数量 | 需求单 |
| unit_price | DECIMAL(18,4) | 单价 | 报价 |
| total_amount | DECIMAL(18,2) | 总金额 | 计算字段 |
| currency | VARCHAR(8) | 币种 | ERP 系统 |
| delivery_date | DATE | 要求交期 | 需求单 |
| payment_terms | VARCHAR(128) | 付款条件 | 合同 |
| order_status | VARCHAR(32) | 状态 | ERP 系统 |
| approved_by | BIGINT | 审批人 | ERP 系统 |
| approved_at | DATETIME | 审批时间 | ERP 系统 |
| created_at | DATETIME | 创建时间 | ERP 系统 |

**数据来源工具:** `erp.query_purchase_order` MCP Tool (已规划)

---

#### 4.2.2 采购合同 — `contract`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 合同ID | 系统 |
| contract_number | VARCHAR(64) UNIQUE | 合同号 | ERP 系统 |
| contract_type | VARCHAR(32) | 类型(框架/单笔/长期) | ERP 系统 |
| supplier_id | BIGINT FK | 供应商ID | supplier 表 |
| total_amount | DECIMAL(18,2) | 合同总金额 | 合同文件 |
| signed_date | DATE | 签订日期 | 合同文件 |
| effective_date | DATE | 生效日期 | 合同文件 |
| expire_date | DATE | 到期日期 | 合同文件 |
| payment_terms | TEXT | 付款条款 | 合同文件 |
| delivery_terms | TEXT | 交付条款 | 合同文件 |
| contract_status | VARCHAR(32) | 状态 | ERP 系统 |
| contract_file_url | VARCHAR(512) | 合同文件 MinIO URL | MinIO |
| contract_content | LONGTEXT | OCR 解析后的合同文本 | MinerU OCR |

**数据来源工具:** `erp.query_contract` MCP Tool (已规划); MinerU OCR → 非结构化文件

---

#### 4.2.3 发票数据 — `invoice`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 发票ID | 系统 |
| invoice_number | VARCHAR(64) UNIQUE | 发票号 | ERP 系统 |
| po_id | BIGINT FK | 关联订单ID | purchase_order 表 |
| supplier_id | BIGINT FK | 供应商ID | supplier 表 |
| invoice_type | VARCHAR(32) | 类型(增值税专票/普票) | 发票文件 |
| invoice_amount | DECIMAL(18,2) | 发票金额 | 发票文件 |
| tax_amount | DECIMAL(18,2) | 税额 | 发票文件 |
| total_amount | DECIMAL(18,2) | 价税合计 | 发票文件 |
| invoice_date | DATE | 开票日期 | 发票文件 |
| invoice_status | VARCHAR(32) | 状态 | ERP 系统 |
| invoice_file_url | VARCHAR(512) | 发票文件 MinIO URL | MinIO |
| ocr_content | LONGTEXT | OCR 解析后的发票文本 | MinerU OCR |

**数据来源工具:** `erp.query_invoice` MCP Tool (已规划); MinerU OCR

---

#### 4.2.4 入库单 — `receipt`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 入库单ID | 系统 |
| receipt_number | VARCHAR(64) UNIQUE | 入库单号 | WMS/ERP |
| po_id | BIGINT FK | 关联订单ID | purchase_order 表 |
| material_id | BIGINT FK | 物料ID | material 表 |
| received_quantity | DECIMAL(18,4) | 实收数量 | WMS/ERP |
| warehouse_id | BIGINT FK | 仓库ID | warehouse 表 |
| receipt_date | DATE | 入库日期 | WMS/ERP |
| quality_check_result | VARCHAR(32) | 质检结果(合格/不合格/让步) | WMS |
| receipt_file_url | VARCHAR(512) | 入库单文件 MinIO URL | MinIO |

**数据来源工具:** `inventory.query_stock_history` MCP Tool (已规划); 需补充 `erp.query_receipt`

---

#### 4.2.5 预算数据 — `budget`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 预算ID | 系统 |
| budget_year | INT | 预算年度 | 财务系统 |
| budget_period | VARCHAR(16) | 预算周期(年度/季度/月度) | 财务系统 |
| budget_category | VARCHAR(64) | 预算类别(物料/设备/服务) | 财务系统 |
| dept_id | BIGINT | 部门ID | 组织数据 |
| total_budget | DECIMAL(18,2) | 总预算 | 财务系统 |
| used_budget | DECIMAL(18,2) | 已使用 | 财务系统 |
| frozen_budget | DECIMAL(18,2) | 已冻结(审批中) | 财务系统 |
| available_budget | DECIMAL(18,2) | 可用预算(=总-已用-冻结) | 计算字段 |
| budget_status | VARCHAR(32) | 状态 | 财务系统 |

**数据来源工具:** `budget.query_budget` MCP Tool (已规划); `budget.validate_budget` MCP Tool (已规划)

---

### 4.3 评估数据域 (D3)

#### 4.3.1 供应商评分 — `supplier_score`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 评分ID | supplier MCP 生成 |
| supplier_id | BIGINT FK | 供应商ID | supplier 表 |
| score_period | VARCHAR(16) | 评分周期(月度/季度/年度) | 系统 |
| price_score | DECIMAL(5,2) | 价格评分(满分25) | 算法计算 |
| delivery_score | DECIMAL(5,2) | 交付评分(满分20) | 算法计算 |
| quality_score | DECIMAL(5,2) | 质量评分(满分20) | 算法计算 |
| service_score | DECIMAL(5,2) | 服务评分(满分15) | 算法计算 |
| qualification_score | DECIMAL(5,2) | 资质评分(满分10) | 算法计算 |
| history_score | DECIMAL(5,2) | 历史评分(满分10) | 算法计算 |
| total_score | DECIMAL(5,2) | 综合评分(满分100) | 加权求和 |

**数据来源工具:** `supplier.evaluate_supplier` MCP Tool (已规划); Redis 缓存评分结果 (TTL: 7天)

---

#### 4.3.2 交付记录 — `delivery_record`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 记录ID | ERP/SRM |
| po_id | BIGINT FK | 关联订单ID | purchase_order 表 |
| supplier_id | BIGINT FK | 供应商ID | supplier 表 |
| planned_date | DATE | 计划交期 | PO |
| actual_date | DATE | 实际交期 | 入库单 |
| delay_days | INT | 延期天数(=实际-计划) | 计算字段 |
| is_on_time | TINYINT | 是否准时 | 计算字段 |

---

#### 4.3.3 质量指标 — `quality_metric`

| 字段 | 类型 | 说明 | 数据来源 |
|------|------|------|---------|
| id | BIGINT PK | 指标ID | QMS/ERP |
| supplier_id | BIGINT FK | 供应商ID | supplier 表 |
| total_received | DECIMAL(18,4) | 总收货数 | 入库单汇总 |
| qualified_count | DECIMAL(18,4) | 合格数 | 质检汇总 |
| defect_count | DECIMAL(18,4) | 不合格数 | 质检汇总 |
| qualification_rate | DECIMAL(5,2) | 合格率(%) | 计算字段 |
| return_count | INT | 退货次数 | 退库汇总 |

---

### 4.4 知识数据域 (D4)

#### 4.4.1 知识文档

| 数据类型 | 内容说明 | 存储方式 | 处理管线 |
|---------|---------|---------|---------|
| 采购管理制度 | 公司采购管理办法、审批权限等 | MinIO 源文件 | MinerU → Chunk → BGE-M3 → Milvus |
| 招投标法规 | 招标投标法、政府采购法等 | MinIO 源文件 | 同上 |
| 供应商管理规范 | 准入/评估/淘汰标准 | MinIO 源文件 | 同上 |
| 合同模板 | 框架合同、保密协议等 | MinIO 源文件 | 同上 |
| 操作SOP | 采购流程操作手册 | MinIO 源文件 | 同上 |
| FAQ 知识库 | 历史问答对 | MySQL + Milvus | 结构化 + 向量化 |
| 验收标准 | 各类物料的验收规则 | MySQL + Milvus | 同上 |
| 行业标准 | ISO、GB 等标准文件 | MinIO 源文件 | MinerU → Milvus |

**数据来源工具:** `knowledge.rag_search` MCP Tool (已规划); `ocr.parse_document` MCP Tool (已规划)

---

### 4.5 外部数据域 (D6)

#### 4.5.1 外部数据需求

| 数据类型 | 用途 | 来源 | 获取方式 | 优先级 |
|---------|------|------|---------|--------|
| 工商信用信息 | 供应商资质核验 | 企查查/天眼查 | REST API | P1 |
| 市场行情价格 | 物料价格基准 | 行业数据平台 | REST API | P2 |
| 汇率数据 | 跨境采购换算 | 外汇管理局/银行 | REST API | P2 |
| 行业对标数据 | 供应商绩效参照 | 采购协会/咨询 | 离线导入 | P3 |
| 法律法规更新 | 合规审查 | 政府网站 | 定期爬取 | P2 |

**获取工具:** 需新增 `ExternalDataService` 模块（非 MCP，属于 Infrastructure Layer 的外部适配器）

---

## 5. 数据来源与获取工具总矩阵

### 5.1 已规划的 MCP Tool → 数据覆盖

| MCP Server | Tool | 获取的数据 | 数据表/存储 |
|------------|------|-----------|-----------|
| **erp** | `query_purchase_order` | 采购订单详情 | purchase_order |
| **erp** | `query_purchase_history` | 历史采购记录 | purchase_order |
| **erp** | `query_contract` | 合同详情 | contract |
| **erp** | `query_invoice` | 发票详情 | invoice |
| **erp** | `get_order_statistics` | 采购统计 | 聚合查询 |
| **srm** | `query_supplier` | 供应商基本信息 | supplier |
| **srm** | `query_supplier_detail` | 供应商详细信息 | supplier + cert + score |
| **srm** | `get_supplier_list` | 供应商列表 | supplier |
| **srm** | *(需补充)* | 供应商资质证书 | supplier_cert |
| **inventory** | `query_stock` | 库存信息 | inventory_stock |
| **inventory** | `get_stock_alert` | 库存预警 | inventory_stock |
| **inventory** | `query_stock_history` | 出入库历史 | inventory_transaction |
| **inventory** | `get_warehouse_list` | 仓库列表 | warehouse |
| **budget** | `query_budget` | 预算信息 | budget |
| **budget** | `validate_budget` | 预算校验 | budget |
| **supplier** | `evaluate_supplier` | 供应商评分 | supplier_score (MySQL + Redis) |
| **knowledge** | `rag_search` | 知识库检索 | Milvus |
| **ocr** | `parse_document` | 文档 OCR 解析 | MinerU → Milvus/文本 |

### 5.2 数据覆盖缺口分析

以下数据在当前 7 个 MCP Server 的 Tool 定义中**未明确覆盖**，需要补充：

| 缺口数据 | 所需操作 | 优先级 |
|---------|---------|--------|
| **物料主数据 (material)** | 在 ERP MCP 中增加 `erp.query_material` Tool | 🔴 P0 |
| **入库单 (receipt)** | 在 ERP MCP 中增加 `erp.query_receipt` Tool | 🔴 P0 |
| **验收规则 (acceptance_rule)** | 在 ERP MCP 或 Knowledge MCP 中新增 Tool | 🟡 P1 |
| **交付记录 (delivery_record)** | 在 SRM MCP 或 ERP MCP 中新增 Tool | 🟡 P1 |
| **质量指标 (quality_metric)** | 在 SRM MCP 中增加 `srm.query_quality_metric` Tool | 🟡 P1 |
| **售后服务记录** | 在 SRM MCP 中增加 `srm.query_after_sale` Tool | 🟢 P2 |
| **供应商资质证书** | 在 SRM MCP 中增加 `srm.query_supplier_cert` Tool | 🟢 P2 |
| **报价历史 (quotation)** | 在 SRM MCP 中增加 `srm.query_quotation` Tool | 🟡 P1 |
| **工商信用数据** | 新增 ExternalDataService 适配器 | 🟡 P1 |
| **市场行情数据** | 新增 ExternalDataService 适配器 | 🟢 P2 |

---

## 6. 工具链全景

### 6.1 数据获取工具架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                         数据获取工具全景                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────── 结构化数据获取层 (MCP Layer) ──────────────────┐  │
│  │                                                               │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │  │
│  │  │ ERP MCP  │ │ SRM MCP  │ │Inventory │ │ Budget   │        │  │
│  │  │  (5 Tools)│ │ (4 Tools)│ │  MCP     │ │  MCP     │        │  │
│  │  │          │ │          │ │ (4 Tools)│ │ (2 Tools)│        │  │
│  │  │ + 2 补充 │ │ + 4 补充 │ │          │ │          │        │  │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘        │  │
│  │       │            │            │            │               │  │
│  │       └────────────┴────────────┴────────────┘               │  │
│  │                         │                                    │  │
│  │                    MCP Gateway                               │  │
│  └─────────────────────────┼────────────────────────────────────┘  │
│                            │                                       │
│  ┌─────────────── 非结构化数据处理层 ───────────────────────────┐  │
│  │                                                               │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │  │
│  │  │  OCR MCP     │  │ Knowledge    │  │ Supplier     │        │  │
│  │  │  (1 Tool)    │  │  MCP         │  │  MCP         │        │  │
│  │  │              │  │  (1 Tool)    │  │  (1 Tool)    │        │  │
│  │  │ MinerU       │  │ BGE-M3       │  │ MySQL+Redis  │        │  │
│  │  │ 文档解析      │  │ RAG 检索     │  │ 评分计算      │        │  │
│  │  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘        │  │
│  │         └─────────────────┴─────────────────┘                 │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                            │                                       │
│  ┌─────────────── 外部数据接入层 ────────────────────────────────┐  │
│  │  ┌──────────────────────────────────────────────────────┐    │  │
│  │  │         ExternalDataService (新增)                    │    │  │
│  │  │  ├─ 企查查/天眼查 API → 工商信息                      │    │  │
│  │  │  ├─ 行业数据平台 → 市场行情                           │    │  │
│  │  │  └─ 外汇/政府网站 → 汇率/法规                          │    │  │
│  │  └──────────────────────────────────────────────────────┘    │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                            │                                       │
│  ┌─────────────── 存储层 ───────────────────────────────────────┐  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │  │
│  │  │  MySQL   │ │  Redis   │ │  Milvus  │ │  MinIO   │        │  │
│  │  │ 业务数据  │ │ 缓存     │ │ 向量存储  │ │ 文件存储  │        │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘        │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 6.2 工具清单汇总

| 序号 | 工具名称 | 类型 | 获取数据 | 状态 | 依赖 |
|------|---------|------|---------|------|------|
| 1 | `erp.query_purchase_order` | MCP Tool | 采购订单 | ✅已规划 | MySQL |
| 2 | `erp.query_purchase_history` | MCP Tool | 历史采购 | ✅已规划 | MySQL |
| 3 | `erp.query_contract` | MCP Tool | 合同数据 | ✅已规划 | MySQL |
| 4 | `erp.query_invoice` | MCP Tool | 发票数据 | ✅已规划 | MySQL |
| 5 | `erp.get_order_statistics` | MCP Tool | 订单统计 | ✅已规划 | MySQL |
| 6 | `erp.query_material` | MCP Tool | 物料主数据 | 🔴待补充 | MySQL |
| 7 | `erp.query_receipt` | MCP Tool | 入库单 | 🔴待补充 | MySQL |
| 8 | `srm.query_supplier` | MCP Tool | 供应商基本信息 | ✅已规划 | MySQL |
| 9 | `srm.query_supplier_detail` | MCP Tool | 供应商详情 | ✅已规划 | MySQL |
| 10 | `srm.get_supplier_list` | MCP Tool | 供应商列表 | ✅已规划 | MySQL |
| 11 | `srm.query_supplier_cert` | MCP Tool | 资质证书 | 🟢待补充 | MySQL+MinIO |
| 12 | `srm.query_quality_metric` | MCP Tool | 质量指标 | 🟡待补充 | MySQL |
| 13 | `srm.query_delivery_record` | MCP Tool | 交付记录 | 🟡待补充 | MySQL |
| 14 | `srm.query_after_sale` | MCP Tool | 售后记录 | 🟢待补充 | MySQL |
| 15 | `srm.query_quotation` | MCP Tool | 报价历史 | 🟡待补充 | MySQL |
| 16 | `inventory.query_stock` | MCP Tool | 库存信息 | ✅已规划 | MySQL |
| 17 | `inventory.get_stock_alert` | MCP Tool | 库存预警 | ✅已规划 | MySQL |
| 18 | `inventory.query_stock_history` | MCP Tool | 出入库历史 | ✅已规划 | MySQL |
| 19 | `inventory.get_warehouse_list` | MCP Tool | 仓库列表 | ✅已规划 | MySQL |
| 20 | `budget.query_budget` | MCP Tool | 预算信息 | ✅已规划 | MySQL |
| 21 | `budget.validate_budget` | MCP Tool | 预算校验 | ✅已规划 | MySQL |
| 22 | `supplier.evaluate_supplier` | MCP Tool | 供应商评分 | ✅已规划 | MySQL+Redis |
| 23 | `knowledge.rag_search` | MCP Tool | 知识库检索 | ✅已规划 | Milvus |
| 24 | `ocr.parse_document` | MCP Tool | 文档OCR解析 | ✅已规划 | MinerU+MinIO |
| 25 | ExternalDataService | Service | 工商/行情/汇率 | 🟡待新建 | 外部API |
| 26 | MilvusUtil | Python Util | 向量写入/检索 | ✅已实现 | Milvus SDK |
| 27 | BGE-M3 Embedding | 本地模型 | 文本向量化 | ✅已实现 | FlagEmbedding |
| 28 | BGE Reranker | 本地模型 | 检索精排 | ✅已实现 | FlagEmbedding |
| 29 | MinerU OCR | 本地工具 | PDF/DOCX 解析 | 待集成 | MinerU SDK |
| 30 | MinIO Client | Python Util | 文件存储/读取 | ✅已实现 | MinIO SDK |

---

## 7. 数据流转全链路

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           数据流转全链路                                  │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  [外部系统]                    [MCP Gateway]              [Graph Layer]  │
│                                                                         │
│  ┌──────────┐                  ┌──────────┐              ┌────────────┐ │
│  │ ERP 系统  │──采购订单/合同/发票→│ ERP MCP  │──────────────→│Contract    │ │
│  │          │                  │          │              │  Graph     │ │
│  │          │←─── 查询回调 ────│          │              │(三单匹配)   │ │
│  └──────────┘                  └──────────┘              └────────────┘ │
│                                                                         │
│  ┌──────────┐                  ┌──────────┐              ┌────────────┐ │
│  │ SRM 系统  │──供应商/评分/资质→│ SRM MCP  │──────────────→│Supplier    │ │
│  │          │                  │          │              │  Graph     │ │
│  └──────────┘                  └──────────┘              └────────────┘ │
│                                                                         │
│  ┌──────────┐                  ┌──────────┐              ┌────────────┐ │
│  │ WMS/ERP  │──库存/出入库/仓库→│Inventory │──────────────→│Requirement │ │
│  │          │                  │   MCP    │              │  Graph     │ │
│  └──────────┘                  └──────────┘              └────────────┘ │
│                                                                         │
│  ┌──────────┐                  ┌──────────┐              ┌────────────┐ │
│  │ 财务系统  │──── 预算/资金 ──→│ Budget   │──────────────→│Requirement │ │
│  │          │                  │   MCP    │              │  Graph     │ │
│  └──────────┘                  └──────────┘              └────────────┘ │
│                                                                         │
│  ┌──────────┐  上传    ┌──────┐  ┌──────────┐  ┌──────┐  ┌───────────┐ │
│  │ 用户前端  │─────────→│MinIO │→│  OCR MCP │→│Milvus│→ │Purchase QA│ │
│  │          │  文件    │      │  │ (MinerU) │  │向量库│  │   Graph   │ │
│  └──────────┘          └──────┘  └──────────┘  └──────┘  └───────────┘ │
│                                                                         │
│  ┌──────────┐                                         ┌───────────────┐ │
│  │ 企查查/   │──工商/信用──→ ExternalDataService ──────→│Supplier Graph│ │
│  │ 天眼查    │                                         │              │ │
│  └──────────┘                                         └───────────────┘ │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 8. 数据质量与治理要求

### 8.1 关键数据质量规则

| 数据类 | 质量要求 | 校验方式 |
|--------|---------|---------|
| 统一社会信用代码 | 18位格式校验 | Pydantic Field Validator |
| 金额字段 | 精度 DECIMAL(18,4)，非负 | 数据库约束 + 应用层校验 |
| 日期逻辑 | 发票日期 ≥ 入库日期 ≥ 订单日期 | 三单匹配规则引擎 |
| 物料编码 | 唯一性、与 ERP 同步 | UNIQUE 约束 + 定时同步 |
| 供应商评分 | 范围 0-100，6维度求和=100 | 算法层强制约束 |
| 库存数量 | 负数预警 | 计算字段 + 触发器 |

### 8.2 数据同步策略

| 数据来源 | 同步方式 | 频率 | 延迟容忍 |
|---------|---------|------|---------|
| ERP 采购订单 | 定时全量 + 增量 | 每30分钟 | 30分钟 |
| ERP 合同/发票 | 事件驱动(Webhook) | 实时 | 5秒 |
| SRM 供应商 | 定时全量 | 每日 | 24小时 |
| WMS 库存 | 定时全量 + 实时推送 | 每5分钟 | 5分钟 |
| 预算数据 | 定时全量 | 每日 | 24小时 |
| 知识文档 | 手动上传触发 | 按需 | 即时 |
| 外部工商数据 | API 按需调用 | 调用时 | 实时 |

---

## 9. 实施优先级建议

```
Phase 05 (RAG):
  ├── P0: 知识文档处理管线 (MinerU + Milvus + BGE-M3)
  ├── P0: knowledge.rag_search 实现
  └── P0: ocr.parse_document 实现

Phase 05 扩展 (缺口补充):
  ├── P1: ERP MCP 增加 erp.query_material / erp.query_receipt
  ├── P1: SRM MCP 增加 erp.query_quotation / srm.query_quality_metric
  ├── P1: ExternalDataService 模块创建
  └── P2: 补充售后/资质等 Tool

Phase 06-07 (前端+部署):
  ├── P1: 数据同步 CronJob 实现
  └── P1: 外部 API 熔断/降级/重试机制
```

---

## 10. 总结

| 维度 | 统计 |
|------|------|
| 数据域 | 7 个 |
| 数据类别 | 29 类 |
| 已规划的数据库表 | 7张基础 + 约15张业务表 |
| 已规划 MCP Tool | 23 个（含 7 个待补充） |
| 额外工具组件 | 5 个（已实现 3 个） |
| 外部数据源 | 4 类（P1/P2 优先级） |
| P0 缺口 | 2 个 Tool（material + receipt） |
| P1 缺口 | 4 个 Tool + 1 个 Service |
| P2 缺口 | 3 个 Tool |

**关键结论:** 核心数据结构完整，MCP 体系已覆盖大部分需求。需重点补充 ERP MCP 和 SRM MCP 的 Tool 定义（P0/P1 缺口共 6 个），以及外部数据适配服务（P1）。
