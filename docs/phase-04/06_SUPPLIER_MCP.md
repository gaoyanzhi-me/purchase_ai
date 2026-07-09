# 06 Supplier MCP — 供应商综合评估

> **文档版本:** v1.0
>
> **所属阶段:** Phase 04 — MCP Platform
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / Phase 03 全部文档 / 01_MCP_ARCHITECTURE.md / 03_SRM_MCP.md
>
> **冻结原则:** 本文档定义的 4 个 Tool、input_schema / output_schema、评估算法不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Supplier MCP Tool（固定 4 个）。
严禁删除 Supplier MCP Tool。
严禁修改 Tool 名称（supplier.* 保持不变）。
严禁修改评估算法和评分权重配置。
严禁修改 input_schema 和 output_schema。
```

---

## 1. 文档目标

定义 Supplier MCP 的完整设计，包括：

- 4 个 Tool 的完整设计（综合评估、排名、风险分析、横向对比）
- 多维度评估算法与权重配置
- 缓存策略（Redis）
- DTO 定义与异常处理

Supplier MCP 是供应商评估的核心引擎，为 SupplierGraph 提供多维度评分、排名和风险分析能力。它是 7 个 MCP 中唯一的计算型 MCP，数据源为 MySQL 基础数据 + Redis 缓存。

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
Supplier MCP (supplier.*)
    |
    +---> MySQL (supplier_info / supplier_performance / purchase_order)
    +---> Redis (评估结果缓存)
```

### 2.2 Tool 清单

| Tool 名称 | 功能 | 调用者 | 缓存 | 超时 |
|----------|------|--------|------|------|
| `supplier.evaluate_supplier` | 供应商综合评估（多维度评分） | SupplierGraph | 600s | 60s |
| `supplier.rank_suppliers` | 供应商排名（按品类/指标） | SupplierGraph | 600s | 60s |
| `supplier.get_supplier_risk` | 供应商风险评估 | SupplierGraph | 300s | 30s |
| `supplier.compare_suppliers` | 供应商横向对比分析 | SupplierGraph | 300s | 60s |

---

## 3. 评估算法设计

### 3.1 多维度评分体系

Supplier MCP 对供应商进行五维度综合评分：

| 维度 | 权重 | 评分来源 | 数据字段 |
|------|------|---------|---------|
| 质量 (Quality) | 30% | 绩效表中的 quality_score | supplier_performance.quality_score |
| 交付 (Delivery) | 25% | 按时交货率 | supplier_info.on_time_delivery_rate |
| 价格 (Price) | 20% | 与市场均价对比 | purchase_order 统计 |
| 服务 (Service) | 15% | 绩效表中的 service_score | supplier_performance.service_score |
| 合规 (Compliance) | 10% | 资质完整度 + 合规评分 | supplier_certification + supplier_performance.compliance_score |

### 3.2 综合评分公式

```python
# 综合评分 = Σ (维度评分 × 权重)
overall_score = (
    quality_score * 0.30 +
    delivery_score * 0.25 +
    price_score * 0.20 +
    service_score * 0.15 +
    compliance_score * 0.10
)
```

### 3.3 供应商等级映射

| 综合评分范围 | 等级 | 含义 |
|------------|------|------|
| 90 - 100 | A | 优秀供应商，优先合作 |
| 75 - 89 | B | 良好供应商，正常合作 |
| 60 - 74 | C | 合格供应商，需关注 |
| 0 - 59 | D | 待改进供应商，限制合作 |

### 3.4 风险等级评估

```python
# 风险评分 = 基于以下因子计算
risk_factors = {
    "quality_issues": quality_issue_rate * 0.30,       # 质量问题率
    "delivery_delay": (1 - on_time_delivery_rate) * 0.25,  # 延迟交付率
    "cert_expiring": expiring_cert_count / total_cert_count * 0.20,  # 证书到期比例
    "score_trend": score_downtrend * 0.15,              # 评分下降趋势
    "compliance_issues": non_compliance_count * 0.10,   # 合规问题
}

risk_score = sum(risk_factors.values()) * 100

# 风险等级
if risk_score <= 20:    risk_level = "low"
elif risk_score <= 50:  risk_level = "medium"
elif risk_score <= 75:  risk_level = "high"
else:                   risk_level = "critical"
```

---

## 4. Tool 详细设计

### 4.1 supplier.evaluate_supplier — 综合评估

#### 功能说明

对指定供应商进行完整的多维度综合评估，返回各维度评分、综合评分、等级和详细的评估报告。这是 SupplierGraph 最核心的 Tool。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_code": {
            "type": "string",
            "description": "供应商编码"
        },
        "evaluation_period": {
            "type": "string",
            "description": "评估周期 YYYY-MM，默认最近一个月"
        },
        "include_details": {
            "type": "boolean",
            "default": true,
            "description": "是否包含详细评估报告"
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
        "evaluation_period": {"type": "string"},
        "overall_score": {
            "type": "number",
            "description": "综合评分（0-100）"
        },
        "supplier_level": {
            "type": "string",
            "description": "等级: A/B/C/D"
        },
        "dimension_scores": {
            "type": "object",
            "properties": {
                "quality": {
                    "type": "object",
                    "properties": {
                        "score": {"type": "number"},
                        "weight": {"type": "number"},
                        "weighted_score": {"type": "number"},
                        "details": {"type": "string"}
                    }
                },
                "delivery": {
                    "type": "object",
                    "properties": {
                        "score": {"type": "number"},
                        "weight": {"type": "number"},
                        "weighted_score": {"type": "number"},
                        "on_time_rate": {"type": "number"},
                        "avg_delivery_days": {"type": "number"}
                    }
                },
                "price": {
                    "type": "object",
                    "properties": {
                        "score": {"type": "number"},
                        "weight": {"type": "number"},
                        "weighted_score": {"type": "number"},
                        "price_competitiveness": {"type": "string"}
                    }
                },
                "service": {
                    "type": "object",
                    "properties": {
                        "score": {"type": "number"},
                        "weight": {"type": "number"},
                        "weighted_score": {"type": "number"}
                    }
                },
                "compliance": {
                    "type": "object",
                    "properties": {
                        "score": {"type": "number"},
                        "weight": {"type": "number"},
                        "weighted_score": {"type": "number"},
                        "cert_completeness": {"type": "number"}
                    }
                }
            }
        },
        "risk_assessment": {
            "type": "object",
            "properties": {
                "risk_level": {"type": "string"},
                "risk_score": {"type": "number"},
                "risk_factors": {"type": "array"}
            }
        },
        "trend": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "description": "up/stable/down"},
                "previous_score": {"type": "number"},
                "change": {"type": "number"},
                "change_rate": {"type": "number"}
            }
        },
        "strengths": {
            "type": "array",
            "items": {"type": "string"},
            "description": "优势项"
        },
        "weaknesses": {
            "type": "array",
            "items": {"type": "string"},
            "description": "待改进项"
        },
        "recommendation": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "description": "preferred/recommended/cautious/not_recommended"},
                "reason": {"type": "string"}
            }
        }
    }
}
```

#### 实现伪代码

```python
@register_mcp_tool
class EvaluateSupplierTool(BaseMCPTool):
    """供应商综合评估"""

    server_name: str = "supplier"
    tool_name: str = "evaluate_supplier"
    description: str = "对供应商进行多维度综合评估，返回评分、等级、风险和建议"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_code": {"type": "string"},
            "evaluation_period": {"type": "string"},
            "include_details": {"type": "boolean", "default": True},
        },
        "required": ["supplier_code"],
    }

    timeout: int = 60
    max_retries: int = 3
    cache_ttl: int = 600
    required_permissions: list[str] = ["supplier:read"]

    # 评分权重配置（固定不可修改）
    WEIGHTS: Dict[str, float] = {
        "quality": 0.30,
        "delivery": 0.25,
        "price": 0.20,
        "service": 0.15,
        "compliance": 0.10,
    }

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        supplier_code = params["supplier_code"]
        include_details = params.get("include_details", True)

        logger.info(f"供应商综合评估: code={supplier_code}")

        # 1. 获取供应商基础数据 + 最新绩效
        supplier = await self._get_supplier(supplier_code)
        if not supplier:
            raise MCPException(5050, f"供应商不存在: {supplier_code}")

        perf = await self._get_latest_performance(supplier.id)
        prev_perf = await self._get_previous_performance(supplier.id)
        price_data = await self._get_price_competitiveness(supplier.id, supplier.supplier_name)
        cert_status = await self._get_certification_status(supplier.id)

        # 2. 计算各维度评分
        quality_score = perf.quality_score if perf else 75.0
        delivery_score = (
            float(supplier.on_time_delivery_rate) if supplier.on_time_delivery_rate else 75.0
        )
        price_score = price_data.get("score", 75.0)
        service_score = perf.service_score if perf else 75.0
        compliance_score = self._calc_compliance_score(perf, cert_status)

        # 3. 加权计算综合评分
        weighted_scores = {
            "quality": quality_score * self.WEIGHTS["quality"],
            "delivery": delivery_score * self.WEIGHTS["delivery"],
            "price": price_score * self.WEIGHTS["price"],
            "service": service_score * self.WEIGHTS["service"],
            "compliance": compliance_score * self.WEIGHTS["compliance"],
        }
        overall_score = round(sum(weighted_scores.values()), 2)

        # 4. 确定等级
        level = self._determine_level(overall_score)

        # 5. 风险评估
        risk = await self._assess_risk(supplier, perf, cert_status)

        # 6. 趋势分析
        trend = self._calc_trend(overall_score, prev_perf)

        # 7. 优势与待改进
        strengths, weaknesses = self._identify_sw(
            quality_score, delivery_score, price_score,
            service_score, compliance_score,
        )

        # 8. 建议
        recommendation = self._make_recommendation(level, risk, trend)

        result = {
            "supplier_code": supplier_code,
            "supplier_name": supplier.supplier_name,
            "evaluation_period": perf.evaluation_period if perf else "N/A",
            "overall_score": overall_score,
            "supplier_level": level,
            "dimension_scores": {
                "quality": {"score": quality_score, "weight": self.WEIGHTS["quality"], "weighted_score": round(weighted_scores["quality"], 2), "details": f"绩效质量评分 {quality_score}"},
                "delivery": {"score": delivery_score, "weight": self.WEIGHTS["delivery"], "weighted_score": round(weighted_scores["delivery"], 2), "on_time_rate": float(supplier.on_time_delivery_rate or 0), "avg_delivery_days": float(supplier.average_delivery_days or 0)},
                "price": {"score": price_score, "weight": self.WEIGHTS["price"], "weighted_score": round(weighted_scores["price"], 2), "price_competitiveness": price_data.get("level", "average")},
                "service": {"score": service_score, "weight": self.WEIGHTS["service"], "weighted_score": round(weighted_scores["service"], 2)},
                "compliance": {"score": compliance_score, "weight": self.WEIGHTS["compliance"], "weighted_score": round(weighted_scores["compliance"], 2), "cert_completeness": cert_status.get("completeness", 100)},
            },
            "risk_assessment": risk,
            "trend": trend,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendation": recommendation,
        }

        logger.info(f"供应商评估完成: {supplier_code} level={level} score={overall_score}")
        return result

    def _determine_level(self, score: float) -> str:
        if score >= 90: return "A"
        elif score >= 75: return "B"
        elif score >= 60: return "C"
        else: return "D"

    def _make_recommendation(self, level: str, risk: dict, trend: dict) -> dict:
        if level == "A" and risk["risk_level"] == "low":
            return {"action": "preferred", "reason": "综合表现优秀，风险低，推荐优先合作"}
        elif level in ("A", "B") and risk["risk_level"] in ("low", "medium"):
            return {"action": "recommended", "reason": "综合表现良好，可正常合作"}
        elif level == "C" or risk["risk_level"] == "high":
            return {"action": "cautious", "reason": "存在一定风险，建议谨慎合作并加强监管"}
        else:
            return {"action": "not_recommended", "reason": "综合表现差或风险高，不建议新合作"}
```

---

### 4.2 supplier.rank_suppliers — 供应商排名

#### 功能说明

对指定品类的供应商按指定指标进行排名，返回排序后的供应商列表。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "category_name": {
            "type": "string",
            "description": "品类名称"
        },
        "rank_by": {
            "type": "string",
            "description": "排名依据: overall_score/quality/delivery/price/service",
            "default": "overall_score"
        },
        "limit": {
            "type": "integer",
            "default": 10,
            "minimum": 1,
            "maximum": 50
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
        "category_name": {"type": "string"},
        "rank_by": {"type": "string"},
        "rankings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rank": {"type": "integer"},
                    "supplier_code": {"type": "string"},
                    "supplier_name": {"type": "string"},
                    "overall_score": {"type": "number"},
                    "supplier_level": {"type": "string"},
                    "risk_level": {"type": "string"},
                    "price_competitiveness": {"type": "string"},
                    "key_strength": {"type": "string"}
                }
            }
        },
        "generated_at": {"type": "string"}
    }
}
```

---

### 4.3 supplier.get_supplier_risk — 风险评估

#### 功能说明

对指定供应商进行全面的风险评估，包括质量风险、交付风险、合规风险、财务风险等维度。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_code": {
            "type": "string",
            "description": "供应商编码"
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
        "overall_risk_level": {
            "type": "string",
            "description": "综合风险等级: low/medium/high/critical"
        },
        "overall_risk_score": {
            "type": "number",
            "description": "风险评分（0-100，越高越危险）"
        },
        "risk_factors": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "factor": {"type": "string", "description": "风险因子"},
                    "category": {"type": "string", "description": "quality/delivery/compliance/financial"},
                    "severity": {"type": "string", "description": "low/medium/high/critical"},
                    "score_impact": {"type": "number", "description": "对总分的影响"},
                    "detail": {"type": "string", "description": "详细说明"},
                    "mitigation": {"type": "string", "description": "缓解建议"}
                }
            }
        },
        "historical_risk_trend": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "period": {"type": "string"},
                    "risk_score": {"type": "number"}
                }
            }
        }
    }
}
```

---

### 4.4 supplier.compare_suppliers — 横向对比

#### 功能说明

对 2-5 个供应商进行横向对比分析，从质量、交付、价格、服务、合规等维度并排对比。

#### Input Schema

```json
{
    "type": "object",
    "properties": {
        "supplier_codes": {
            "type": "array",
            "items": {"type": "string"},
            "description": "供应商编码列表（2-5个）",
            "minItems": 2,
            "maxItems": 5
        },
        "compare_dimensions": {
            "type": "array",
            "items": {"type": "string", "enum": ["quality", "delivery", "price", "service", "compliance"]},
            "description": "对比维度，默认全部",
            "default": ["quality", "delivery", "price", "service", "compliance"]
        }
    },
    "required": ["supplier_codes"]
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
                    "supplier_code": {"type": "string"},
                    "supplier_name": {"type": "string"},
                    "supplier_level": {"type": "string"},
                    "overall_score": {"type": "number"},
                    "dimension_scores": {
                        "type": "object",
                        "properties": {
                            "quality": {"type": "number"},
                            "delivery": {"type": "number"},
                            "price": {"type": "number"},
                            "service": {"type": "number"},
                            "compliance": {"type": "number"}
                        }
                    }
                }
            }
        },
        "comparison_matrix": {
            "type": "object",
            "description": "对比矩阵: {dimension: {supplier_code: score}}",
            "additionalProperties": {
                "type": "object",
                "additionalProperties": {"type": "number"}
            }
        },
        "best_in_dimension": {
            "type": "object",
            "properties": {
                "quality": {"type": "string"},
                "delivery": {"type": "string"},
                "price": {"type": "string"},
                "service": {"type": "string"},
                "compliance": {"type": "string"}
            }
        },
        "ranking": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rank": {"type": "integer"},
                    "supplier_code": {"type": "string"},
                    "supplier_name": {"type": "string"},
                    "overall_score": {"type": "number"}
                }
            }
        },
        "recommendation": {
            "type": "string",
            "description": "综合推荐结果"
        }
    }
}
```

#### 供应商评估全流程时序

```mermaid
sequenceDiagram
    participant SG as SupplierGraph
    participant GW as MCP Gateway
    participant SRM as SRM MCP
    participant SUP as Supplier MCP
    participant DB as MySQL
    participant RD as Redis

    Note over SG: 用户触发供应商评估

    SG->>GW: 1. srm.query_supplier_by_category("IT设备")
    GW->>SRM: execute
    SRM->>DB: SELECT * FROM supplier_info si<br/>JOIN supplier_category sc<br/>WHERE sc.category_name = 'IT设备'
    DB-->>SRM: SupplierList
    SRM-->>GW: 15 suppliers

    SG->>GW: 2. supplier.evaluate_supplier("SUP-00123")
    GW->>RD: 检查缓存 evaluate:SUP-00123
    alt 缓存命中
        RD-->>GW: CachedResult
    else 缓存未命中
        GW->>SUP: execute
        SUP->>DB: SELECT * FROM supplier_info<br/>WHERE supplier_code = 'SUP-00123'
        DB-->>SUP: Supplier
        SUP->>DB: SELECT * FROM supplier_performance<br/>WHERE supplier_id = 123<br/>ORDER BY evaluation_period DESC LIMIT 2
        DB-->>SUP: PerformanceHistory
        SUP->>DB: SELECT AVG(unit_price) FROM purchase_order_item<br/>WHERE item_category = 'IT设备'
        DB-->>SUP: MarketAvgPrice
        SUP->>DB: SELECT * FROM supplier_certification<br/>WHERE supplier_id = 123
        DB-->>SUP: Certifications
        SUP->>SUP: 五维度加权评分
        SUP->>SUP: 风险等级评估
        SUP->>SUP: 趋势分析
        SUP->>RD: SET evaluate:SUP-00123 TTL 600s
    end
    SUP-->>GW: EvaluationResult
    GW-->>SG: Full Evaluation

    SG->>GW: 3. supplier.compare_suppliers(["SUP-00123","SUP-00456","SUP-00789"])
    GW->>SUP: execute
    SUP->>SUP: 并行评估 3 个供应商
    SUP->>SUP: 构建对比矩阵
    SUP-->>GW: ComparisonResult
    GW-->>SG: Complete Analysis
```

---

## 5. Redis 缓存策略

### 5.1 缓存结构

| Cache Key | Value | TTL | 说明 |
|-----------|-------|-----|------|
| `supplier:eval:{supplier_code}` | 评估结果 JSON | 600s | 供应商评估缓存 |
| `supplier:rank:{category_name}:{rank_by}` | 排名列表 JSON | 600s | 品类排名缓存 |
| `supplier:risk:{supplier_code}` | 风险报告 JSON | 300s | 风险评估缓存 |
| `supplier:compare:{codes_md5}` | 对比结果 JSON | 300s | 对比分析缓存 |

### 5.2 缓存失效

当以下事件发生时，使相关缓存失效：

- 供应商绩效数据更新 → 清除该供应商所有缓存
- 供应商基本信息变更 → 清除该供应商所有缓存
- 新订单创建 → 清除排名和对比缓存

---

## 6. DTO 定义

```python
# backend/dto/supplier_evaluation.py

from typing import Optional, List, Dict
from pydantic import BaseModel, Field


class DimensionScoreDTO(BaseModel):
    """维度评分"""
    score: float = Field(description="原始评分")
    weight: float = Field(description="权重")
    weighted_score: float = Field(description="加权后评分")


class RiskFactorDTO(BaseModel):
    """风险因子"""
    factor: str = Field(description="风险因子")
    category: str = Field(description="类别")
    severity: str = Field(description="严重程度")
    score_impact: float = Field(description="影响分数")
    detail: str = Field(description="详细说明")
    mitigation: str = Field(description="缓解建议")


class EvaluationResultDTO(BaseModel):
    """供应商评估结果"""
    supplier_code: str = Field(description="供应商编码")
    supplier_name: str = Field(description="供应商名称")
    evaluation_period: str = Field(description="评估周期")
    overall_score: float = Field(description="综合评分")
    supplier_level: str = Field(description="等级")
    dimension_scores: Dict[str, Dict] = Field(description="各维度评分详情")
    risk_assessment: Dict = Field(description="风险评估")
    trend: Dict = Field(description="趋势分析")
    strengths: List[str] = Field(description="优势项")
    weaknesses: List[str] = Field(description="待改进项")
    recommendation: Dict = Field(description="建议")


class SupplierRankItemDTO(BaseModel):
    """排名项"""
    rank: int = Field(description="排名")
    supplier_code: str = Field(description="供应商编码")
    supplier_name: str = Field(description="供应商名称")
    overall_score: float = Field(description="综合评分")
    supplier_level: str = Field(description="等级")
    risk_level: str = Field(description="风险等级")


class CompareSupplierDTO(BaseModel):
    """对比供应商"""
    supplier_code: str = Field(description="供应商编码")
    supplier_name: str = Field(description="供应商名称")
    supplier_level: str = Field(description="等级")
    overall_score: float = Field(description="综合评分")
    dimension_scores: Dict[str, float] = Field(description="各维度评分")
```

---

## 7. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| 供应商编码不存在 | `MCP_SUPPLIER_0050` | 返回 "供应商不存在" |
| 绩效数据为空 | 降级处理 | 使用默认评分 75.0 |
| 价格数据缺失 | 降级处理 | 使用品类均价作为基准 |
| 对比供应商数不足 | `MCP_PARAM_INVALID` | 返回 "至少需要2个供应商" |
| 评估计算超时 | `MCP_TIMEOUT` | 重试 3 次 → 返回降级结果 |

---

## 8. 性能要求

| 指标 | 目标值 |
|------|--------|
| evaluate_supplier (缓存命中) | < 50ms |
| evaluate_supplier (缓存未命中) | < 5s |
| rank_suppliers (10个) | < 3s |
| compare_suppliers (3个) | < 5s |
| get_supplier_risk | < 2s |
| 缓存命中率 | > 80% |

---

## 9. AI Coding Constraints

```
1. 评估算法权重固定不可修改: quality=0.30/delivery=0.25/price=0.20/service=0.15/compliance=0.10。
2. 等级判定: A(90-100), B(75-89), C(60-74), D(0-59)。
3. 所有计算型 Tool 优先读取 Redis 缓存，未命中再计算。
4. 绩效数据缺失时使用默认评分 75.0（中等水平）。
5. 风险评分公式不可修改。
6. compare_suppliers 最多支持 5 个供应商同时对比。
7. 所有评分结果保留 2 位小数。
8. 评估结果必须缓存到 Redis，TTL=600s。
```

---

## 10. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Supplier MCP 设计 |
