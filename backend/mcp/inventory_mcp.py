# backend/mcp/inventory_mcp.py

from typing import Dict, Any

from loguru import logger

from backend.mcp.base import BaseMCPTool, register_mcp_tool
from backend.repository.inventory_repo import InventoryRepo


@register_mcp_tool
class QueryStockTool(BaseMCPTool):
    """查询库存信息"""
    server_name = "inventory"
    tool_name = "query_stock"
    description = "查询物料库存信息"
    timeout = 15
    cache_ttl = 30

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "material_code": {"type": "string", "description": "物料编码"},
            "keyword": {"type": "string", "description": "关键词搜索"},
            "category": {"type": "string", "description": "物料类别筛选"},
            "limit": {"type": "integer", "description": "返回条数", "default": 20},
            "offset": {"type": "integer", "description": "偏移量", "default": 0},
        },
        "required": [],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        logger.info(f"Inventory MCP: 查询库存 {params}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "items": [],
                "total_quantity": 0,
            }

        repo = InventoryRepo(db)
        material_code = params.get("material_code")
        keyword = params.get("keyword")
        category = params.get("category")
        limit = params.get("limit", 20)
        offset = params.get("offset", 0)

        if material_code:
            stock = await repo.get_by_material_code(material_code)
            if not stock:
                return {"items": [], "total_quantity": 0}

            item = {
                "material_code": stock.material_code,
                "material_name": stock.material_name,
                "spec": stock.spec,
                "category": stock.category,
                "unit": stock.unit,
                "current_quantity": float(stock.current_quantity),
                "safety_stock": float(stock.safety_stock),
                "max_stock": float(stock.max_stock) if stock.max_stock else None,
                "warehouse_name": stock.warehouse_name,
                "location": stock.location,
                "status": stock.status,
                "last_restock_date": stock.last_restock_date.isoformat() if stock.last_restock_date else None,
                "last_outbound_date": stock.last_outbound_date.isoformat() if stock.last_outbound_date else None,
            }
            return {
                "items": [item],
                "total_quantity": float(stock.current_quantity),
            }

        items, total = await repo.search(
            keyword=keyword,
            category=category,
            limit=limit,
            offset=offset,
        )

        total_quantity = sum(float(item.current_quantity) for item in items)

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": [
                {
                    "material_code": s.material_code,
                    "material_name": s.material_name,
                    "spec": s.spec,
                    "category": s.category,
                    "unit": s.unit,
                    "current_quantity": float(s.current_quantity),
                    "safety_stock": float(s.safety_stock),
                    "max_stock": float(s.max_stock) if s.max_stock else None,
                    "warehouse_name": s.warehouse_name,
                    "location": s.location,
                    "status": s.status,
                    "last_restock_date": s.last_restock_date.isoformat() if s.last_restock_date else None,
                    "last_outbound_date": s.last_outbound_date.isoformat() if s.last_outbound_date else None,
                }
                for s in items
            ],
            "total_quantity": total_quantity,
        }


@register_mcp_tool
class GetStockAlertTool(BaseMCPTool):
    """获取库存预警"""
    server_name = "inventory"
    tool_name = "get_stock_alert"
    description = "获取库存预警信息"
    timeout = 15
    cache_ttl = 60

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "warehouse_id": {"type": "integer", "description": "仓库 ID"},
        },
        "required": [],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        logger.info(f"Inventory MCP: 获取库存预警")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "alerts": [],
                "total": 0,
            }

        repo = InventoryRepo(db)
        warehouse_id = params.get("warehouse_id")
        low_stocks = await repo.get_low_stock(warehouse_id=warehouse_id)

        alerts = [
            {
                "material_code": s.material_code,
                "material_name": s.material_name,
                "category": s.category,
                "current_quantity": float(s.current_quantity),
                "safety_stock": float(s.safety_stock),
                "max_stock": float(s.max_stock) if s.max_stock else None,
                "shortage_quantity": float(s.safety_stock - s.current_quantity),
                "warehouse_name": s.warehouse_name,
                "location": s.location,
                "last_restock_date": s.last_restock_date.isoformat() if s.last_restock_date else None,
            }
            for s in low_stocks
        ]

        return {
            "alerts": alerts,
            "total": len(alerts),
        }


@register_mcp_tool
class QueryStockHistoryTool(BaseMCPTool):
    """查询出入库历史"""
    server_name = "inventory"
    tool_name = "query_stock_history"
    description = "查询出入库历史记录"
    timeout = 30
    cache_ttl = 60

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "material_code": {"type": "string", "description": "物料编码"},
            "start_date": {"type": "string", "description": "开始日期"},
            "end_date": {"type": "string", "description": "结束日期"},
            "limit": {"type": "integer", "description": "返回条数", "default": 50},
        },
        "required": [],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        logger.info(f"Inventory MCP: 查询库存历史 {params}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "records": [],
                "total": 0,
            }

        repo = InventoryRepo(db)
        limit = params.get("limit", 50)

        transactions = await repo.get_transaction_history(
            material_code=params.get("material_code"),
            start_date=params.get("start_date"),
            end_date=params.get("end_date"),
            limit=limit,
        )

        records = [
            {
                "id": t.id,
                "material_code": t.material_code,
                "transaction_type": t.transaction_type,
                "quantity": float(t.quantity),
                "balance_after": float(t.balance_after) if t.balance_after else None,
                "reference_no": t.reference_no,
                "reference_type": t.reference_type,
                "warehouse_id": t.warehouse_id,
                "operator": t.operator,
                "remark": t.remark,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in transactions
        ]

        return {
            "records": records,
            "total": len(records),
        }
