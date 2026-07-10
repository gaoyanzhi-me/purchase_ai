# backend/mcp/erp_mcp.py

from typing import Dict, Any
from loguru import logger

from backend.mcp.base import BaseMCPTool, register_mcp_tool
from backend.repository.purchase_order_repo import PurchaseOrderRepo
from backend.repository.contract_repo import ContractRepo
from backend.repository.invoice_repo import InvoiceRepo


@register_mcp_tool
class GetPurchaseOrderTool(BaseMCPTool):
    """查询采购订单"""
    server_name = "erp"
    tool_name = "get_purchase_order"
    description = "根据订单号查询采购订单详情"
    timeout = 15
    cache_ttl = 60

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "order_no": {"type": "string", "description": "采购订单号"},
            "include_details": {"type": "boolean", "description": "是否包含明细（默认 true）", "default": True},
        },
        "required": ["order_no"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        order_no = params["order_no"]
        include_details = params.get("include_details", True)
        logger.info(f"ERP MCP: 查询采购订单 order_no={order_no} include_details={include_details}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            result = {
                "order_no": order_no,
                "status": "已审批",
                "total_amount": 10000.00,
                "currency": "CNY",
                "supplier_name": "示例供应商",
                "items": [
                    {"item_name": "示例商品", "quantity": 10, "unit_price": 1000.00},
                ],
            }
            if not include_details:
                result.pop("items", None)
            return result

        repo = PurchaseOrderRepo(db)
        order = await repo.get_by_order_no(order_no)
        if not order:
            return {"error": f"订单未找到: {order_no}", "order_no": order_no}

        result = {
            "order_no": order.order_no,
            "status": order.order_status,
            "total_amount": float(order.total_amount),
            "currency": order.currency,
            "supplier_name": order.supplier_name,
            "department": order.department,
            "order_type": order.order_type,
            "applicant_name": order.applicant_name,
            "expected_delivery_date": order.expected_delivery_date.isoformat() if order.expected_delivery_date else None,
            "actual_delivery_date": order.actual_delivery_date.isoformat() if order.actual_delivery_date else None,
        }

        if include_details:
            items = await repo.get_items_by_order_id(order.id)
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

        return result


@register_mcp_tool
class QueryPurchaseHistoryTool(BaseMCPTool):
    """查询历史采购记录"""
    server_name = "erp"
    tool_name = "query_purchase_history"
    description = "查询历史采购记录"
    timeout = 30
    cache_ttl = 60

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "keywords": {"type": "string", "description": "关键词搜索"},
            "item_category": {"type": "string", "description": "物品类别"},
            "department": {"type": "string", "description": "部门"},
            "date_from": {"type": "string", "description": "开始日期 (YYYY-MM-DD)"},
            "date_to": {"type": "string", "description": "结束日期 (YYYY-MM-DD)"},
            "user_id": {"type": "integer", "description": "用户 ID"},
            "limit": {"type": "integer", "description": "返回条数", "default": 20},
            "offset": {"type": "integer", "description": "偏移量", "default": 0},
        },
        "required": [],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        logger.info(f"ERP MCP: 查询采购历史 params={params}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "total": 0,
                "items": [],
            }

        repo = PurchaseOrderRepo(db)
        limit = params.get("limit", 20)
        offset = params.get("offset", 0)

        items, total = await repo.search_history(
            keywords=params.get("keywords"),
            item_category=params.get("item_category"),
            department=params.get("department"),
            date_from=params.get("date_from"),
            date_to=params.get("date_to"),
            limit=limit,
            offset=offset,
            tenant_id=params.get("tenant_id"),
        )

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": items,
        }


@register_mcp_tool
class GetContractTool(BaseMCPTool):
    """查询合同"""
    server_name = "erp"
    tool_name = "get_contract"
    description = "按合同号查询合同详情"
    timeout = 15
    cache_ttl = 60

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "contract_no": {"type": "string", "description": "合同号"},
        },
        "required": ["contract_no"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        contract_no = params["contract_no"]
        logger.info(f"ERP MCP: 查询合同 contract_no={contract_no}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "contract_no": contract_no,
                "status": "执行中",
                "total_amount": 50000.00,
            }

        repo = ContractRepo(db)
        contract = await repo.get_by_contract_no(contract_no)
        if not contract:
            return {"error": f"合同未找到: {contract_no}", "contract_no": contract_no}

        return {
            "contract_no": contract.contract_no,
            "contract_type": contract.contract_type,
            "status": contract.contract_status,
            "title": contract.title,
            "party_a": contract.party_a,
            "party_b": contract.party_b,
            "supplier_name": contract.supplier_name,
            "total_amount": float(contract.total_amount),
            "currency": contract.currency,
            "signed_date": contract.signed_date.isoformat() if contract.signed_date else None,
            "effective_date": contract.effective_date.isoformat() if contract.effective_date else None,
            "expiry_date": contract.expiry_date.isoformat() if contract.expiry_date else None,
            "payment_terms": contract.payment_terms,
            "department": contract.department,
            "handler_name": contract.handler_name,
        }


@register_mcp_tool
class GetInvoiceTool(BaseMCPTool):
    """查询发票"""
    server_name = "erp"
    tool_name = "get_invoice"
    description = "按发票号查询发票详情"
    timeout = 15
    cache_ttl = 60

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "invoice_no": {"type": "string", "description": "发票号"},
        },
        "required": ["invoice_no"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        invoice_no = params["invoice_no"]
        logger.info(f"ERP MCP: 查询发票 invoice_no={invoice_no}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "invoice_no": invoice_no,
                "status": "已认证",
                "amount": 10000.00,
            }

        repo = InvoiceRepo(db)
        invoice = await repo.get_by_invoice_no(invoice_no)
        if not invoice:
            return {"error": f"发票未找到: {invoice_no}", "invoice_no": invoice_no}

        return {
            "invoice_no": invoice.invoice_no,
            "invoice_type": invoice.invoice_type,
            "status": invoice.invoice_status,
            "invoice_amount": float(invoice.invoice_amount),
            "tax_amount": float(invoice.tax_amount),
            "total_amount": float(invoice.total_amount),
            "currency": invoice.currency,
            "invoice_date": invoice.invoice_date.isoformat() if invoice.invoice_date else None,
            "due_date": invoice.due_date.isoformat() if invoice.due_date else None,
            "supplier_name": invoice.supplier_name,
            "supplier_tax_no": invoice.supplier_tax_no,
            "purchase_order_no": invoice.purchase_order_no,
            "contract_no": invoice.contract_no,
        }


@register_mcp_tool
class GetOrderStatisticsTool(BaseMCPTool):
    """采购订单统计"""
    server_name = "erp"
    tool_name = "get_order_statistics"
    description = "获取采购订单统计信息（按时间范围、状态等维度汇总）"
    timeout = 30
    cache_ttl = 120

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "start_date": {"type": "string", "description": "开始日期 (YYYY-MM-DD)"},
            "end_date": {"type": "string", "description": "结束日期 (YYYY-MM-DD)"},
            "status": {"type": "string", "description": "订单状态筛选（可选）"},
            "group_by": {"type": "string", "description": "分组维度：status / month / supplier", "default": "status"},
        },
        "required": [],
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "total_orders": {"type": "integer", "description": "订单总数"},
            "total_amount": {"type": "number", "description": "订单总金额"},
            "currency": {"type": "string", "description": "币种"},
            "by_status": {"type": "object", "description": "按状态分组统计"},
            "by_month": {"type": "object", "description": "按月分组统计"},
            "by_supplier": {"type": "object", "description": "按供应商分组统计"},
        },
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        start_date = params.get("start_date", "")
        end_date = params.get("end_date", "")
        group_by = params.get("group_by", "status")
        logger.info(f"ERP MCP: 采购订单统计 start={start_date} end={end_date} group_by={group_by}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "total_orders": 42,
                "total_amount": 1280000.00,
                "currency": "CNY",
                "by_status": {
                    "已审批": {"count": 20, "amount": 680000.00},
                    "执行中": {"count": 12, "amount": 350000.00},
                    "已完成": {"count": 10, "amount": 250000.00},
                },
                "by_month": {
                    "2026-06": {"count": 15, "amount": 480000.00},
                    "2026-07": {"count": 27, "amount": 800000.00},
                },
                "by_supplier": {
                    "示例供应商": {"count": 25, "amount": 780000.00},
                    "备用供应商": {"count": 17, "amount": 500000.00},
                },
            }

        from datetime import datetime
        from decimal import Decimal
        from sqlalchemy import select, and_, func
        from backend.model.purchase_order import PurchaseOrder

        conditions = [PurchaseOrder.deleted_at.is_(None)]

        if start_date:
            conditions.append(PurchaseOrder.created_at >= datetime.fromisoformat(start_date))
        if end_date:
            conditions.append(PurchaseOrder.created_at <= datetime.fromisoformat(end_date))
        if params.get("status"):
            conditions.append(PurchaseOrder.order_status == params["status"])

        where_clause = and_(*conditions)

        # 总数和总金额
        base_result = await db.execute(
            select(
                func.count(PurchaseOrder.id),
                func.coalesce(func.sum(PurchaseOrder.total_amount), 0),
            ).where(where_clause)
        )
        total_orders, total_amount = base_result.one()

        result = {
            "total_orders": total_orders,
            "total_amount": float(total_amount),
            "currency": "CNY",
        }

        # 按状态分组
        status_result = await db.execute(
            select(
                PurchaseOrder.order_status,
                func.count(PurchaseOrder.id),
                func.coalesce(func.sum(PurchaseOrder.total_amount), 0),
            ).where(where_clause).group_by(PurchaseOrder.order_status)
        )
        result["by_status"] = {
            row[0]: {"count": row[1], "amount": float(row[2])}
            for row in status_result.all()
        }

        # 按月分组
        month_result = await db.execute(
            select(
                func.date_format(PurchaseOrder.created_at, "%Y-%m"),
                func.count(PurchaseOrder.id),
                func.coalesce(func.sum(PurchaseOrder.total_amount), 0),
            ).where(where_clause).group_by(func.date_format(PurchaseOrder.created_at, "%Y-%m"))
        )
        result["by_month"] = {
            row[0]: {"count": row[1], "amount": float(row[2])}
            for row in month_result.all()
        }

        # 按供应商分组
        supplier_result = await db.execute(
            select(
                PurchaseOrder.supplier_name,
                func.count(PurchaseOrder.id),
                func.coalesce(func.sum(PurchaseOrder.total_amount), 0),
            ).where(where_clause).group_by(PurchaseOrder.supplier_name)
        )
        result["by_supplier"] = {
            row[0]: {"count": row[1], "amount": float(row[2])}
            for row in supplier_result.all()
        }

        return result
