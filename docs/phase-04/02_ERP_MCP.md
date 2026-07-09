# 02 ERP MCP — 采购订单与合同管理

> **文档版本:** v1.0
>
> **所属阶段:** Phase 04 — MCP Platform
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / Phase 03 全部文档 / 01_MCP_ARCHITECTURE.md
>
> **冻结原则:** 本文档定义的 5 个 Tool、input_schema / output_schema、数据库表结构不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 ERP MCP Tool（固定 5 个）。
严禁删除 ERP MCP Tool。
严禁修改 Tool 名称（erp.* 保持不变）。
严禁修改 input_schema 和 output_schema 的字段定义。
严禁修改 Tool 的参数校验规则。
严禁修改缓存 TTL 配置。
严禁修改超时配置。
严禁修改重试策略。
```

---

## 1. 文档目标

定义 ERP MCP 的完整设计，包括：

- 5 个 Tool 的完整设计（Schema / 实现逻辑 / 异常处理）
- 数据库表结构（采购订单、合同、发票）
- 调用时序图
- DTO 定义
- 缓存策略
- 异常处理与降级方案

ERP MCP 是采购平台最核心的数据源，负责采购订单、合同、发票的查询与统计。

---

## 2. 功能概述

### 2.1 ERP MCP 定位

```
RequirementGraph / ContractGraph
        |
        v
   MCP Gateway
        |
        v
    ERP MCP (erp.*)
        |
        v
    MySQL (purchase_order / contract / invoice)
```

### 2.2 Tool 清单

| Tool 名称 | 功能 | 调用者 | 缓存 | 超时 |
|----------|------|--------|------|------|
| `erp.query_purchase_order` | 按订单号查询采购订单详情 | ContractGraph | 60s | 15s |
| `erp.query_purchase_history` | 关键词/时间范围查询历史采购 | RequirementGraph | 60s | 30s |
| `erp.query_contract` | 按合同号查询合同详情 | ContractGraph | 60s | 15s |
| `erp.query_invoice` | 按发票号查询发票详情 | ContractGraph | 60s | 15s |
| `erp.get_order_statistics` | 采购订单统计（月/品类/供应商） | Dashboard | 300s | 60s |

### 2.3 业务场景

```mermaid
flowchart LR
    subgraph "需求澄清"
        A1["用户输入需求"] --> A2["RequirementGraph"]
        A2 --> A3["erp.query_purchase_history"]
        A3 --> A4["返回历史采购参考"]
    end

    subgraph "三单匹配"
        B1["上传三单"] --> B2["ContractGraph"]
        B2 --> B3["erp.query_purchase_order"]
        B2 --> B4["erp.query_contract"]
        B2 --> B5["erp.query_invoice"]
        B3 --> B6["比对结果"]
        B4 --> B6
        B5 --> B6
    end

    subgraph "统计报表"
        C1["Dashboard"] --> C2["erp.get_order_statistics"]
        C2 --> C3["图表数据"]
    end
```

---

## 3. 数据库设计

### 3.1 采购订单表

```sql
-- 采购订单表
CREATE TABLE purchase_order (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_no VARCHAR(32) NOT NULL UNIQUE COMMENT '采购订单号，格式: PO-YYYY-XXXXX',
    order_type VARCHAR(32) NOT NULL COMMENT '订单类型: normal/urgent/framework',
    order_status VARCHAR(32) NOT NULL COMMENT '订单状态: draft/pending_approval/approved/rejected/in_progress/partial_received/completed/cancelled',
    supplier_id BIGINT NOT NULL COMMENT '供应商 ID',
    supplier_name VARCHAR(128) NOT NULL COMMENT '供应商名称',
    department VARCHAR(64) NOT NULL COMMENT '申请部门',
    applicant_user_id BIGINT NOT NULL COMMENT '申请人用户 ID',
    applicant_name VARCHAR(64) NOT NULL COMMENT '申请人姓名',
    total_amount DECIMAL(18,2) NOT NULL COMMENT '订单总金额',
    currency VARCHAR(8) NOT NULL DEFAULT 'CNY' COMMENT '币种: CNY/USD/EUR',
    tax_amount DECIMAL(18,2) DEFAULT 0 COMMENT '税额',
    expected_delivery_date DATE COMMENT '预计交付日期',
    actual_delivery_date DATE COMMENT '实际交付日期',
    payment_terms VARCHAR(64) COMMENT '付款条件',
    delivery_address VARCHAR(256) COMMENT '交付地址',
    remarks TEXT COMMENT '备注',
    budget_item_id BIGINT COMMENT '关联预算项目 ID',
    contract_id BIGINT COMMENT '关联合同 ID',
    tenant_id BIGINT NOT NULL COMMENT '租户 ID',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_at DATETIME COMMENT '软删除时间',
    INDEX idx_order_status (order_status),
    INDEX idx_supplier_id (supplier_id),
    INDEX idx_department (department),
    INDEX idx_applicant_user_id (applicant_user_id),
    INDEX idx_created_at (created_at),
    INDEX idx_expected_delivery_date (expected_delivery_date),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='采购订单表';
```

### 3.2 采购订单明细表

```sql
-- 采购订单明细表
CREATE TABLE purchase_order_item (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT NOT NULL COMMENT '关联订单 ID',
    order_no VARCHAR(32) NOT NULL COMMENT '订单号（冗余）',
    item_no INT NOT NULL COMMENT '明细行号',
    item_name VARCHAR(256) NOT NULL COMMENT '物品名称',
    item_code VARCHAR(64) COMMENT '物品编码（物料编码）',
    item_category VARCHAR(64) COMMENT '物品类别: IT设备/办公用品/生产原料/服务/其他',
    spec TEXT COMMENT '规格型号描述',
    unit VARCHAR(32) NOT NULL DEFAULT '件' COMMENT '单位',
    quantity DECIMAL(18,4) NOT NULL COMMENT '数量',
    unit_price DECIMAL(18,4) NOT NULL COMMENT '单价',
    subtotal_amount DECIMAL(18,2) NOT NULL COMMENT '小计金额',
    tax_rate DECIMAL(5,2) DEFAULT 0 COMMENT '税率（%）',
    expected_delivery_date DATE COMMENT '预计到货日期',
    actual_received_quantity DECIMAL(18,4) DEFAULT 0 COMMENT '实际收货数量',
    received_date DATE COMMENT '收货日期',
    INDEX idx_order_id (order_id),
    INDEX idx_item_code (item_code),
    INDEX idx_item_category (item_category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='采购订单明细表';
```

### 3.3 合同表

```sql
-- 合同表
CREATE TABLE contract (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    contract_no VARCHAR(32) NOT NULL UNIQUE COMMENT '合同编号，格式: CT-YYYY-XXXXX',
    contract_type VARCHAR(32) NOT NULL COMMENT '合同类型: purchase/service/framework/confidentiality',
    contract_status VARCHAR(32) NOT NULL COMMENT '合同状态: draft/pending_review/active/expired/terminated/archived',
    title VARCHAR(256) NOT NULL COMMENT '合同标题',
    party_a VARCHAR(128) NOT NULL COMMENT '甲方（我方）',
    party_b VARCHAR(128) NOT NULL COMMENT '乙方（供应商）',
    supplier_id BIGINT NOT NULL COMMENT '供应商 ID',
    supplier_name VARCHAR(128) NOT NULL COMMENT '供应商名称',
    total_amount DECIMAL(18,2) NOT NULL COMMENT '合同总金额',
    currency VARCHAR(8) NOT NULL DEFAULT 'CNY' COMMENT '币种',
    signed_date DATE COMMENT '签订日期',
    effective_date DATE COMMENT '生效日期',
    expiry_date DATE COMMENT '到期日期',
    payment_terms TEXT COMMENT '付款条款',
    delivery_terms TEXT COMMENT '交付条款',
    warranty_terms TEXT COMMENT '质保条款',
    penalty_terms TEXT COMMENT '违约条款',
    contract_file_url VARCHAR(512) COMMENT '合同文件 MinIO URL',
    department VARCHAR(64) COMMENT '经办部门',
    handler_user_id BIGINT COMMENT '经办人用户 ID',
    handler_name VARCHAR(64) COMMENT '经办人姓名',
    tenant_id BIGINT NOT NULL COMMENT '租户 ID',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_at DATETIME COMMENT '软删除时间',
    INDEX idx_contract_status (contract_status),
    INDEX idx_supplier_id (supplier_id),
    INDEX idx_signed_date (signed_date),
    INDEX idx_effective_date (effective_date),
    INDEX idx_expiry_date (expiry_date),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='合同表';
```

### 3.4 发票表

```sql
-- 发票表
CREATE TABLE invoice (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    invoice_no VARCHAR(32) NOT NULL UNIQUE COMMENT '发票号',
    invoice_type VARCHAR(32) NOT NULL COMMENT '发票类型: vat_special/vat_normal/electronic/receipt',
    invoice_status VARCHAR(32) NOT NULL COMMENT '发票状态: pending_verification/verified/rejected/partial_matched/matched',
    invoice_amount DECIMAL(18,2) NOT NULL COMMENT '发票金额',
    tax_amount DECIMAL(18,2) NOT NULL COMMENT '税额',
    total_amount DECIMAL(18,2) NOT NULL COMMENT '价税合计',
    currency VARCHAR(8) NOT NULL DEFAULT 'CNY' COMMENT '币种',
    invoice_date DATE NOT NULL COMMENT '开票日期',
    due_date DATE COMMENT '到期日期',
    supplier_id BIGINT NOT NULL COMMENT '供应商 ID',
    supplier_name VARCHAR(128) NOT NULL COMMENT '供应商名称',
    supplier_tax_no VARCHAR(32) COMMENT '供应商税号',
    purchase_order_no VARCHAR(32) COMMENT '关联采购订单号',
    contract_no VARCHAR(32) COMMENT '关联合同号',
    invoice_file_url VARCHAR(512) COMMENT '发票文件 MinIO URL',
    ocr_result JSON COMMENT 'OCR 识别结果',
    verified_by BIGINT COMMENT '审核人用户 ID',
    verified_at DATETIME COMMENT '审核时间',
    tenant_id BIGINT NOT NULL COMMENT '租户 ID',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_at DATETIME COMMENT '软删除时间',
    INDEX idx_invoice_status (invoice_status),
    INDEX idx_supplier_id (supplier_id),
    INDEX idx_purchase_order_no (purchase_order_no),
    INDEX idx_contract_no (contract_no),
    INDEX idx_invoice_date (invoice_date),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='发票表';
```

---

## 4. Tool 详细设计

### 4.1 erp.query_purchase_order — 查询采购订单

#### 功能说明

根据订单号查询采购订单的完整信息，包括订单头信息和明细行。支持 `include_details` 参数控制是否返回明细行。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "order_no": {
            "type": "string",
            "description": "采购订单号，格式: PO-YYYY-XXXXX",
            "pattern": "^PO-\\d{4}-\\d{5}$"
        },
        "include_details": {
            "type": "boolean",
            "description": "是否包含订单明细行",
            "default": true
        }
    },
    "required": ["order_no"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "order_id": {
            "type": "integer",
            "description": "订单 ID"
        },
        "order_no": {
            "type": "string",
            "description": "采购订单号"
        },
        "order_type": {
            "type": "string",
            "description": "订单类型: normal/urgent/framework"
        },
        "order_status": {
            "type": "string",
            "description": "订单状态"
        },
        "supplier_id": {
            "type": "integer",
            "description": "供应商 ID"
        },
        "supplier_name": {
            "type": "string",
            "description": "供应商名称"
        },
        "department": {
            "type": "string",
            "description": "申请部门"
        },
        "applicant_name": {
            "type": "string",
            "description": "申请人姓名"
        },
        "total_amount": {
            "type": "number",
            "description": "订单总金额"
        },
        "currency": {
            "type": "string",
            "description": "币种"
        },
        "expected_delivery_date": {
            "type": "string",
            "description": "预计交付日期"
        },
        "items": {
            "type": "array",
            "description": "订单明细行（当 include_details=true 时返回）",
            "items": {
                "type": "object",
                "properties": {
                    "item_no": {"type": "integer"},
                    "item_name": {"type": "string"},
                    "item_code": {"type": "string"},
                    "item_category": {"type": "string"},
                    "spec": {"type": "string"},
                    "unit": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit_price": {"type": "number"},
                    "subtotal_amount": {"type": "number"}
                }
            }
        }
    }
}
```

#### 实现伪代码

```python
# backend/mcp/erp_mcp.py

from typing import Dict, Any
from loguru import logger
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.mcp.base import BaseMCPTool, register_mcp_tool
from backend.model.purchase_order import PurchaseOrder, PurchaseOrderItem
from backend.core.exceptions import ERPOrderNotFoundError


@register_mcp_tool
class QueryPurchaseOrderTool(BaseMCPTool):
    """查询采购订单详情"""

    server_name: str = "erp"
    tool_name: str = "query_purchase_order"
    description: str = "根据订单号查询采购订单详情，包括订单头信息和明细行"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "order_no": {
                "type": "string",
                "description": "采购订单号",
                "pattern": "^PO-\\d{4}-\\d{5}$",
            },
            "include_details": {
                "type": "boolean",
                "description": "是否包含订单明细行",
                "default": True,
            },
        },
        "required": ["order_no"],
    }

    timeout: int = 15
    max_retries: int = 3
    cache_ttl: int = 60
    required_permissions: list[str] = ["purchase:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        order_no = params["order_no"]
        include_details = params.get("include_details", True)

        logger.info(f"查询采购订单: order_no={order_no}")

        # 1. 查询订单头
        order = await self._query_order(order_no)
        if not order:
            raise ERPOrderNotFoundError(
                f"采购订单不存在: {order_no}"
            )

        # 2. 构建返回结果
        result = {
            "order_id": order.id,
            "order_no": order.order_no,
            "order_type": order.order_type,
            "order_status": order.order_status,
            "supplier_id": order.supplier_id,
            "supplier_name": order.supplier_name,
            "department": order.department,
            "applicant_name": order.applicant_name,
            "total_amount": float(order.total_amount),
            "currency": order.currency,
            "expected_delivery_date": str(order.expected_delivery_date) if order.expected_delivery_date else None,
            "payment_terms": order.payment_terms,
            "delivery_address": order.delivery_address,
            "remarks": order.remarks,
            "created_at": str(order.created_at),
        }

        # 3. 查询明细行（如果需要）
        if include_details:
            items = await self._query_order_items(order.id)
            result["items"] = [
                {
                    "item_no": item.item_no,
                    "item_name": item.item_name,
                    "item_code": item.item_code,
                    "item_category": item.item_category,
                    "spec": item.spec,
                    "unit": item.unit,
                    "quantity": float(item.quantity),
                    "unit_price": float(item.unit_price),
                    "subtotal_amount": float(item.subtotal_amount),
                }
                for item in items
            ]

        logger.info(f"采购订单查询成功: order_no={order_no}")
        return result

    async def _query_order(self, order_no: str):
        """查询订单头"""
        # 使用 SQLAlchemy Repository 查询
        pass

    async def _query_order_items(self, order_id: int):
        """查询订单明细"""
        pass
```

#### 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| 订单号不存在 | `MCP_ERP_0010` | 返回 "采购订单不存在" |
| 订单号格式错误 | `MCP_PARAM_INVALID` | 返回 "订单号格式不正确，应为 PO-YYYY-XXXXX" |
| 数据库查询超时 | `MCP_TIMEOUT` | 重试 3 次 → 返回 "数据查询超时" |

---

### 4.2 erp.query_purchase_history — 查询历史采购记录

#### 功能说明

根据关键词（物品名称/类别/供应商名称）、时间范围查询历史采购记录，用于需求澄清时提供参考。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "keywords": {
            "type": "string",
            "description": "搜索关键词，模糊匹配物品名称/类别/供应商名称"
        },
        "item_category": {
            "type": "string",
            "description": "物品类别筛选: IT设备/办公用品/生产原料/服务/其他"
        },
        "department": {
            "type": "string",
            "description": "申请部门筛选"
        },
        "date_from": {
            "type": "string",
            "description": "开始日期，格式: YYYY-MM-DD"
        },
        "date_to": {
            "type": "string",
            "description": "结束日期，格式: YYYY-MM-DD"
        },
        "limit": {
            "type": "integer",
            "description": "返回最大条数，默认 20",
            "default": 20,
            "minimum": 1,
            "maximum": 100
        },
        "offset": {
            "type": "integer",
            "description": "分页偏移量",
            "default": 0
        }
    },
    "required": []
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "records": {
            "type": "array",
            "description": "历史采购记录",
            "items": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer"},
                    "order_no": {"type": "string"},
                    "supplier_name": {"type": "string"},
                    "item_name": {"type": "string"},
                    "item_category": {"type": "string"},
                    "spec": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit_price": {"type": "number"},
                    "subtotal_amount": {"type": "number"},
                    "department": {"type": "string"},
                    "purchase_date": {"type": "string"},
                    "order_status": {"type": "string"}
                }
            }
        },
        "total": {
            "type": "integer",
            "description": "总记录数"
        },
        "limit": {
            "type": "integer",
            "description": "本次返回条数"
        }
    }
}
```

#### 实现伪代码

```python
@register_mcp_tool
class QueryPurchaseHistoryTool(BaseMCPTool):
    """查询历史采购记录"""

    server_name: str = "erp"
    tool_name: str = "query_purchase_history"
    description: str = "根据关键词和时间范围查询历史采购记录，用于需求澄清时提供参考"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "keywords": {"type": "string", "description": "搜索关键词"},
            "item_category": {"type": "string", "description": "物品类别"},
            "department": {"type": "string", "description": "申请部门"},
            "date_from": {"type": "string", "description": "开始日期 YYYY-MM-DD"},
            "date_to": {"type": "string", "description": "结束日期 YYYY-MM-DD"},
            "limit": {"type": "integer", "description": "最大条数", "default": 20, "minimum": 1, "maximum": 100},
            "offset": {"type": "integer", "description": "分页偏移", "default": 0},
        },
        "required": [],
    }

    timeout: int = 30
    max_retries: int = 3
    cache_ttl: int = 60
    required_permissions: list[str] = ["purchase:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        keywords = params.get("keywords", "")
        item_category = params.get("item_category")
        department = params.get("department")
        date_from = params.get("date_from")
        date_to = params.get("date_to")
        limit = min(params.get("limit", 20), 100)
        offset = params.get("offset", 0)

        # 构建动态查询条件
        # 1. 关键词模糊匹配 item_name / spec / supplier_name
        # 2. 可选筛选条件: item_category / department / date range
        # 3. 分页控制

        logger.info(
            f"查询历史采购: keywords={keywords} "
            f"category={item_category} date={date_from}~{date_to}"
        )

        # 执行查询
        records = await self._query_history(
            keywords=keywords,
            item_category=item_category,
            department=department,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset,
        )
        total = await self._count_history(
            keywords=keywords,
            item_category=item_category,
            department=department,
            date_from=date_from,
            date_to=date_to,
        )

        return {"records": records, "total": total, "limit": limit}
```

#### 查询时序

```mermaid
sequenceDiagram
    participant SG as RequirementGraph
    participant GW as MCP Gateway
    participant ERP as ERP MCP
    participant DB as MySQL

    SG->>GW: erp.query_purchase_history(keywords="笔记本电脑", limit=20)
    GW->>ERP: execute(params)

    ERP->>DB: SELECT po.*, poi.* FROM purchase_order po<br/>JOIN purchase_order_item poi ON po.id = poi.order_id<br/>WHERE (poi.item_name LIKE '%笔记本电脑%'<br/>  OR po.supplier_name LIKE '%笔记本电脑%')<br/>AND po.deleted_at IS NULL<br/>ORDER BY po.created_at DESC<br/>LIMIT 20 OFFSET 0

    DB-->>ERP: ResultSet (20 rows)

    ERP->>ERP: 格式化结果

    ERP-->>GW: MCPToolResponse
    GW-->>SG: ToolResponse
```

---

### 4.3 erp.query_contract — 查询合同详情

#### 功能说明

根据合同编号查询合同的完整信息，包括合同条款、关联订单、付款条件等。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "contract_no": {
            "type": "string",
            "description": "合同编号，格式: CT-YYYY-XXXXX",
            "pattern": "^CT-\\d{4}-\\d{5}$"
        }
    },
    "required": ["contract_no"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "contract_id": {"type": "integer"},
        "contract_no": {"type": "string"},
        "contract_type": {"type": "string"},
        "contract_status": {"type": "string"},
        "title": {"type": "string"},
        "party_a": {"type": "string"},
        "party_b": {"type": "string"},
        "supplier_id": {"type": "integer"},
        "supplier_name": {"type": "string"},
        "total_amount": {"type": "number"},
        "currency": {"type": "string"},
        "signed_date": {"type": "string"},
        "effective_date": {"type": "string"},
        "expiry_date": {"type": "string"},
        "payment_terms": {"type": "string"},
        "delivery_terms": {"type": "string"},
        "warranty_terms": {"type": "string"},
        "penalty_terms": {"type": "string"},
        "contract_file_url": {"type": "string"},
        "department": {"type": "string"},
        "handler_name": {"type": "string"}
    }
}
```

#### 实现伪代码

```python
@register_mcp_tool
class QueryContractTool(BaseMCPTool):
    """查询合同详情"""

    server_name: str = "erp"
    tool_name: str = "query_contract"
    description: str = "根据合同编号查询合同完整信息"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "contract_no": {
                "type": "string",
                "description": "合同编号",
                "pattern": "^CT-\\d{4}-\\d{5}$",
            },
        },
        "required": ["contract_no"],
    }

    timeout: int = 15
    max_retries: int = 3
    cache_ttl: int = 60
    required_permissions: list[str] = ["contract:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        contract_no = params["contract_no"]
        logger.info(f"查询合同: contract_no={contract_no}")

        contract = await self._query_contract(contract_no)
        if not contract:
            raise MCPException(5011, f"合同不存在: {contract_no}")

        return {
            "contract_id": contract.id,
            "contract_no": contract.contract_no,
            "contract_type": contract.contract_type,
            "contract_status": contract.contract_status,
            "title": contract.title,
            "party_a": contract.party_a,
            "party_b": contract.party_b,
            "supplier_id": contract.supplier_id,
            "supplier_name": contract.supplier_name,
            "total_amount": float(contract.total_amount),
            "currency": contract.currency,
            "signed_date": str(contract.signed_date) if contract.signed_date else None,
            "effective_date": str(contract.effective_date) if contract.effective_date else None,
            "expiry_date": str(contract.expiry_date) if contract.expiry_date else None,
            "payment_terms": contract.payment_terms,
            "delivery_terms": contract.delivery_terms,
            "warranty_terms": contract.warranty_terms,
            "penalty_terms": contract.penalty_terms,
            "department": contract.department,
            "handler_name": contract.handler_name,
        }
```

---

### 4.4 erp.query_invoice — 查询发票详情

#### 功能说明

根据发票号查询发票详细信息，包括发票金额、税额、关联的采购订单和合同等。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "invoice_no": {
            "type": "string",
            "description": "发票号"
        }
    },
    "required": ["invoice_no"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "invoice_id": {"type": "integer"},
        "invoice_no": {"type": "string"},
        "invoice_type": {"type": "string"},
        "invoice_status": {"type": "string"},
        "invoice_amount": {"type": "number"},
        "tax_amount": {"type": "number"},
        "total_amount": {"type": "number"},
        "currency": {"type": "string"},
        "invoice_date": {"type": "string"},
        "due_date": {"type": "string"},
        "supplier_id": {"type": "integer"},
        "supplier_name": {"type": "string"},
        "supplier_tax_no": {"type": "string"},
        "purchase_order_no": {"type": "string"},
        "contract_no": {"type": "string"}
    }
}
```

#### 实现伪代码

```python
@register_mcp_tool
class QueryInvoiceTool(BaseMCPTool):
    """查询发票详情"""

    server_name: str = "erp"
    tool_name: str = "query_invoice"
    description: str = "根据发票号查询发票完整信息"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "invoice_no": {
                "type": "string",
                "description": "发票号",
            },
        },
        "required": ["invoice_no"],
    }

    timeout: int = 15
    max_retries: int = 3
    cache_ttl: int = 60
    required_permissions: list[str] = ["invoice:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        invoice_no = params["invoice_no"]
        logger.info(f"查询发票: invoice_no={invoice_no}")

        invoice = await self._query_invoice(invoice_no)
        if not invoice:
            raise MCPException(5012, f"发票不存在: {invoice_no}")

        return {
            "invoice_id": invoice.id,
            "invoice_no": invoice.invoice_no,
            "invoice_type": invoice.invoice_type,
            "invoice_status": invoice.invoice_status,
            "invoice_amount": float(invoice.invoice_amount),
            "tax_amount": float(invoice.tax_amount),
            "total_amount": float(invoice.total_amount),
            "currency": invoice.currency,
            "invoice_date": str(invoice.invoice_date),
            "due_date": str(invoice.due_date) if invoice.due_date else None,
            "supplier_id": invoice.supplier_id,
            "supplier_name": invoice.supplier_name,
            "supplier_tax_no": invoice.supplier_tax_no,
            "purchase_order_no": invoice.purchase_order_no,
            "contract_no": invoice.contract_no,
        }
```

---

### 4.5 erp.get_order_statistics — 采购订单统计

#### 功能说明

提供采购订单的多维度统计，支持按月份、品类、供应商、部门等维度聚合，用于 Dashboard 展示。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "stat_type": {
            "type": "string",
            "description": "统计维度: monthly/category/supplier/department",
            "enum": ["monthly", "category", "supplier", "department"]
        },
        "year": {
            "type": "integer",
            "description": "统计年份，默认当前年份"
        },
        "date_from": {
            "type": "string",
            "description": "自定义开始日期 YYYY-MM-DD"
        },
        "date_to": {
            "type": "string",
            "description": "自定义结束日期 YYYY-MM-DD"
        }
    },
    "required": ["stat_type"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "stat_type": {"type": "string"},
        "summary": {
            "type": "object",
            "properties": {
                "total_orders": {"type": "integer"},
                "total_amount": {"type": "number"},
                "completed_orders": {"type": "integer"},
                "completion_rate": {"type": "number"}
            }
        },
        "data": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dimension": {"type": "string"},
                    "order_count": {"type": "integer"},
                    "total_amount": {"type": "number"},
                    "avg_amount": {"type": "number"},
                    "year_over_year": {"type": "number"}
                }
            }
        }
    }
}
```

#### 三单匹配调用时序

```mermaid
sequenceDiagram
    participant SG as ContractGraph
    participant GW as MCP Gateway
    participant ERP as ERP MCP
    participant DB as MySQL

    SG->>GW: batch_call([
    <br/>  erp.query_purchase_order("PO-2026-00123"),
    <br/>  erp.query_contract("CT-2026-00456"),
    <br/>  erp.query_invoice("INV-2026-07890")
    <br/>])

    par 并行查询
        GW->>ERP: query_purchase_order
        ERP->>DB: SELECT * FROM purchase_order WHERE order_no = ?
        DB-->>ERP: Order
        ERP-->>GW: OrderData
    and
        GW->>ERP: query_contract
        ERP->>DB: SELECT * FROM contract WHERE contract_no = ?
        DB-->>ERP: Contract
        ERP-->>GW: ContractData
    and
        GW->>ERP: query_invoice
        ERP->>DB: SELECT * FROM invoice WHERE invoice_no = ?
        DB-->>ERP: Invoice
        ERP-->>GW: InvoiceData
    end

    GW-->>SG: [OrderData, ContractData, InvoiceData]

    SG->>SG: 三单比对:
    <br/>  1. 合同金额 vs 订单金额
    <br/>  2. 订单金额 vs 发票金额
    <br/>  3. 供应商一致性检查
    <br/>  4. 物品信息一致性检查
```

---

## 5. MCP Server 类设计

```python
# backend/mcp/erp_mcp.py (Server 主类)

from typing import Dict, Any, List
from loguru import logger


class ERPMCP:
    """ERP MCP Server

    管理所有 ERP 相关的 MCP Tool，提供统一的数据库连接和事务管理。
    """

    def __init__(self):
        self.tools: Dict[str, BaseMCPTool] = {}
        self._init_tools()

    def _init_tools(self):
        """初始化并注册所有 Tool"""
        self.tools["query_purchase_order"] = QueryPurchaseOrderTool()
        self.tools["query_purchase_history"] = QueryPurchaseHistoryTool()
        self.tools["query_contract"] = QueryContractTool()
        self.tools["query_invoice"] = QueryInvoiceTool()
        self.tools["get_order_statistics"] = GetOrderStatisticsTool()
        logger.info("ERP MCP Server 初始化完成: 5 个 Tool 已注册")

    def list_tools(self) -> List[Dict[str, Any]]:
        """列出所有 Tool"""
        return [
            {
                "name": f"erp.{tool.tool_name}",
                "description": tool.description,
                "input_schema": tool.input_schema,
                "timeout": tool.timeout,
            }
            for tool in self.tools.values()
        ]
```

---

## 6. DTO 定义

```python
# backend/dto/erp.py

from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class PurchaseOrderItemDTO(BaseModel):
    """采购订单明细行"""
    item_no: int = Field(description="行号")
    item_name: str = Field(description="物品名称")
    item_code: Optional[str] = Field(default=None, description="物品编码")
    item_category: Optional[str] = Field(default=None, description="物品类别")
    spec: Optional[str] = Field(default=None, description="规格型号")
    unit: str = Field(default="件", description="单位")
    quantity: Decimal = Field(description="数量")
    unit_price: Decimal = Field(description="单价")
    subtotal_amount: Decimal = Field(description="小计金额")


class PurchaseOrderDTO(BaseModel):
    """采购订单"""
    order_id: int = Field(description="订单 ID")
    order_no: str = Field(description="订单号")
    order_type: str = Field(description="订单类型")
    order_status: str = Field(description="订单状态")
    supplier_id: int = Field(description="供应商 ID")
    supplier_name: str = Field(description="供应商名称")
    department: str = Field(description="申请部门")
    applicant_name: str = Field(description="申请人")
    total_amount: float = Field(description="总金额")
    currency: str = Field(default="CNY", description="币种")
    expected_delivery_date: Optional[str] = Field(default=None, description="预计交付日期")
    payment_terms: Optional[str] = Field(default=None, description="付款条件")
    items: Optional[List[PurchaseOrderItemDTO]] = Field(default=None, description="明细行")
    created_at: Optional[str] = Field(default=None, description="创建时间")


class PurchaseHistoryRecordDTO(BaseModel):
    """历史采购记录"""
    order_id: int = Field(description="订单 ID")
    order_no: str = Field(description="订单号")
    supplier_name: str = Field(description="供应商名称")
    item_name: str = Field(description="物品名称")
    item_category: Optional[str] = Field(default=None, description="物品类别")
    spec: Optional[str] = Field(default=None, description="规格型号")
    quantity: float = Field(description="数量")
    unit_price: float = Field(description="单价")
    subtotal_amount: float = Field(description="小计金额")
    department: str = Field(description="申请部门")
    purchase_date: str = Field(description="采购日期")
    order_status: str = Field(description="订单状态")


class PurchaseHistoryResponseDTO(BaseModel):
    """历史采购查询响应"""
    records: List[PurchaseHistoryRecordDTO] = Field(description="记录列表")
    total: int = Field(description="总记录数")
    limit: int = Field(description="返回条数")


class ContractDTO(BaseModel):
    """合同"""
    contract_id: int = Field(description="合同 ID")
    contract_no: str = Field(description="合同编号")
    contract_type: str = Field(description="合同类型")
    contract_status: str = Field(description="合同状态")
    title: str = Field(description="合同标题")
    party_a: str = Field(description="甲方")
    party_b: str = Field(description="乙方")
    supplier_id: int = Field(description="供应商 ID")
    supplier_name: str = Field(description="供应商名称")
    total_amount: float = Field(description="合同总金额")
    currency: str = Field(default="CNY", description="币种")
    signed_date: Optional[str] = Field(default=None, description="签订日期")
    effective_date: Optional[str] = Field(default=None, description="生效日期")
    expiry_date: Optional[str] = Field(default=None, description="到期日期")
    payment_terms: Optional[str] = Field(default=None, description="付款条款")
    delivery_terms: Optional[str] = Field(default=None, description="交付条款")
    warranty_terms: Optional[str] = Field(default=None, description="质保条款")
    handler_name: Optional[str] = Field(default=None, description="经办人")


class InvoiceDTO(BaseModel):
    """发票"""
    invoice_id: int = Field(description="发票 ID")
    invoice_no: str = Field(description="发票号")
    invoice_type: str = Field(description="发票类型")
    invoice_status: str = Field(description="发票状态")
    invoice_amount: float = Field(description="发票金额（不含税）")
    tax_amount: float = Field(description="税额")
    total_amount: float = Field(description="价税合计")
    currency: str = Field(default="CNY", description="币种")
    invoice_date: str = Field(description="开票日期")
    supplier_id: int = Field(description="供应商 ID")
    supplier_name: str = Field(description="供应商名称")
    supplier_tax_no: Optional[str] = Field(default=None, description="供应商税号")
    purchase_order_no: Optional[str] = Field(default=None, description="关联订单号")
    contract_no: Optional[str] = Field(default=None, description="关联合同号")


class OrderStatisticsDTO(BaseModel):
    """订单统计"""
    stat_type: str = Field(description="统计维度")
    summary: dict = Field(description="汇总信息")
    data: List[dict] = Field(description="统计数据")
```

---

## 7. Repository 层

```python
# backend/repository/purchase_order_repo.py

from typing import Optional, List, Tuple
from datetime import date
from sqlalchemy import select, and_, or_, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.model.purchase_order import PurchaseOrder, PurchaseOrderItem
from backend.repository.base import BaseRepository


class PurchaseOrderRepo(BaseRepository[PurchaseOrder]):
    """采购订单 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(PurchaseOrder, db)

    async def get_by_order_no(self, order_no: str) -> Optional[PurchaseOrder]:
        """按订单号查询"""
        result = await self.db.execute(
            select(PurchaseOrder)
            .where(
                and_(
                    PurchaseOrder.order_no == order_no,
                    PurchaseOrder.deleted_at.is_(None),
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_items_by_order_id(
        self, order_id: int
    ) -> List[PurchaseOrderItem]:
        """查询订单明细行"""
        result = await self.db.execute(
            select(PurchaseOrderItem)
            .where(PurchaseOrderItem.order_id == order_id)
            .order_by(PurchaseOrderItem.item_no)
        )
        return list(result.scalars().all())

    async def search_history(
        self,
        keywords: str = "",
        item_category: Optional[str] = None,
        department: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        limit: int = 20,
        offset: int = 0,
        tenant_id: Optional[int] = None,
    ) -> Tuple[List[dict], int]:
        """搜索历史采购记录"""
        conditions = [PurchaseOrder.deleted_at.is_(None)]

        # 关键词搜索
        if keywords:
            conditions.append(
                or_(
                    PurchaseOrderItem.item_name.ilike(f"%{keywords}%"),
                    PurchaseOrderItem.spec.ilike(f"%{keywords}%"),
                    PurchaseOrder.supplier_name.ilike(f"%{keywords}%"),
                )
            )

        # 筛选条件
        if item_category:
            conditions.append(PurchaseOrderItem.item_category == item_category)
        if department:
            conditions.append(PurchaseOrder.department == department)
        if date_from:
            conditions.append(PurchaseOrder.created_at >= date_from)
        if date_to:
            conditions.append(PurchaseOrder.created_at <= date_to)
        if tenant_id:
            conditions.append(PurchaseOrder.tenant_id == tenant_id)

        # 查询（JOIN 明细表）
        base_query = (
            select(
                PurchaseOrder.id.label("order_id"),
                PurchaseOrder.order_no,
                PurchaseOrder.supplier_name,
                PurchaseOrderItem.item_name,
                PurchaseOrderItem.item_category,
                PurchaseOrderItem.spec,
                PurchaseOrderItem.quantity,
                PurchaseOrderItem.unit_price,
                PurchaseOrderItem.subtotal_amount,
                PurchaseOrder.department,
                PurchaseOrder.created_at.label("purchase_date"),
                PurchaseOrder.order_status,
            )
            .join(PurchaseOrderItem, PurchaseOrder.id == PurchaseOrderItem.order_id)
            .where(and_(*conditions))
        )

        # Count
        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()

        # Data
        data_query = (
            base_query
            .order_by(desc(PurchaseOrder.created_at))
            .offset(offset)
            .limit(limit)
        )
        data_result = await self.db.execute(data_query)

        records = [
            {
                "order_id": row.order_id,
                "order_no": row.order_no,
                "supplier_name": row.supplier_name,
                "item_name": row.item_name,
                "item_category": row.item_category,
                "spec": row.spec,
                "quantity": float(row.quantity),
                "unit_price": float(row.unit_price),
                "subtotal_amount": float(row.subtotal_amount),
                "department": row.department,
                "purchase_date": str(row.purchase_date),
                "order_status": row.order_status,
            }
            for row in data_result.all()
        ]

        return records, total
```

---

## 8. 异常处理与降级

### 8.1 异常处理策略

| 异常场景 | 错误码 | 重试 | 降级方案 |
|---------|--------|------|---------|
| 订单号不存在 | `MCP_ERP_0010` | 否 | 返回明确错误，Graph 层提示用户 |
| 数据库连接失败 | `DATABASE_ERROR` | 是（3次） | 返回 "数据服务暂时不可用" |
| 查询超时 (15s) | `MCP_TIMEOUT` | 是（3次） | 返回 "数据查询超时，请稍后重试" |
| 参数格式错误 | `MCP_PARAM_INVALID` | 否 | 返回 "参数格式不正确" |
| 租户数据隔离 | 静默过滤 | 否 | 自动添加 tenant_id 过滤条件 |

### 8.2 降级方案

当 ERP MCP 整体不可用时，各 Sub Graph 的降级策略：

| Sub Graph | 降级方案 |
|-----------|---------|
| RequirementGraph | 无历史数据参考，仅基于 LLM 进行需求分析，标注 "历史数据查询不可用" |
| ContractGraph | 无法进行三单匹配，提示 "数据服务不可用，请稍后重试" |
| Dashboard | 显示 "统计数据加载失败"，保留上一次缓存的数据 |

---

## 9. 性能要求

| 指标 | 目标值 |
|------|--------|
| query_purchase_order 响应时间 (P95) | < 200ms |
| query_purchase_history 响应时间 (P95) | < 800ms |
| query_contract 响应时间 (P95) | < 200ms |
| query_invoice 响应时间 (P95) | < 200ms |
| get_order_statistics 响应时间 (P95) | < 3s |
| 缓存命中率 | > 90% |
| 单 Tool 并发 | > 200 req/s |

---

## 10. AI Coding Constraints（代码生成约束）

```
1. 所有 ERP MCP Tool 必须继承 BaseMCPTool。
2. 所有 ERP MCP Tool 必须使用 @register_mcp_tool 注册。
3. ERP MCP Tool 只能操作 purchase_order / purchase_order_item / contract / invoice 四张表。
4. 所有查询必须包含 deleted_at IS NULL 软删除过滤。
5. 所有查询必须包含 tenant_id 过滤（多租户隔离）。
6. 禁止在 MCP Tool 中使用裸 SQL（必须使用 SQLAlchemy ORM）。
7. 禁止在 MCP Tool 中包含任何业务逻辑。
8. 禁止修改 input_schema 和 output_schema。
9. 所有金额字段返回 float 类型（Decimal → float）。
10. 所有日期字段返回 ISO 8601 格式字符串。
```

---

## 11. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 ERP MCP 设计 |
