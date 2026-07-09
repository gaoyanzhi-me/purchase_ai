# 05 Budget MCP — 预算管理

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
严禁新增 Budget MCP Tool（固定 4 个）。
严禁删除 Budget MCP Tool。
严禁修改 Tool 名称（budget.* 保持不变）。
严禁修改 input_schema 和 output_schema。
严禁修改超时和缓存配置。
```

---

## 1. 文档目标

定义 Budget MCP 的完整设计，包括：

- 4 个 Tool 的完整设计（预算校验、预算详情查询、预算使用记录、年度汇总）
- 数据库表结构
- 调用时序图与 DTO 定义

Budget MCP 为 RequirementGraph 提供预算校验能力，确保采购需求在预算范围内。

---

## 2. 功能概述

### 2.1 Tool 清单

| Tool 名称 | 功能 | 调用者 | 缓存 | 超时 |
|----------|------|--------|------|------|
| `budget.check_budget` | 校验预算是否充足 | RequirementGraph | 30s | 15s |
| `budget.query_budget_detail` | 查询部门/年度预算详情 | Dashboard | 120s | 15s |
| `budget.get_budget_usage` | 查询预算使用记录 | Dashboard | 60s | 30s |
| `budget.get_budget_summary` | 年度预算汇总 | Dashboard | 300s | 30s |

---

## 3. 数据库设计

### 3.1 预算主表

```sql
CREATE TABLE budget_master (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    budget_code VARCHAR(32) NOT NULL UNIQUE COMMENT '预算编码: BUD-YYYY-XXXXX',
    budget_year INT NOT NULL COMMENT '预算年度',
    department VARCHAR(64) NOT NULL COMMENT '所属部门',
    department_code VARCHAR(32) COMMENT '部门编码',
    budget_category VARCHAR(64) NOT NULL COMMENT '预算类别: equipment/office_supplies/raw_material/service/travel/training/other',
    budget_item_name VARCHAR(256) NOT NULL COMMENT '预算项目名称',
    budget_total DECIMAL(18,2) NOT NULL COMMENT '预算总额',
    budget_used DECIMAL(18,2) NOT NULL DEFAULT 0 COMMENT '已使用金额',
    budget_frozen DECIMAL(18,2) NOT NULL DEFAULT 0 COMMENT '已冻结金额（已申请未执行）',
    budget_available DECIMAL(18,2) GENERATED ALWAYS AS
        (budget_total - budget_used - budget_frozen) STORED COMMENT '可用预算（计算字段）',
    usage_rate DECIMAL(5,2) GENERATED ALWAYS AS
        (budget_used / NULLIF(budget_total, 0) * 100) STORED COMMENT '使用率（%）',
    budget_status VARCHAR(32) GENERATED ALWAYS AS (
        CASE
            WHEN (budget_total - budget_used - budget_frozen) <= 0 THEN 'exhausted'
            WHEN budget_used / NULLIF(budget_total, 0) >= 0.9 THEN 'warning'
            WHEN budget_used / NULLIF(budget_total, 0) >= 0.7 THEN 'attention'
            ELSE 'normal'
        END
    ) STORED COMMENT '预算状态',
    approver_user_id BIGINT COMMENT '审批人 ID',
    approver_name VARCHAR(64) COMMENT '审批人姓名',
    remarks TEXT COMMENT '备注',
    tenant_id BIGINT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    INDEX idx_budget_year (budget_year),
    INDEX idx_department (department),
    INDEX idx_budget_category (budget_category),
    INDEX idx_budget_status (budget_status),
    INDEX idx_tenant_id (tenant_id),
    UNIQUE KEY uk_year_dept_category (budget_year, department_code, budget_category, tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预算主表';
```

### 3.2 预算使用明细表

```sql
CREATE TABLE budget_usage (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    budget_id BIGINT NOT NULL COMMENT '关联预算 ID',
    budget_code VARCHAR(32) NOT NULL COMMENT '预算编码（冗余）',
    usage_type VARCHAR(32) NOT NULL COMMENT '使用类型: actual_expense/frozen/release/carryover',
    amount DECIMAL(18,2) NOT NULL COMMENT '金额',
    related_order_no VARCHAR(32) COMMENT '关联采购订单号',
    related_contract_no VARCHAR(32) COMMENT '关联合同号',
    description TEXT COMMENT '说明',
    operator_user_id BIGINT COMMENT '操作人 ID',
    operator_name VARCHAR(64) COMMENT '操作人姓名',
    usage_date DATE NOT NULL COMMENT '使用日期',
    tenant_id BIGINT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_budget_id (budget_id),
    INDEX idx_budget_code (budget_code),
    INDEX idx_usage_date (usage_date),
    INDEX idx_related_order_no (related_order_no),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预算使用明细表';
```

---

## 4. Tool 详细设计

### 4.1 budget.check_budget — 校验预算

#### 功能说明

校验指定部门的预算是否足以覆盖预估的采购金额。这是 RequirementGraph 在 context_prepare 阶段的核心调用。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "department": {
            "type": "string",
            "description": "部门名称"
        },
        "budget_category": {
            "type": "string",
            "description": "预算类别: equipment/office_supplies/raw_material/service/travel/training/other"
        },
        "estimated_amount": {
            "type": "number",
            "description": "预估采购金额"
        },
        "budget_year": {
            "type": "integer",
            "description": "预算年度，默认当前年份"
        }
    },
    "required": ["department", "estimated_amount"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "department": {"type": "string"},
        "budget_year": {"type": "integer"},
        "budget_category": {"type": "string"},
        "budget_total": {"type": "number"},
        "budget_used": {"type": "number"},
        "budget_frozen": {"type": "number"},
        "budget_available": {"type": "number"},
        "estimated_amount": {"type": "number"},
        "is_sufficient": {"type": "boolean"},
        "gap": {"type": "number", "description": "缺口金额（不足时为正数）"},
        "usage_rate": {"type": "number", "description": "当前使用率（%）"},
        "budget_status": {"type": "string"},
        "recommendation": {
            "type": "string",
            "description": "建议: proceed/partial/reduce_budget/request_supplement"
        }
    }
}
```

#### 实现伪代码

```python
@register_mcp_tool
class CheckBudgetTool(BaseMCPTool):
    """预算校验"""

    server_name: str = "budget"
    tool_name: str = "check_budget"
    description: str = "校验指定部门的预算是否足以覆盖预估金额，返回预算充足性和建议"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "department": {"type": "string"},
            "budget_category": {"type": "string"},
            "estimated_amount": {"type": "number"},
            "budget_year": {"type": "integer", "description": "预算年度，默认当前"},
        },
        "required": ["department", "estimated_amount"],
    }

    timeout: int = 15
    max_retries: int = 3
    cache_ttl: int = 30
    required_permissions: list[str] = ["budget:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        department = params["department"]
        estimated_amount = float(params["estimated_amount"])
        budget_category = params.get("budget_category")
        budget_year = params.get("budget_year", datetime.now().year)

        logger.info(
            f"预算校验: dept={department} amount={estimated_amount} "
            f"category={budget_category}"
        )

        # 1. 查询匹配的预算记录
        budgets = await self._query_budgets(department, budget_category, budget_year)

        if not budgets:
            raise MCPException(5040, f"未找到部门 {department} 的预算记录")

        # 2. 汇总可用预算
        total_budget = sum(float(b.budget_total) for b in budgets)
        total_used = sum(float(b.budget_used) for b in budgets)
        total_frozen = sum(float(b.budget_frozen) for b in budgets)
        available = total_budget - total_used - total_frozen

        is_sufficient = available >= estimated_amount
        gap = max(0, estimated_amount - available) if not is_sufficient else 0
        usage_rate = (total_used / total_budget * 100) if total_budget > 0 else 0

        # 3. 生成建议
        if is_sufficient:
            if usage_rate >= 70:
                recommendation = "partial"  # 可用但接近上限
            else:
                recommendation = "proceed"  # 预算充足
        else:
            if gap <= total_budget * 0.1:
                recommendation = "reduce_budget"  # 缺口较小，可调整
            else:
                recommendation = "request_supplement"  # 缺口较大，需追加

        result = {
            "department": department,
            "budget_year": budget_year,
            "budget_category": budget_category,
            "budget_total": total_budget,
            "budget_used": total_used,
            "budget_frozen": total_frozen,
            "budget_available": available,
            "estimated_amount": estimated_amount,
            "is_sufficient": is_sufficient,
            "gap": gap,
            "usage_rate": round(usage_rate, 2),
            "budget_status": "warning" if usage_rate >= 90 else ("attention" if usage_rate >= 70 else "normal"),
            "recommendation": recommendation,
        }

        logger.info(
            f"预算校验结果: sufficient={is_sufficient} "
            f"available={available} need={estimated_amount}"
        )
        return result
```

---

### 4.2 budget.query_budget_detail — 查询预算详情

#### 功能说明

查询部门/年度的预算详细信息，包括各预算项目的分配和使用情况。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "department": {"type": "string", "description": "部门名称"},
        "budget_year": {"type": "integer", "description": "预算年度"},
        "budget_code": {"type": "string", "description": "预算编码（精确查询）"}
    },
    "required": []
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "budgets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "budget_code": {"type": "string"},
                    "budget_category": {"type": "string"},
                    "budget_item_name": {"type": "string"},
                    "budget_total": {"type": "number"},
                    "budget_used": {"type": "number"},
                    "budget_frozen": {"type": "number"},
                    "budget_available": {"type": "number"},
                    "usage_rate": {"type": "number"},
                    "budget_status": {"type": "string"}
                }
            }
        },
        "summary": {
            "type": "object",
            "properties": {
                "total_budget": {"type": "number"},
                "total_used": {"type": "number"},
                "total_available": {"type": "number"},
                "overall_usage_rate": {"type": "number"}
            }
        }
    }
}
```

---

### 4.3 budget.get_budget_usage — 预算使用记录

#### 功能说明

查询指定预算项目的使用明细记录，包括实际支出、冻结、释放等操作。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "budget_code": {"type": "string", "description": "预算编码"},
        "usage_type": {"type": "string", "description": "使用类型: actual_expense/frozen/release"},
        "date_from": {"type": "string", "description": "开始日期"},
        "date_to": {"type": "string", "description": "结束日期"},
        "limit": {"type": "integer", "default": 20},
        "offset": {"type": "integer", "default": 0}
    },
    "required": ["budget_code"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "budget_code": {"type": "string"},
        "records": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "usage_type": {"type": "string"},
                    "amount": {"type": "number"},
                    "related_order_no": {"type": "string"},
                    "description": {"type": "string"},
                    "operator_name": {"type": "string"},
                    "usage_date": {"type": "string"}
                }
            }
        },
        "total": {"type": "integer"},
        "summary": {
            "type": "object",
            "properties": {
                "total_actual_expense": {"type": "number"},
                "total_frozen": {"type": "number"},
                "net_used": {"type": "number"}
            }
        }
    }
}
```

---

### 4.4 budget.get_budget_summary — 年度预算汇总

#### 功能说明

获取全公司或指定部门的年度预算汇总，按类别和月份进行聚合统计。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "budget_year": {
            "type": "integer",
            "description": "预算年度，默认当前"
        },
        "department": {
            "type": "string",
            "description": "部门筛选（不传=全公司）"
        },
        "group_by": {
            "type": "string",
            "description": "聚合维度: category/department/monthly",
            "default": "category"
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
        "budget_year": {"type": "integer"},
        "summary": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "group_key": {"type": "string"},
                    "budget_total": {"type": "number"},
                    "budget_used": {"type": "number"},
                    "budget_available": {"type": "number"},
                    "usage_rate": {"type": "number"},
                    "item_count": {"type": "integer"}
                }
            }
        },
        "grand_total": {
            "type": "object",
            "properties": {
                "total_budget": {"type": "number"},
                "total_used": {"type": "number"},
                "total_available": {"type": "number"},
                "overall_usage_rate": {"type": "number"}
            }
        }
    }
}
```

#### 预算校验调用时序

```mermaid
sequenceDiagram
    participant SG as RequirementGraph
    participant GW as MCP Gateway
    participant BUD as Budget MCP
    participant DB as MySQL

    SG->>GW: budget.check_budget(department="IT部门", estimated_amount=425000)

    GW->>BUD: execute(params)

    BUD->>DB: SELECT SUM(budget_total), SUM(budget_used),<br/>SUM(budget_frozen)<br/>FROM budget_master<br/>WHERE department = 'IT部门'<br/>AND budget_year = 2026<br/>AND deleted_at IS NULL

    DB-->>BUD: AggregatedBudget

    BUD->>BUD: 计算: available = total - used - frozen<br/>判断: is_sufficient = available >= 425000<br/>生成: recommendation

    BUD-->>GW: BudgetStatus
    GW-->>SG: ToolResponse

    alt 预算充足
        SG->>SG: 继续需求分析流程
    else 预算不足
        SG->>SG: 生成预算不足提醒<br/>标记为高风险
    end
```

---

## 5. DTO 定义

```python
# backend/dto/budget.py

from typing import Optional, List
from pydantic import BaseModel, Field


class BudgetCheckRequestDTO(BaseModel):
    """预算校验请求"""
    department: str = Field(description="部门名称")
    budget_category: Optional[str] = Field(default=None, description="预算类别")
    estimated_amount: float = Field(description="预估采购金额")
    budget_year: Optional[int] = Field(default=None, description="预算年度")


class BudgetCheckResponseDTO(BaseModel):
    """预算校验响应"""
    department: str = Field(description="部门名称")
    budget_year: int = Field(description="预算年度")
    budget_category: Optional[str] = Field(default=None, description="预算类别")
    budget_total: float = Field(description="预算总额")
    budget_used: float = Field(description="已使用")
    budget_frozen: float = Field(default=0, description="已冻结")
    budget_available: float = Field(description="可用预算")
    estimated_amount: float = Field(description="预估金额")
    is_sufficient: bool = Field(description="是否充足")
    gap: float = Field(default=0, description="缺口金额")
    usage_rate: float = Field(description="使用率（%）")
    budget_status: str = Field(description="预算状态")
    recommendation: str = Field(description="建议: proceed/partial/reduce_budget/request_supplement")


class BudgetDetailDTO(BaseModel):
    """预算详情"""
    budget_code: str = Field(description="预算编码")
    budget_category: str = Field(description="预算类别")
    budget_item_name: str = Field(description="项目名称")
    budget_total: float = Field(description="预算总额")
    budget_used: float = Field(description="已使用")
    budget_frozen: float = Field(default=0, description="已冻结")
    budget_available: float = Field(description="可用")
    usage_rate: float = Field(description="使用率")
    budget_status: str = Field(description="状态")


class BudgetUsageRecordDTO(BaseModel):
    """预算使用记录"""
    usage_type: str = Field(description="类型")
    amount: float = Field(description="金额")
    related_order_no: Optional[str] = Field(default=None, description="关联订单")
    description: Optional[str] = Field(default=None, description="说明")
    operator_name: Optional[str] = Field(default=None, description="操作人")
    usage_date: str = Field(description="日期")


class BudgetSummaryDTO(BaseModel):
    """预算汇总"""
    group_key: str = Field(description="分组键")
    budget_total: float = Field(description="预算总额")
    budget_used: float = Field(description="已使用")
    budget_available: float = Field(description="可用")
    usage_rate: float = Field(description="使用率")
    item_count: int = Field(description="项目数")
```

---

## 6. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| 部门无预算记录 | `MCP_BUDGET_0040` | 返回 "未找到该部门的预算记录" |
| 预算编码不存在 | `MCP_BUDGET_0040` | 返回 "预算记录不存在" |
| estimated_amount 为负数 | `MCP_PARAM_INVALID` | 返回 "预估金额必须为正数" |
| 预算已耗尽 | 正常返回 | is_sufficient=false, recommendation="request_supplement" |

---

## 7. 性能要求

| 指标 | 目标值 |
|------|--------|
| check_budget | < 200ms |
| query_budget_detail | < 300ms |
| get_budget_usage | < 500ms |
| get_budget_summary (全公司) | < 2s |
| 缓存命中率 | > 85% |

---

## 8. AI Coding Constraints

```
1. 所有 Tool 必须继承 BaseMCPTool。
2. 预算校验的 available = budget_total - budget_used - budget_frozen。
3. 金额对比使用 Decimal → float 转换，精度 2 位小数。
4. recommendation 建议值: proceed/partial/reduce_budget/request_supplement。
5. 所有查询必须包含 tenant_id 过滤。
6. 禁止在 Tool 中修改预算数据（只读）。
7. 预算汇总 group_by 支持 category/department/monthly 三种维度。
```

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Budget MCP 设计 |
