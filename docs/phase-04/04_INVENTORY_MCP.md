# 04 Inventory MCP — 库存管理

> **文档版本:** v1.0
>
> **所属阶段:** Phase 04 — MCP Platform
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / Phase 03 全部文档 / 01_MCP_ARCHITECTURE.md
>
> **冻结原则:** 本文档定义的 4 个 Tool、input_schema / output_schema、数据库表结构不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Inventory MCP Tool（固定 4 个）。
严禁删除 Inventory MCP Tool。
严禁修改 Tool 名称（inventory.* 保持不变）。
严禁修改 input_schema 和 output_schema。
严禁修改缓存 TTL 和超时配置。
```

---

## 1. 文档目标

定义 Inventory MCP 的完整设计，包括：

- 4 个 Tool 的完整设计（库存查询、库存预警、出入库历史、仓库列表）
- 数据库表结构（库存主表、出入库记录、仓库表）
- DTO 定义与异常处理

Inventory MCP 为 RequirementGraph 提供库存数据支持，帮助判断是否需要采购。

---

## 2. 功能概述

### 2.1 Tool 清单

| Tool 名称 | 功能 | 调用者 | 缓存 | 超时 |
|----------|------|--------|------|------|
| `inventory.query_stock` | 查询库存信息 | RequirementGraph | 30s | 15s |
| `inventory.get_stock_alert` | 获取库存预警 | Dashboard | 60s | 15s |
| `inventory.query_stock_history` | 出入库历史记录 | Inventory | 60s | 30s |
| `inventory.get_warehouse_list` | 仓库列表 | 通用 | 600s | 15s |

---

## 3. 数据库设计

### 3.1 库存主表

```sql
CREATE TABLE inventory_stock (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    item_code VARCHAR(64) NOT NULL COMMENT '物料编码',
    item_name VARCHAR(256) NOT NULL COMMENT '物料名称',
    item_category VARCHAR(64) COMMENT '物料类别',
    spec TEXT COMMENT '规格型号',
    unit VARCHAR(32) NOT NULL DEFAULT '件' COMMENT '单位',
    warehouse_id BIGINT NOT NULL COMMENT '仓库 ID',
    warehouse_name VARCHAR(64) NOT NULL COMMENT '仓库名称',
    current_stock DECIMAL(18,4) NOT NULL DEFAULT 0 COMMENT '当前库存数量',
    locked_stock DECIMAL(18,4) NOT NULL DEFAULT 0 COMMENT '锁定库存（已分配未出库）',
    available_stock DECIMAL(18,4) GENERATED ALWAYS AS
        (current_stock - locked_stock) STORED COMMENT '可用库存（计算字段）',
    safety_stock DECIMAL(18,4) NOT NULL DEFAULT 0 COMMENT '安全库存阈值',
    max_stock DECIMAL(18,4) NOT NULL DEFAULT 0 COMMENT '最大库存量',
    min_stock DECIMAL(18,4) NOT NULL DEFAULT 0 COMMENT '最小库存量',
    reorder_point DECIMAL(18,4) NOT NULL DEFAULT 0 COMMENT '再订购点',
    unit_price DECIMAL(18,4) COMMENT '成本单价',
    total_value DECIMAL(18,2) GENERATED ALWAYS AS
        (current_stock * unit_price) STORED COMMENT '库存总值',
    last_restock_date DATE COMMENT '最近入库日期',
    last_outbound_date DATE COMMENT '最近出库日期',
    stock_status VARCHAR(32) GENERATED ALWAYS AS (
        CASE
            WHEN available_stock <= 0 THEN 'out_of_stock'
            WHEN available_stock <= safety_stock THEN 'below_safety'
            WHEN available_stock <= reorder_point THEN 'need_reorder'
            WHEN available_stock >= max_stock THEN 'overstock'
            ELSE 'normal'
        END
    ) STORED COMMENT '库存状态',
    tenant_id BIGINT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    INDEX idx_item_code (item_code),
    INDEX idx_item_category (item_category),
    INDEX idx_warehouse_id (warehouse_id),
    INDEX idx_stock_status (stock_status),
    INDEX idx_tenant_id (tenant_id),
    FULLTEXT INDEX ft_item_name (item_name, spec),
    UNIQUE KEY uk_item_warehouse (item_code, warehouse_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='库存主表';
```

### 3.2 出入库记录表

```sql
CREATE TABLE inventory_transaction (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    transaction_no VARCHAR(32) NOT NULL UNIQUE COMMENT '交易单号: INV-YYYY-XXXXX',
    transaction_type VARCHAR(32) NOT NULL COMMENT '交易类型: inbound（入库）/ outbound（出库）/ transfer（调拨）/ adjustment（盘点调整）',
    item_code VARCHAR(64) NOT NULL COMMENT '物料编码',
    item_name VARCHAR(256) NOT NULL COMMENT '物料名称',
    warehouse_id BIGINT NOT NULL COMMENT '仓库 ID',
    warehouse_name VARCHAR(64) NOT NULL COMMENT '仓库名称',
    quantity DECIMAL(18,4) NOT NULL COMMENT '数量（入库为正，出库为负）',
    unit_price DECIMAL(18,4) COMMENT '单价',
    total_amount DECIMAL(18,2) COMMENT '总金额',
    related_order_no VARCHAR(32) COMMENT '关联单据号',
    related_order_type VARCHAR(32) COMMENT '关联单据类型: purchase_order/sales_order/transfer_order',
    operator_user_id BIGINT COMMENT '操作人 ID',
    operator_name VARCHAR(64) COMMENT '操作人姓名',
    remark TEXT COMMENT '备注',
    tenant_id BIGINT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_item_code (item_code),
    INDEX idx_transaction_type (transaction_type),
    INDEX idx_warehouse_id (warehouse_id),
    INDEX idx_related_order_no (related_order_no),
    INDEX idx_created_at (created_at),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='出入库记录表';
```

### 3.3 仓库表

```sql
CREATE TABLE warehouse (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    warehouse_code VARCHAR(32) NOT NULL UNIQUE COMMENT '仓库编码: WH-XXXXX',
    warehouse_name VARCHAR(128) NOT NULL COMMENT '仓库名称',
    warehouse_type VARCHAR(32) NOT NULL COMMENT '仓库类型: main/branch/transit/temporary',
    address TEXT COMMENT '仓库地址',
    contact_name VARCHAR(64) COMMENT '联系人',
    contact_phone VARCHAR(32) COMMENT '联系电话',
    is_active TINYINT(1) DEFAULT 1 COMMENT '是否启用',
    capacity DECIMAL(18,2) COMMENT '总容量',
    current_utilization DECIMAL(5,2) COMMENT '当前利用率（%）',
    tenant_id BIGINT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    INDEX idx_warehouse_code (warehouse_code),
    INDEX idx_is_active (is_active),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='仓库表';
```

---

## 4. Tool 详细设计

### 4.1 inventory.query_stock — 查询库存

#### 功能说明

根据关键词或物料编码查询库存信息，返回当前库存、可用库存、安全库存、库存状态等。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "keywords": {
            "type": "string",
            "description": "搜索关键词（模糊匹配物料名称/规格）"
        },
        "item_code": {
            "type": "string",
            "description": "物料编码（精确匹配）"
        },
        "item_category": {
            "type": "string",
            "description": "物料类别筛选"
        },
        "warehouse_id": {
            "type": "integer",
            "description": "仓库 ID 筛选"
        },
        "stock_status": {
            "type": "string",
            "description": "库存状态: out_of_stock/below_safety/need_reorder/overstock/normal"
        },
        "limit": {"type": "integer", "default": 20, "minimum": 1, "maximum": 100},
        "offset": {"type": "integer", "default": 0}
    },
    "required": []
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item_code": {"type": "string"},
                    "item_name": {"type": "string"},
                    "item_category": {"type": "string"},
                    "spec": {"type": "string"},
                    "unit": {"type": "string"},
                    "warehouse_name": {"type": "string"},
                    "current_stock": {"type": "number"},
                    "locked_stock": {"type": "number"},
                    "available_stock": {"type": "number"},
                    "safety_stock": {"type": "number"},
                    "reorder_point": {"type": "number"},
                    "unit_price": {"type": "number"},
                    "total_value": {"type": "number"},
                    "stock_status": {"type": "string"},
                    "last_restock_date": {"type": "string"}
                }
            }
        },
        "total": {"type": "integer"},
        "summary": {
            "type": "object",
            "properties": {
                "out_of_stock_count": {"type": "integer"},
                "below_safety_count": {"type": "integer"},
                "total_value": {"type": "number"}
            }
        }
    }
}
```

#### 实现伪代码

```python
@register_mcp_tool
class QueryStockTool(BaseMCPTool):
    """查询库存信息"""

    server_name: str = "inventory"
    tool_name: str = "query_stock"
    description: str = "根据关键词或物料编码查询库存信息，用于需求澄清时判断是否需要采购"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "keywords": {"type": "string", "description": "搜索关键词"},
            "item_code": {"type": "string", "description": "物料编码"},
            "item_category": {"type": "string", "description": "物料类别"},
            "warehouse_id": {"type": "integer", "description": "仓库ID"},
            "stock_status": {"type": "string", "description": "库存状态"},
            "limit": {"type": "integer", "default": 20},
            "offset": {"type": "integer", "default": 0},
        },
        "required": [],
    }

    timeout: int = 15
    max_retries: int = 3
    cache_ttl: int = 30
    required_permissions: list[str] = ["inventory:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        keywords = params.get("keywords", "")
        item_code = params.get("item_code")
        item_category = params.get("item_category")
        warehouse_id = params.get("warehouse_id")
        stock_status = params.get("stock_status")
        limit = min(params.get("limit", 20), 100)
        offset = params.get("offset", 0)

        logger.info(f"查询库存: keywords={keywords} code={item_code}")

        items = await self._query_stock(
            keywords=keywords,
            item_code=item_code,
            item_category=item_category,
            warehouse_id=warehouse_id,
            stock_status=stock_status,
            limit=limit,
            offset=offset,
        )
        total = await self._count_stock(keywords, item_code, item_category)

        # 汇总统计
        summary = {
            "out_of_stock_count": sum(1 for i in items if i.stock_status == "out_of_stock"),
            "below_safety_count": sum(1 for i in items if i.stock_status == "below_safety"),
            "total_value": sum(float(i.total_value or 0) for i in items),
        }

        result = {
            "items": [
                {
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "item_category": item.item_category,
                    "spec": item.spec,
                    "unit": item.unit,
                    "warehouse_name": item.warehouse_name,
                    "current_stock": float(item.current_stock),
                    "locked_stock": float(item.locked_stock),
                    "available_stock": float(item.available_stock),
                    "safety_stock": float(item.safety_stock),
                    "reorder_point": float(item.reorder_point),
                    "unit_price": float(item.unit_price) if item.unit_price else None,
                    "total_value": float(item.total_value) if item.total_value else 0,
                    "stock_status": item.stock_status,
                    "last_restock_date": str(item.last_restock_date) if item.last_restock_date else None,
                }
                for item in items
            ],
            "total": total,
            "summary": summary,
        }

        return result
```

#### 库存查询时序

```mermaid
sequenceDiagram
    participant SG as RequirementGraph
    participant GW as MCP Gateway
    participant INV as Inventory MCP
    participant DB as MySQL

    SG->>GW: inventory.query_stock(keywords="笔记本电脑")
    GW->>INV: execute(params)

    INV->>DB: SELECT * FROM inventory_stock<br/>WHERE (item_name LIKE '%笔记本电脑%'<br/>   OR spec LIKE '%笔记本电脑%')<br/>AND deleted_at IS NULL<br/>AND tenant_id = ?<br/>ORDER BY stock_status ASC, available_stock ASC<br/>LIMIT 20

    DB-->>INV: ResultSet

    INV->>INV: 计算 summary 统计

    INV-->>GW: StockItems + Summary
    GW-->>SG: ToolResponse
```

---

### 4.2 inventory.get_stock_alert — 库存预警

#### 功能说明

获取库存预警信息，包括缺货、低于安全库存、需要补货、库存过高四种预警类型的物料清单。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "alert_types": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["out_of_stock", "below_safety", "need_reorder", "overstock"]
            },
            "description": "预警类型，默认全部",
            "default": ["out_of_stock", "below_safety", "need_reorder"]
        },
        "warehouse_id": {
            "type": "integer",
            "description": "仓库 ID 筛选"
        },
        "limit": {"type": "integer", "default": 50}
    },
    "required": []
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "alerts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "alert_type": {"type": "string"},
                    "item_code": {"type": "string"},
                    "item_name": {"type": "string"},
                    "available_stock": {"type": "number"},
                    "safety_stock": {"type": "number"},
                    "gap": {"type": "number", "description": "缺口数量"},
                    "warehouse_name": {"type": "string"},
                    "last_restock_date": {"type": "string"}
                }
            }
        },
        "total_alerts": {"type": "integer"},
        "by_type": {
            "type": "object",
            "properties": {
                "out_of_stock": {"type": "integer"},
                "below_safety": {"type": "integer"},
                "need_reorder": {"type": "integer"},
                "overstock": {"type": "integer"}
            }
        }
    }
}
```

#### 实现

```python
@register_mcp_tool
class GetStockAlertTool(BaseMCPTool):
    """库存预警查询"""

    server_name: str = "inventory"
    tool_name: str = "get_stock_alert"
    description: str = "获取库存预警信息，包括缺货、低于安全库存、需要补货的物料"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "alert_types": {
                "type": "array",
                "items": {"type": "string", "enum": ["out_of_stock", "below_safety", "need_reorder", "overstock"]},
                "default": ["out_of_stock", "below_safety", "need_reorder"],
            },
            "warehouse_id": {"type": "integer"},
            "limit": {"type": "integer", "default": 50},
        },
        "required": [],
    }

    timeout: int = 15
    max_retries: int = 3
    cache_ttl: int = 60
    required_permissions: list[str] = ["inventory:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        alert_types = params.get("alert_types", ["out_of_stock", "below_safety", "need_reorder"])
        warehouse_id = params.get("warehouse_id")
        limit = params.get("limit", 50)

        logger.info(f"库存预警查询: types={alert_types}")

        alerts = await self._query_alerts(alert_types, warehouse_id, limit)

        by_type = {"out_of_stock": 0, "below_safety": 0, "need_reorder": 0, "overstock": 0}
        for alert in alerts:
            by_type[alert["alert_type"]] += 1

        return {"alerts": alerts, "total_alerts": len(alerts), "by_type": by_type}
```

---

### 4.3 inventory.query_stock_history — 出入库历史

#### 功能说明

查询指定物料的出入库历史记录，支持按时间范围和交易类型筛选。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "item_code": {
            "type": "string",
            "description": "物料编码"
        },
        "transaction_type": {
            "type": "string",
            "description": "交易类型: inbound/outbound/transfer/adjustment"
        },
        "date_from": {"type": "string", "description": "开始日期 YYYY-MM-DD"},
        "date_to": {"type": "string", "description": "结束日期 YYYY-MM-DD"},
        "limit": {"type": "integer", "default": 20},
        "offset": {"type": "integer", "default": 0}
    },
    "required": ["item_code"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "item_code": {"type": "string"},
        "item_name": {"type": "string"},
        "records": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "transaction_no": {"type": "string"},
                    "transaction_type": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit_price": {"type": "number"},
                    "total_amount": {"type": "number"},
                    "related_order_no": {"type": "string"},
                    "operator_name": {"type": "string"},
                    "created_at": {"type": "string"}
                }
            }
        },
        "total": {"type": "integer"},
        "summary": {
            "type": "object",
            "properties": {
                "total_inbound": {"type": "number"},
                "total_outbound": {"type": "number"},
                "net_change": {"type": "number"}
            }
        }
    }
}
```

---

### 4.4 inventory.get_warehouse_list — 仓库列表

#### 功能说明

获取所有启用的仓库列表，包含基本信息。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "include_inactive": {
            "type": "boolean",
            "default": false,
            "description": "是否包含已停用仓库"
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
        "warehouses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "warehouse_id": {"type": "integer"},
                    "warehouse_code": {"type": "string"},
                    "warehouse_name": {"type": "string"},
                    "warehouse_type": {"type": "string"},
                    "address": {"type": "string"},
                    "contact_name": {"type": "string"},
                    "is_active": {"type": "boolean"},
                    "current_utilization": {"type": "number"}
                }
            }
        },
        "total": {"type": "integer"}
    }
}
```

---

## 5. DTO 定义

```python
# backend/dto/inventory.py

from typing import Optional, List
from pydantic import BaseModel, Field


class StockItemDTO(BaseModel):
    """库存物料"""
    item_code: str = Field(description="物料编码")
    item_name: str = Field(description="物料名称")
    item_category: Optional[str] = Field(default=None, description="物料类别")
    spec: Optional[str] = Field(default=None, description="规格型号")
    unit: str = Field(default="件", description="单位")
    warehouse_name: str = Field(description="仓库名称")
    current_stock: float = Field(description="当前库存")
    locked_stock: float = Field(default=0, description="锁定库存")
    available_stock: float = Field(description="可用库存")
    safety_stock: float = Field(default=0, description="安全库存")
    reorder_point: float = Field(default=0, description="再订购点")
    unit_price: Optional[float] = Field(default=None, description="成本单价")
    total_value: float = Field(default=0, description="库存总值")
    stock_status: str = Field(description="库存状态")
    last_restock_date: Optional[str] = Field(default=None, description="最近入库日期")


class StockQueryResponseDTO(BaseModel):
    """库存查询响应"""
    items: List[StockItemDTO] = Field(description="库存列表")
    total: int = Field(description="总记录数")
    summary: dict = Field(description="汇总统计")


class StockAlertDTO(BaseModel):
    """库存预警"""
    alert_type: str = Field(description="预警类型")
    item_code: str = Field(description="物料编码")
    item_name: str = Field(description="物料名称")
    available_stock: float = Field(description="可用库存")
    safety_stock: float = Field(description="安全库存")
    gap: float = Field(description="缺口数量")
    warehouse_name: str = Field(description="仓库名称")
    last_restock_date: Optional[str] = Field(default=None, description="最近入库日期")


class TransactionRecordDTO(BaseModel):
    """出入库记录"""
    transaction_no: str = Field(description="交易单号")
    transaction_type: str = Field(description="交易类型")
    quantity: float = Field(description="数量")
    unit_price: Optional[float] = Field(default=None, description="单价")
    total_amount: Optional[float] = Field(default=None, description="总金额")
    related_order_no: Optional[str] = Field(default=None, description="关联单据号")
    operator_name: Optional[str] = Field(default=None, description="操作人")
    created_at: str = Field(description="创建时间")


class WarehouseDTO(BaseModel):
    """仓库"""
    warehouse_id: int = Field(description="仓库 ID")
    warehouse_code: str = Field(description="仓库编码")
    warehouse_name: str = Field(description="仓库名称")
    warehouse_type: str = Field(description="仓库类型")
    address: Optional[str] = Field(default=None, description="地址")
    contact_name: Optional[str] = Field(default=None, description="联系人")
    is_active: bool = Field(description="是否启用")
    current_utilization: Optional[float] = Field(default=None, description="利用率")
```

---

## 6. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| 物料编码不存在 | `MCP_INVENTORY_0030` | 返回 "物料不存在" |
| 仓库不存在 | `MCP_INVENTORY_0031` | 返回 "仓库不存在" |
| 无库存预警 | 正常返回 | alerts=[]，total_alerts=0 |
| 无出入库记录 | 正常返回 | records=[] |

---

## 7. 性能要求

| 指标 | 目标值 |
|------|--------|
| query_stock (关键词搜索) | < 500ms |
| get_stock_alert | < 300ms |
| query_stock_history | < 500ms |
| get_warehouse_list | < 100ms |
| 缓存命中率 | > 90% |

---

## 8. AI Coding Constraints

```
1. 所有 Tool 必须继承 BaseMCPTool，使用 @register_mcp_tool 注册。
2. 库存查询使用 FULLTEXT INDEX 进行模糊匹配。
3. stock_status 由数据库计算列生成，Tool 层不可修改。
4. available_stock = current_stock - locked_stock，必须在查询中包含。
5. 预警查询自动按严重程度排序: out_of_stock > below_safety > need_reorder > overstock。
6. 所有数量字段返回 Decimal → float。
7. 日期返回 ISO 8601 格式字符串。
```

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Inventory MCP 设计 |
