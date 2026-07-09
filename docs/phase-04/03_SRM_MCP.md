# 03 SRM MCP — 供应商关系管理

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
严禁新增 SRM MCP Tool（固定 4 个）。
严禁删除 SRM MCP Tool。
严禁修改 Tool 名称（srm.* 保持不变）。
严禁修改 input_schema 和 output_schema。
严禁修改缓存 TTL 配置。
严禁修改超时配置。
```

---

## 1. 文档目标

定义 SRM（Supplier Relationship Management）MCP 的完整设计，包括：

- 4 个 Tool 的完整设计（供应商档案、按品类查询、绩效评分、资质认证）
- 数据库表结构（供应商基本信息、绩效评分、资质认证）
- 调用时序图
- DTO 定义
- 缓存策略与异常处理

SRM MCP 为 SupplierGraph 提供供应商的基础数据查询能力。

---

## 2. 功能概述

### 2.1 定位

```
SupplierGraph
    |
    v
MCP Gateway
    |
    v
SRM MCP (srm.*)
    |
    v
MySQL (supplier_info / supplier_performance / supplier_certification)
```

### 2.2 Tool 清单

| Tool 名称 | 功能 | 调用者 | 缓存 | 超时 |
|----------|------|--------|------|------|
| `srm.get_supplier_profile` | 获取供应商完整档案 | SupplierGraph | 300s | 15s |
| `srm.query_supplier_by_category` | 按品类查询供应商列表 | SupplierGraph | 120s | 30s |
| `srm.get_supplier_performance` | 查询供应商绩效评分 | SupplierGraph | 300s | 30s |
| `srm.get_supplier_certifications` | 查询供应商资质/认证 | SupplierGraph | 600s | 15s |

---

## 3. 数据库设计

### 3.1 供应商基本信息表

```sql
CREATE TABLE supplier_info (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    supplier_code VARCHAR(32) NOT NULL UNIQUE COMMENT '供应商编码，格式: SUP-XXXXX',
    supplier_name VARCHAR(128) NOT NULL COMMENT '供应商名称',
    supplier_name_en VARCHAR(256) COMMENT '英文名称',
    supplier_type VARCHAR(32) NOT NULL COMMENT '供应商类型: manufacturer/distributor/agent/service_provider',
    supplier_status VARCHAR(32) NOT NULL COMMENT '供应商状态: active/inactive/blacklisted/pending_review/probation',
    unified_social_credit_code VARCHAR(32) COMMENT '统一社会信用代码',
    legal_representative VARCHAR(64) COMMENT '法定代表人',
    registered_capital DECIMAL(18,2) COMMENT '注册资本（万元）',
    established_date DATE COMMENT '成立日期',
    company_size VARCHAR(32) COMMENT '企业规模: micro/small/medium/large',
    employee_count INT COMMENT '员工人数',
    annual_revenue DECIMAL(18,2) COMMENT '年营业额（万元）',
    industry_category VARCHAR(64) COMMENT '行业分类',
    website VARCHAR(256) COMMENT '企业网址',
    registered_address TEXT COMMENT '注册地址',
    business_scope TEXT COMMENT '经营范围',
    contact_name VARCHAR(64) COMMENT '联系人姓名',
    contact_phone VARCHAR(32) COMMENT '联系人电话',
    contact_email VARCHAR(128) COMMENT '联系人邮箱',
    cooperation_start_date DATE COMMENT '合作开始日期',
    cooperation_years DECIMAL(4,1) COMMENT '合作年限',
    total_transaction_amount DECIMAL(18,2) DEFAULT 0 COMMENT '累计交易金额',
    total_order_count INT DEFAULT 0 COMMENT '累计订单数',
    average_delivery_days DECIMAL(5,1) COMMENT '平均交货天数',
    quality_issue_rate DECIMAL(5,2) COMMENT '质量问题率（%）',
    on_time_delivery_rate DECIMAL(5,2) COMMENT '按时交货率（%）',
    supplier_level VARCHAR(16) COMMENT '供应商等级: A/B/C/D',
    overall_score DECIMAL(5,2) COMMENT '综合评分（1-100）',
    risk_level VARCHAR(16) COMMENT '风险等级: low/medium/high/critical',
    tags JSON COMMENT '标签（JSON数组）',
    tenant_id BIGINT NOT NULL COMMENT '租户 ID',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    INDEX idx_supplier_code (supplier_code),
    INDEX idx_supplier_status (supplier_status),
    INDEX idx_supplier_type (supplier_type),
    INDEX idx_supplier_level (supplier_level),
    INDEX idx_risk_level (risk_level),
    INDEX idx_overall_score (overall_score),
    INDEX idx_tenant_id (tenant_id),
    FULLTEXT INDEX ft_supplier_name (supplier_name, business_scope)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='供应商基本信息表';
```

### 3.2 供应商品类关联表

```sql
CREATE TABLE supplier_category (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    supplier_id BIGINT NOT NULL COMMENT '供应商 ID',
    supplier_code VARCHAR(32) NOT NULL COMMENT '供应商编码（冗余）',
    category_code VARCHAR(32) NOT NULL COMMENT '品类编码',
    category_name VARCHAR(64) NOT NULL COMMENT '品类名称: IT设备/办公用品/生产原料/服务/其他',
    sub_category VARCHAR(64) COMMENT '子品类',
    is_primary TINYINT(1) DEFAULT 0 COMMENT '是否主营品类',
    qualification_level VARCHAR(16) COMMENT '该品类的资质等级: gold/silver/bronze/basic',
    INDEX idx_supplier_id (supplier_id),
    INDEX idx_category_code (category_code),
    UNIQUE KEY uk_supplier_category (supplier_id, category_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='供应商品类关联表';
```

### 3.3 供应商绩效评分表

```sql
CREATE TABLE supplier_performance (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    supplier_id BIGINT NOT NULL COMMENT '供应商 ID',
    supplier_code VARCHAR(32) NOT NULL COMMENT '供应商编码（冗余）',
    evaluation_period VARCHAR(8) NOT NULL COMMENT '评估周期: YYYY-MM',
    evaluator_user_id BIGINT COMMENT '评估人用户 ID',
    evaluator_name VARCHAR(64) COMMENT '评估人姓名',
    quality_score DECIMAL(5,2) COMMENT '质量评分（1-100）',
    delivery_score DECIMAL(5,2) COMMENT '交付评分（1-100）',
    price_score DECIMAL(5,2) COMMENT '价格评分（1-100）',
    service_score DECIMAL(5,2) COMMENT '服务评分（1-100）',
    compliance_score DECIMAL(5,2) COMMENT '合规评分（1-100）',
    overall_score DECIMAL(5,2) NOT NULL COMMENT '综合评分（加权计算）',
    score_weights JSON COMMENT '评分权重配置',
    evaluation_comment TEXT COMMENT '评估评语',
    improvement_suggestions TEXT COMMENT '改进建议',
    is_archived TINYINT(1) DEFAULT 0 COMMENT '是否归档',
    tenant_id BIGINT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_supplier_id (supplier_id),
    INDEX idx_evaluation_period (evaluation_period),
    UNIQUE KEY uk_supplier_period (supplier_id, evaluation_period),
    INDEX idx_overall_score (overall_score),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='供应商绩效评分表';
```

### 3.4 供应商资质认证表

```sql
CREATE TABLE supplier_certification (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    supplier_id BIGINT NOT NULL COMMENT '供应商 ID',
    supplier_code VARCHAR(32) NOT NULL COMMENT '供应商编码（冗余）',
    cert_name VARCHAR(256) NOT NULL COMMENT '认证名称',
    cert_type VARCHAR(64) NOT NULL COMMENT '认证类型: iso/ccc/ce/rohs/patent/qualification/honor/other',
    cert_number VARCHAR(128) COMMENT '证书编号',
    issuing_authority VARCHAR(256) COMMENT '颁发机构',
    issue_date DATE COMMENT '颁发日期',
    expiry_date DATE COMMENT '到期日期',
    cert_status VARCHAR(32) NOT NULL COMMENT '证书状态: valid/expiring_soon/expired/revoked',
    cert_file_url VARCHAR(512) COMMENT '证书文件 MinIO URL',
    cert_scope TEXT COMMENT '认证范围',
    remarks TEXT COMMENT '备注',
    tenant_id BIGINT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_supplier_id (supplier_id),
    INDEX idx_cert_type (cert_type),
    INDEX idx_cert_status (cert_status),
    INDEX idx_expiry_date (expiry_date),
    INDEX idx_tenant_id (tenant_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='供应商资质认证表';
```

---

## 4. Tool 详细设计

### 4.1 srm.get_supplier_profile — 获取供应商档案

#### 功能说明

根据供应商编码或名称查询供应商的完整档案信息，包括基本信息、关联品类、最近绩效和资质认证摘要。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_code": {
            "type": "string",
            "description": "供应商编码，格式: SUP-XXXXX"
        },
        "supplier_name": {
            "type": "string",
            "description": "供应商名称（模糊匹配，取第一个）"
        },
        "include_details": {
            "type": "boolean",
            "description": "是否包含品类、绩效摘要、资质摘要",
            "default": true
        }
    },
    "oneOf": [
        {"required": ["supplier_code"]},
        {"required": ["supplier_name"]}
    ]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_id": {"type": "integer"},
        "supplier_code": {"type": "string"},
        "supplier_name": {"type": "string"},
        "supplier_type": {"type": "string"},
        "supplier_status": {"type": "string"},
        "supplier_level": {"type": "string"},
        "overall_score": {"type": "number"},
        "risk_level": {"type": "string"},
        "cooperation_years": {"type": "number"},
        "total_transaction_amount": {"type": "number"},
        "total_order_count": {"type": "integer"},
        "on_time_delivery_rate": {"type": "number"},
        "quality_issue_rate": {"type": "number"},
        "contact_name": {"type": "string"},
        "contact_phone": {"type": "string"},
        "contact_email": {"type": "string"},
        "categories": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category_name": {"type": "string"},
                    "sub_category": {"type": "string"},
                    "is_primary": {"type": "boolean"},
                    "qualification_level": {"type": "string"}
                }
            }
        },
        "latest_performance": {
            "type": "object",
            "properties": {
                "evaluation_period": {"type": "string"},
                "quality_score": {"type": "number"},
                "delivery_score": {"type": "number"},
                "overall_score": {"type": "number"}
            }
        },
        "certifications_summary": {
            "type": "object",
            "properties": {
                "total": {"type": "integer"},
                "valid": {"type": "integer"},
                "expiring_soon": {"type": "integer"},
                "expired": {"type": "integer"}
            }
        },
        "tags": {"type": "array", "items": {"type": "string"}}
    }
}
```

#### 实现伪代码

```python
@register_mcp_tool
class GetSupplierProfileTool(BaseMCPTool):
    """获取供应商完整档案"""

    server_name: str = "srm"
    tool_name: str = "get_supplier_profile"
    description: str = "根据供应商编码或名称获取供应商完整档案"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_code": {"type": "string", "description": "供应商编码"},
            "supplier_name": {"type": "string", "description": "供应商名称（模糊匹配）"},
            "include_details": {"type": "boolean", "default": True},
        },
        "oneOf": [
            {"required": ["supplier_code"]},
            {"required": ["supplier_name"]},
        ],
    }

    timeout: int = 15
    max_retries: int = 3
    cache_ttl: int = 300
    required_permissions: list[str] = ["supplier:read"]

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        supplier_code = params.get("supplier_code")
        supplier_name = params.get("supplier_name")
        include_details = params.get("include_details", True)

        logger.info(
            f"查询供应商档案: code={supplier_code} name={supplier_name}"
        )

        # 1. 查询供应商基本信息
        supplier = await self._get_supplier(supplier_code, supplier_name)
        if not supplier:
            raise MCPException(5020, "供应商不存在")

        result = {
            "supplier_id": supplier.id,
            "supplier_code": supplier.supplier_code,
            "supplier_name": supplier.supplier_name,
            "supplier_type": supplier.supplier_type,
            "supplier_status": supplier.supplier_status,
            "supplier_level": supplier.supplier_level,
            "overall_score": float(supplier.overall_score) if supplier.overall_score else None,
            "risk_level": supplier.risk_level,
            "cooperation_years": float(supplier.cooperation_years) if supplier.cooperation_years else 0,
            "total_transaction_amount": float(supplier.total_transaction_amount or 0),
            "total_order_count": supplier.total_order_count or 0,
            "on_time_delivery_rate": float(supplier.on_time_delivery_rate) if supplier.on_time_delivery_rate else None,
            "quality_issue_rate": float(supplier.quality_issue_rate) if supplier.quality_issue_rate else None,
            "contact_name": supplier.contact_name,
            "contact_phone": supplier.contact_phone,
            "contact_email": supplier.contact_email,
            "tags": supplier.tags if isinstance(supplier.tags, list) else [],
        }

        # 2. 查询关联品类
        if include_details:
            categories = await self._get_supplier_categories(supplier.id)
            result["categories"] = [
                {
                    "category_name": cat.category_name,
                    "sub_category": cat.sub_category,
                    "is_primary": bool(cat.is_primary),
                    "qualification_level": cat.qualification_level,
                }
                for cat in categories
            ]

            # 3. 查询最新绩效
            latest_perf = await self._get_latest_performance(supplier.id)
            if latest_perf:
                result["latest_performance"] = {
                    "evaluation_period": latest_perf.evaluation_period,
                    "quality_score": float(latest_perf.quality_score) if latest_perf.quality_score else None,
                    "delivery_score": float(latest_perf.delivery_score) if latest_perf.delivery_score else None,
                    "overall_score": float(latest_perf.overall_score),
                }

            # 4. 查询资质摘要
            cert_summary = await self._get_certification_summary(supplier.id)
            result["certifications_summary"] = cert_summary

        logger.info(f"供应商档案查询成功: {supplier.supplier_code}")
        return result
```

---

### 4.2 srm.query_supplier_by_category — 按品类查询供应商

#### 功能说明

根据品类查询符合条件的供应商列表，支持按供应商等级、评分、风险等级等筛选和排序。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "category_name": {
            "type": "string",
            "description": "品类名称: IT设备/办公用品/生产原料/服务/其他"
        },
        "sub_category": {
            "type": "string",
            "description": "子品类（可选）"
        },
        "supplier_status": {
            "type": "string",
            "description": "供应商状态筛选: active/inactive/probation",
            "default": "active"
        },
        "min_score": {
            "type": "number",
            "description": "最低综合评分（1-100）"
        },
        "supplier_level": {
            "type": "string",
            "description": "供应商等级: A/B/C/D"
        },
        "risk_level": {
            "type": "string",
            "description": "风险等级: low/medium/high"
        },
        "sort_by": {
            "type": "string",
            "description": "排序字段: overall_score/total_transaction_amount/cooperation_years",
            "default": "overall_score"
        },
        "sort_order": {
            "type": "string",
            "description": "排序方向: desc/asc",
            "default": "desc"
        },
        "limit": {
            "type": "integer",
            "description": "最大返回条数",
            "default": 20,
            "minimum": 1,
            "maximum": 100
        }
    },
    "required": ["category_name"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "suppliers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "supplier_id": {"type": "integer"},
                    "supplier_code": {"type": "string"},
                    "supplier_name": {"type": "string"},
                    "supplier_level": {"type": "string"},
                    "overall_score": {"type": "number"},
                    "risk_level": {"type": "string"},
                    "cooperation_years": {"type": "number"},
                    "on_time_delivery_rate": {"type": "number"},
                    "qualification_level": {"type": "string"}
                }
            }
        },
        "total": {"type": "integer"},
        "category_name": {"type": "string"}
    }
}
```

---

### 4.3 srm.get_supplier_performance — 查询供应商绩效

#### 功能说明

查询供应商的历史绩效评分记录，支持指定评估周期范围，返回多维度评分详情和趋势。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_code": {
            "type": "string",
            "description": "供应商编码"
        },
        "period_from": {
            "type": "string",
            "description": "评估周期开始: YYYY-MM"
        },
        "period_to": {
            "type": "string",
            "description": "评估周期结束: YYYY-MM"
        },
        "limit": {
            "type": "integer",
            "description": "最大返回条数",
            "default": 12
        }
    },
    "required": ["supplier_code"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_code": {"type": "string"},
        "supplier_name": {"type": "string"},
        "records": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "evaluation_period": {"type": "string"},
                    "quality_score": {"type": "number"},
                    "delivery_score": {"type": "number"},
                    "price_score": {"type": "number"},
                    "service_score": {"type": "number"},
                    "compliance_score": {"type": "number"},
                    "overall_score": {"type": "number"},
                    "evaluation_comment": {"type": "string"}
                }
            }
        },
        "trend": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "description": "up/stable/down"},
                "change_rate": {"type": "number", "description": "最近6个月评分变化率（%）"}
            }
        }
    }
}
```

---

### 4.4 srm.get_supplier_certifications — 查询供应商资质

#### 功能说明

查询供应商的所有资质认证信息，特别标注即将到期的证书（30天内）。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_code": {
            "type": "string",
            "description": "供应商编码"
        },
        "cert_type": {
            "type": "string",
            "description": "认证类型筛选: iso/ccc/ce/rohs/patent/qualification/honor/other"
        },
        "cert_status": {
            "type": "string",
            "description": "状态筛选: valid/expiring_soon/expired"
        }
    },
    "required": ["supplier_code"]
}
```

#### Output Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_code": {"type": "string"},
        "certifications": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "cert_name": {"type": "string"},
                    "cert_type": {"type": "string"},
                    "cert_number": {"type": "string"},
                    "issuing_authority": {"type": "string"},
                    "issue_date": {"type": "string"},
                    "expiry_date": {"type": "string"},
                    "cert_status": {"type": "string"},
                    "days_until_expiry": {"type": "integer", "description": "距到期天数，负数=已过期"}
                }
            }
        },
        "alerts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "cert_name": {"type": "string"},
                    "alert_type": {"type": "string", "description": "expiring_soon/expired"},
                    "days_remaining": {"type": "integer"},
                    "message": {"type": "string"}
                }
            }
        }
    }
}
```

#### 供应商评估调用时序

```mermaid
sequenceDiagram
    participant SG as SupplierGraph
    participant GW as MCP Gateway
    participant SRM as SRM MCP
    participant SUP as Supplier MCP
    participant DB as MySQL

    SG->>SG: 用户选择供应商评估场景

    SG->>GW: batch_call([
    <br/>  srm.query_supplier_by_category("IT设备"),
    <br/>  srm.get_supplier_profile("SUP-00123"),
    <br/>  srm.get_supplier_performance("SUP-00123")
    <br/>])

    par 并行查询
        GW->>SRM: query_supplier_by_category
        SRM->>DB: SELECT si.*, sc.qualification_level<br/>FROM supplier_info si<br/>JOIN supplier_category sc<br/>WHERE sc.category_name = 'IT设备'<br/>ORDER BY si.overall_score DESC
        DB-->>SRM: SupplierList (15 rows)
        SRM-->>GW: 15 suppliers
    and
        GW->>SRM: get_supplier_profile
        SRM->>DB: SELECT * FROM supplier_info<br/>WHERE supplier_code = 'SUP-00123'
        DB-->>SRM: SupplierProfile
        SRM->>DB: SELECT * FROM supplier_category<br/>WHERE supplier_id = 123
        DB-->>SRM: Categories
        SRM->>DB: SELECT * FROM supplier_performance<br/>WHERE supplier_id = 123<br/>ORDER BY evaluation_period DESC LIMIT 1
        DB-->>SRM: LatestPerformance
        SRM-->>GW: FullProfile
    and
        GW->>SRM: get_supplier_performance
        SRM->>DB: SELECT * FROM supplier_performance<br/>WHERE supplier_id = 123<br/>ORDER BY evaluation_period DESC LIMIT 12
        DB-->>SRM: PerformanceHistory (12 rows)
        SRM-->>GW: PerformanceHistory
    end

    GW-->>SG: [SupplierList, Profile, Performance]

    SG->>GW: supplier.evaluate_supplier(supplier_code="SUP-00123")
    GW->>SUP: 执行综合评估
    SUP->>SUP: 多维度评分计算
    SUP-->>GW: EvaluationResult

    GW-->>SG: Complete Assessment
```

---

## 5. DTO 定义

```python
# backend/dto/srm.py

from typing import Optional, List
from pydantic import BaseModel, Field


class SupplierCategoryDTO(BaseModel):
    """供应商品类"""
    category_name: str = Field(description="品类名称")
    sub_category: Optional[str] = Field(default=None, description="子品类")
    is_primary: bool = Field(default=False, description="是否主营品类")
    qualification_level: Optional[str] = Field(default=None, description="资质等级")


class LatestPerformanceDTO(BaseModel):
    """最新绩效摘要"""
    evaluation_period: str = Field(description="评估周期")
    quality_score: Optional[float] = Field(default=None, description="质量评分")
    delivery_score: Optional[float] = Field(default=None, description="交付评分")
    overall_score: float = Field(description="综合评分")


class CertificationSummaryDTO(BaseModel):
    """资质认证摘要"""
    total: int = Field(description="认证总数")
    valid: int = Field(description="有效认证数")
    expiring_soon: int = Field(description="即将到期数")
    expired: int = Field(description="已过期数")


class SupplierProfileDTO(BaseModel):
    """供应商档案"""
    supplier_id: int = Field(description="供应商 ID")
    supplier_code: str = Field(description="供应商编码")
    supplier_name: str = Field(description="供应商名称")
    supplier_type: str = Field(description="供应商类型")
    supplier_status: str = Field(description="供应商状态")
    supplier_level: Optional[str] = Field(default=None, description="等级")
    overall_score: Optional[float] = Field(default=None, description="综合评分")
    risk_level: Optional[str] = Field(default=None, description="风险等级")
    cooperation_years: float = Field(default=0, description="合作年限")
    total_transaction_amount: float = Field(default=0, description="累计交易金额")
    total_order_count: int = Field(default=0, description="累计订单数")
    on_time_delivery_rate: Optional[float] = Field(default=None, description="按时交货率")
    quality_issue_rate: Optional[float] = Field(default=None, description="质量问题率")
    contact_name: Optional[str] = Field(default=None, description="联系人")
    contact_phone: Optional[str] = Field(default=None, description="联系电话")
    contact_email: Optional[str] = Field(default=None, description="联系邮箱")
    categories: Optional[List[SupplierCategoryDTO]] = Field(default=None, description="关联品类")
    latest_performance: Optional[LatestPerformanceDTO] = Field(default=None, description="最新绩效")
    certifications_summary: Optional[CertificationSummaryDTO] = Field(default=None, description="资质摘要")
    tags: List[str] = Field(default_factory=list, description="标签")


class SupplierListItemDTO(BaseModel):
    """供应商列表项"""
    supplier_id: int = Field(description="供应商 ID")
    supplier_code: str = Field(description="供应商编码")
    supplier_name: str = Field(description="供应商名称")
    supplier_level: Optional[str] = Field(default=None, description="等级")
    overall_score: Optional[float] = Field(default=None, description="综合评分")
    risk_level: Optional[str] = Field(default=None, description="风险等级")
    cooperation_years: float = Field(description="合作年限")
    on_time_delivery_rate: Optional[float] = Field(default=None, description="按时交货率")
    qualification_level: Optional[str] = Field(default=None, description="品类资质等级")


class PerformanceRecordDTO(BaseModel):
    """绩效评分记录"""
    evaluation_period: str = Field(description="评估周期")
    quality_score: Optional[float] = Field(default=None, description="质量评分")
    delivery_score: Optional[float] = Field(default=None, description="交付评分")
    price_score: Optional[float] = Field(default=None, description="价格评分")
    service_score: Optional[float] = Field(default=None, description="服务评分")
    compliance_score: Optional[float] = Field(default=None, description="合规评分")
    overall_score: float = Field(description="综合评分")
    evaluation_comment: Optional[str] = Field(default=None, description="评估评语")


class CertificationDTO(BaseModel):
    """资质认证"""
    cert_name: str = Field(description="认证名称")
    cert_type: str = Field(description="认证类型")
    cert_number: Optional[str] = Field(default=None, description="证书编号")
    issuing_authority: Optional[str] = Field(default=None, description="颁发机构")
    issue_date: Optional[str] = Field(default=None, description="颁发日期")
    expiry_date: Optional[str] = Field(default=None, description="到期日期")
    cert_status: str = Field(description="证书状态")
    days_until_expiry: int = Field(description="距到期天数")
```

---

## 6. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| 供应商编码不存在 | `MCP_SRM_0020` | 返回 "供应商不存在" |
| 按名称查询匹配多条 | 自动选择 | 按评分最高的返回 |
| 绩效记录为空 | 正常返回 | records=[]，trend=None |
| 品类无供应商 | 正常返回 | suppliers=[]，total=0 |
| 认证即将到期 | 正常返回 | alerts 数组包含预警信息 |

---

## 7. 性能要求

| 指标 | 目标值 |
|------|--------|
| get_supplier_profile (含详情) | < 500ms |
| query_supplier_by_category | < 800ms |
| get_supplier_performance (12条) | < 300ms |
| get_supplier_certifications | < 200ms |
| 缓存命中率 | > 85% |

---

## 8. AI Coding Constraints

```
1. 所有 SRM MCP Tool 必须继承 BaseMCPTool。
2. 所有查询必须包含 deleted_at IS NULL 和 tenant_id 过滤。
3. 供应商查询优先使用 supplier_code 精确匹配。
4. 资质查询必须计算 days_until_expiry 字段。
5. 绩效查询必须按 evaluation_period DESC 排序。
6. 所有金额返回 float 类型，日期返回 ISO 8601 字符串。
7. 禁止在 MCP Tool 中包含业务编排逻辑。
```

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 SRM MCP 设计 |
