# backend/mcp/supplier_mcp.py

from typing import Dict, Any

from loguru import logger

from backend.mcp.base import BaseMCPTool, register_mcp_tool
from backend.repository.supplier_repo import SupplierRepo


@register_mcp_tool
class EvaluateSupplierTool(BaseMCPTool):
    """供应商综合评估"""
    server_name = "supplier"
    tool_name = "evaluate_supplier"
    description = "供应商多维度综合评估"
    timeout = 60
    cache_ttl = 600

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_id": {"type": "integer", "description": "供应商 ID"},
        },
        "required": ["supplier_id"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        supplier_id = params["supplier_id"]
        logger.info(f"Supplier MCP: 评估供应商 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "overall_score": 85.0,
                "dimensions": {
                    "quality": 88.0,
                    "delivery": 82.0,
                    "price": 85.0,
                    "service": 90.0,
                    "compliance": 80.0,
                },
                "risk_level": "low",
                "recommendation": "建议继续合作",
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        # 获取各维度数据
        quality_metrics = await repo.get_quality_metrics(supplier_id)
        delivery_rate = await repo.get_on_time_rate(supplier_id)
        qualifications = await repo.get_qualifications(supplier_id)

        # 质量维度评分
        if quality_metrics:
            total_inspected = sum(m.total_inspected for m in quality_metrics)
            total_passed = sum(m.passed_quantity for m in quality_metrics)
            quality_score = round(total_passed / total_inspected * 100, 1) if total_inspected > 0 else 0.0
        else:
            quality_score = 0.0

        # 交付维度评分（使用按时交付率）
        delivery_score = delivery_rate

        # 价格维度评分（基于报价记录计算平均竞争力）
        quotations = await repo.get_quotations(supplier_id)
        price_score = 80.0  # 默认基准
        if quotations:
            avg_price = sum(float(q.unit_price) for q in quotations) / len(quotations)
            # 价格评分逻辑简化：暂用基准值
            price_score = min(100.0, max(0.0, avg_price))

        # 服务维度（基于交付记录的按时率辅助评估）
        service_score = min(100.0, delivery_rate + 10.0)  # 服务评分略高于交付评分

        # 合规维度（基于资质数量）
        compliance_score = min(100.0, len(qualifications) * 10.0)

        # 加权综合评分（质量 30%, 交付 25%, 价格 20%, 服务 15%, 合规 10%）
        weights = {"quality": 0.30, "delivery": 0.25, "price": 0.20, "service": 0.15, "compliance": 0.10}
        dimensions = {
            "quality": quality_score,
            "delivery": delivery_score,
            "price": price_score,
            "service": service_score,
            "compliance": compliance_score,
        }
        overall_score = round(
            sum(score * weights[dim] for dim, score in dimensions.items()), 1
        )

        # 风险等级
        if overall_score >= 80:
            risk_level = "low"
            recommendation = "建议继续合作"
        elif overall_score >= 60:
            risk_level = "medium"
            recommendation = "建议关注改进"
        else:
            risk_level = "high"
            recommendation = "建议重新评估合作"

        return {
            "supplier_id": supplier_id,
            "supplier_name": supplier.supplier_name,
            "overall_score": overall_score,
            "dimensions": dimensions,
            "risk_level": risk_level,
            "recommendation": recommendation,
        }


@register_mcp_tool
class RankSuppliersTool(BaseMCPTool):
    """供应商排名"""
    server_name = "supplier"
    tool_name = "rank_suppliers"
    description = "供应商排名（按品类/指标）"
    timeout = 60
    cache_ttl = 600

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "category": {"type": "string", "description": "品类"},
            "metric": {"type": "string", "description": "排名指标"},
            "limit": {"type": "integer", "description": "返回条数", "default": 10},
        },
        "required": [],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        logger.info(f"Supplier MCP: 供应商排名 {params}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "category": params.get("category", "全部"),
                "rankings": [],
            }

        repo = SupplierRepo(db)
        category = params.get("category")
        limit = params.get("limit", 10)

        items, total = await repo.get_list(
            category=category,
            page=1,
            page_size=max(limit, total if total else limit),
        )

        # 为每个供应商计算综合评分并排名
        ranked = []
        for s in items:
            on_time_rate = await repo.get_on_time_rate(s.id)
            metrics = await repo.get_quality_metrics(s.id)

            if metrics:
                total_inspected = sum(m.total_inspected for m in metrics)
                total_passed = sum(m.passed_quantity for m in metrics)
                quality = round(total_passed / total_inspected * 100, 1) if total_inspected > 0 else 0.0
            else:
                quality = 0.0

            # 简单加权评分
            score = round(on_time_rate * 0.4 + quality * 0.6, 1)

            ranked.append({
                "supplier_id": s.id,
                "supplier_name": s.supplier_name,
                "category": s.category,
                "score": score,
                "on_time_rate": on_time_rate,
                "quality_rate": quality,
            })

        ranked.sort(key=lambda x: x["score"], reverse=True)
        ranked = ranked[:limit]

        return {
            "category": category or "全部",
            "metric": params.get("metric", "综合评分"),
            "rankings": ranked,
            "total": len(ranked),
        }


@register_mcp_tool
class QueryQualificationsTool(BaseMCPTool):
    """查询供应商资质"""
    server_name = "supplier"
    tool_name = "query_qualifications"
    description = "查询供应商的企业资质信息（合规维度）"
    timeout = 30
    cache_ttl = 3600

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_id": {"type": "integer", "description": "供应商 ID"},
        },
        "required": ["supplier_id"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        supplier_id = params["supplier_id"]
        logger.info(f"Supplier MCP: 查询资质 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "certifications": [],
                "licenses": [],
                "compliance_status": "unknown",
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        qualifications = await repo.get_qualifications(supplier_id)

        certs = []
        licenses = []
        for q in qualifications:
            item = {
                "id": q.id,
                "qualification_name": q.qualification_name,
                "qualification_type": q.qualification_type,
                "issuing_authority": q.issuing_authority,
                "certification_date": q.certification_date.isoformat() if q.certification_date else None,
                "expiry_date": q.expiry_date.isoformat() if q.expiry_date else None,
                "qualification_level": q.qualification_level,
            }
            if q.qualification_type in ("certification", "认证"):
                certs.append(item)
            else:
                licenses.append(item)

        # 合规状态评估
        if len(certs) + len(licenses) == 0:
            compliance_status = "unknown"
        elif len(certs) >= 2:
            compliance_status = "good"
        elif len(certs) >= 1:
            compliance_status = "partial"
        else:
            compliance_status = "insufficient"

        return {
            "supplier_id": supplier_id,
            "supplier_name": supplier.supplier_name,
            "certifications": certs,
            "licenses": licenses,
            "compliance_status": compliance_status,
            "total_qualifications": len(certs) + len(licenses),
        }


@register_mcp_tool
class QueryAfterServiceTool(BaseMCPTool):
    """查询供应商售后服务"""
    server_name = "supplier"
    tool_name = "query_after_service"
    description = "查询供应商的售后服务记录（服务维度）"
    timeout = 30
    cache_ttl = 600

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_id": {"type": "integer", "description": "供应商 ID"},
            "start_date": {"type": "string", "description": "开始日期"},
            "end_date": {"type": "string", "description": "结束日期"},
        },
        "required": ["supplier_id"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        supplier_id = params["supplier_id"]
        logger.info(f"Supplier MCP: 查询售后服务 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "service_records": [],
                "avg_response_time_hours": 0.0,
                "satisfaction_rate": 0.0,
                "total_incidents": 0,
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        # 使用交付记录和质量指标间接评估服务质量
        delivery_records = await repo.get_delivery_records(supplier_id)
        quality_metrics = await repo.get_quality_metrics(supplier_id)
        on_time_rate = await repo.get_on_time_rate(supplier_id)

        # 将交付记录映射为服务记录
        service_records = [
            {
                "id": r.id,
                "order_no": r.order_no,
                "promised_date": r.promised_date.isoformat() if r.promised_date else None,
                "actual_date": r.actual_date.isoformat() if r.actual_date else None,
                "is_on_time": r.is_on_time,
                "delay_days": r.delay_days,
                "service_type": "delivery",
            }
            for r in delivery_records
        ]

        total_complaints = sum(m.complaint_count for m in quality_metrics)
        satisfaction_rate = min(100.0, on_time_rate - total_complaints * 0.5)

        return {
            "supplier_id": supplier_id,
            "supplier_name": supplier.supplier_name,
            "service_records": service_records,
            "avg_response_time_hours": 0.0,  # 待后续细化
            "satisfaction_rate": round(satisfaction_rate, 2),
            "total_incidents": len(delivery_records),
        }
