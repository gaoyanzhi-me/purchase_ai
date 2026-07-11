# backend/mcp/srm_mcp.py

from typing import Dict, Any

from loguru import logger

from backend.mcp.base import BaseMCPTool, register_mcp_tool
from backend.repository.supplier_repo import SupplierRepo


@register_mcp_tool
class QuerySupplierTool(BaseMCPTool):
    """查询供应商基本信息"""
    server_name = "srm"
    tool_name = "query_supplier"
    description = "根据供应商 ID 查询基本信息"
    timeout = 15
    cache_ttl = 300

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_id": {"type": "integer", "description": "供应商 ID"},
        },
        "required": ["supplier_id"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        supplier_id = params["supplier_id"]
        logger.info(f"SRM MCP: 查询供应商 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "name": "示例供应商",
                "category": "IT 设备",
                "status": "已准入",
                "contact": "张三",
                "phone": "13800138000",
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        return {
            "supplier_id": supplier.id,
            "supplier_code": supplier.supplier_code,
            "name": supplier.supplier_name,
            "category": supplier.category,
            "status": supplier.supplier_status,
            "contact": supplier.contact,
            "phone": supplier.phone,
            "email": supplier.email,
            "address": supplier.address,
        }


@register_mcp_tool
class QuerySupplierDetailTool(BaseMCPTool):
    """查询供应商详细信息"""
    server_name = "srm"
    tool_name = "query_supplier_detail"
    description = "查询供应商详细信息"
    timeout = 15
    cache_ttl = 300

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_id": {"type": "integer", "description": "供应商 ID"},
        },
        "required": ["supplier_id"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        supplier_id = params["supplier_id"]
        logger.info(f"SRM MCP: 查询供应商详情 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "name": f"示例供应商-{supplier_id}",
                "category": "IT 设备",
                "registered_capital": "1000 万",
                "employees": 200,
                "certifications": ["ISO9001", "ISO14001"],
                "performance_score": 85.5,
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        qualifications = await repo.get_qualifications(supplier_id)
        certs = [q.qualification_name for q in qualifications]

        return {
            "supplier_id": supplier.id,
            "supplier_code": supplier.supplier_code,
            "name": supplier.supplier_name,
            "category": supplier.category,
            "registered_capital": float(supplier.registered_capital) if supplier.registered_capital else None,
            "established_year": supplier.established_year,
            "business_scope": supplier.business_scope,
            "tax_no": supplier.tax_no,
            "legal_representative": supplier.legal_representative,
            "status": supplier.supplier_status,
            "contact": supplier.contact,
            "phone": supplier.phone,
            "email": supplier.email,
            "address": supplier.address,
            "certifications": certs,
            "qualification_count": len(certs),
        }


@register_mcp_tool
class GetSupplierListTool(BaseMCPTool):
    """获取供应商列表"""
    server_name = "srm"
    tool_name = "get_supplier_list"
    description = "获取供应商列表"
    timeout = 30
    cache_ttl = 120

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "category": {"type": "string", "description": "品类筛选"},
            "page": {"type": "integer", "description": "页码", "default": 1},
            "page_size": {"type": "integer", "description": "每页条数", "default": 20},
        },
        "required": [],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        logger.info(f"SRM MCP: 获取供应商列表 category={params.get('category')}, db={'provided' if db else 'None'}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "total": 0,
                "items": [],
            }

        repo = SupplierRepo(db)
        page = params.get("page", 1)
        page_size = params.get("page_size", 20)

        items, total = await repo.get_list(
            category=params.get("category"),
            page=page,
            page_size=page_size,
        )

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [
                {
                    "supplier_id": s.id,
                    "supplier_code": s.supplier_code,
                    "name": s.supplier_name,
                    "category": s.category,
                    "contact": s.contact,
                    "phone": s.phone,
                    "status": s.supplier_status,
                }
                for s in items
            ],
        }


@register_mcp_tool
class QueryQuotationsTool(BaseMCPTool):
    """查询供应商报价记录"""
    server_name = "srm"
    tool_name = "query_quotations"
    description = "查询供应商的历史报价记录（价格竞争力维度）"
    timeout = 30
    cache_ttl = 600

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "supplier_id": {"type": "integer", "description": "供应商 ID"},
            "material_code": {"type": "string", "description": "物料编码（可选）"},
            "start_date": {"type": "string", "description": "开始日期"},
            "end_date": {"type": "string", "description": "结束日期"},
        },
        "required": ["supplier_id"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        supplier_id = params["supplier_id"]
        logger.info(f"SRM MCP: 查询报价记录 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "quotations": [],
                "avg_price_competitiveness": 0.0,
                "total_records": 0,
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        quotations = await repo.get_quotations(supplier_id)
        material_code = params.get("material_code")

        # 按物料编码筛选（如果提供）
        if material_code:
            quotations = [q for q in quotations if q.item_code == material_code]

        quotation_list = [
            {
                "id": q.id,
                "item_name": q.item_name,
                "item_code": q.item_code,
                "unit_price": float(q.unit_price),
                "currency": q.currency,
                "discount": float(q.discount) if q.discount else 0.0,
                "final_price": float(q.final_price) if q.final_price else float(q.unit_price),
                "min_quantity": float(q.min_quantity) if q.min_quantity else None,
                "valid_from": q.valid_from.isoformat() if q.valid_from else None,
                "valid_until": q.valid_until.isoformat() if q.valid_until else None,
            }
            for q in quotations
        ]

        avg_price = sum(q["final_price"] for q in quotation_list) / len(quotation_list) if quotation_list else 0.0

        return {
            "supplier_id": supplier_id,
            "supplier_name": supplier.supplier_name,
            "quotations": quotation_list,
            "avg_price_competitiveness": round(avg_price, 4),
            "total_records": len(quotation_list),
        }


@register_mcp_tool
class QueryDeliveryRecordsTool(BaseMCPTool):
    """查询供应商交付记录"""
    server_name = "srm"
    tool_name = "query_delivery_records"
    description = "查询供应商的交付记录（交付准时率维度）"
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
        logger.info(f"SRM MCP: 查询交付记录 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "delivery_records": [],
                "on_time_rate": 0.0,
                "total_orders": 0,
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        records = await repo.get_delivery_records(supplier_id)
        on_time_rate = await repo.get_on_time_rate(supplier_id)

        delivery_list = [
            {
                "id": r.id,
                "order_no": r.order_no,
                "promised_date": r.promised_date.isoformat() if r.promised_date else None,
                "actual_date": r.actual_date.isoformat() if r.actual_date else None,
                "is_on_time": r.is_on_time,
                "delay_days": r.delay_days,
                "total_quantity": float(r.total_quantity) if r.total_quantity else None,
                "delivered_quantity": float(r.delivered_quantity) if r.delivered_quantity else None,
            }
            for r in records
        ]

        return {
            "supplier_id": supplier_id,
            "supplier_name": supplier.supplier_name,
            "delivery_records": delivery_list,
            "on_time_rate": on_time_rate,
            "total_orders": len(records),
        }


@register_mcp_tool
class QueryQualityMetricsTool(BaseMCPTool):
    """查询供应商质量指标"""
    server_name = "srm"
    tool_name = "query_quality_metrics"
    description = "查询供应商的质量指标（合格率维度）"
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
        logger.info(f"SRM MCP: 查询质量指标 supplier_id={supplier_id}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "supplier_id": supplier_id,
                "quality_metrics": [],
                "qualification_rate": 0.0,
                "defect_rate": 0.0,
                "total_inspections": 0,
            }

        repo = SupplierRepo(db)
        supplier = await repo.get_by_id(supplier_id)
        if not supplier:
            return {"error": f"供应商未找到: {supplier_id}", "supplier_id": supplier_id}

        metrics = await repo.get_quality_metrics(supplier_id)

        total_inspected = sum(m.total_inspected for m in metrics)
        total_passed = sum(m.passed_quantity for m in metrics)
        total_complaints = sum(m.complaint_count for m in metrics)

        qualification_rate = round(total_passed / total_inspected * 100, 2) if total_inspected > 0 else 0.0
        defect_rate = round(100 - qualification_rate, 2)

        metrics_list = [
            {
                "id": m.id,
                "total_inspected": m.total_inspected,
                "passed_quantity": m.passed_quantity,
                "qualification_rate": float(m.qualification_rate) if m.qualification_rate else None,
                "return_rate": float(m.return_rate) if m.return_rate else None,
                "complaint_count": m.complaint_count,
                "quality_grade": m.quality_grade,
                "period_start": m.period_start.isoformat() if m.period_start else None,
                "period_end": m.period_end.isoformat() if m.period_end else None,
            }
            for m in metrics
        ]

        return {
            "supplier_id": supplier_id,
            "supplier_name": supplier.supplier_name,
            "quality_metrics": metrics_list,
            "qualification_rate": qualification_rate,
            "defect_rate": defect_rate,
            "total_inspections": total_inspected,
            "total_complaints": total_complaints,
        }
