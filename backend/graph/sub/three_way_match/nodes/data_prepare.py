# backend/graph/sub/three_way_match/nodes/data_prepare.py

from typing import Dict, Any

from loguru import logger

from backend.graph.sub.base_node import BaseNode
from backend.mcp.gateway import mcp_gateway, MCPToolCall
from backend.mcp.erp_mcp import (  # noqa: F401
    GetPurchaseOrderTool, GetContractTool, GetInvoiceTool,
)


class DataPrepareNode(BaseNode):
    """数据准备：优先用文件解析结果，缺失部分通过 MCP 查库补全"""

    name = "data_prepare"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        all_loaded = True

        # PO 数据
        if state.get("po_parsed") and not state.get("purchase_order"):
            result["purchase_order"] = state["po_parsed"]
            logger.info("使用文件解析的 PO 数据")
        elif state.get("po_id"):
            try:
                calls = [
                    MCPToolCall(
                        server_name="erp", tool_name="get_purchase_order",
                        params={"order_no": state["po_id"], "include_details": True},
                    ),
                ]
                mcp_results = await mcp_gateway.batch_call(calls, use_db=True)
                if mcp_results[0].data:
                    result["purchase_order"] = mcp_results[0].data
                else:
                    all_loaded = False
            except Exception as e:
                logger.warning(f"ERP 查询 PO 失败: {e}")
                all_loaded = False

        # 入库单数据
        if state.get("receipt_parsed") and not state.get("receipt_order"):
            result["receipt_order"] = state["receipt_parsed"]
            logger.info("使用文件解析的入库单数据")
        elif state.get("receipt_id"):
            try:
                calls = [
                    MCPToolCall(
                        server_name="erp", tool_name="get_contract",
                        params={"contract_no": state["receipt_id"]},
                    ),
                ]
                mcp_results = await mcp_gateway.batch_call(calls, use_db=True)
                if mcp_results[0].data:
                    result["receipt_order"] = mcp_results[0].data
                else:
                    all_loaded = False
            except Exception as e:
                logger.warning(f"ERP 查询入库单失败: {e}")
                all_loaded = False

        # 发票数据
        if state.get("invoice_parsed") and not state.get("invoice"):
            result["invoice"] = state["invoice_parsed"]
            logger.info("使用文件解析的发票数据")
        elif state.get("invoice_id"):
            try:
                calls = [
                    MCPToolCall(
                        server_name="erp", tool_name="get_invoice",
                        params={"invoice_no": state["invoice_id"]},
                    ),
                ]
                mcp_results = await mcp_gateway.batch_call(calls, use_db=True)
                if mcp_results[0].data:
                    result["invoice"] = mcp_results[0].data
                else:
                    all_loaded = False
            except Exception as e:
                logger.warning(f"ERP 查询发票失败: {e}")
                all_loaded = False

        return {
            **result,
            "business_context": {**state.get("business_context", {}), "all_loaded": all_loaded},
            "current_node": "data_prepare",
        }
