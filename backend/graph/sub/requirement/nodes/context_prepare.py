# backend/graph/sub/requirement/nodes/context_prepare.py

from typing import Dict, Any, List

from langchain_core.messages import HumanMessage
from loguru import logger

from backend.core.database import AsyncSessionLocal
from backend.graph.sub.base_node import BaseNode
from backend.mcp.budget_mcp import QueryBudgetTool, ValidateBudgetTool  # noqa: F401
from backend.mcp.erp_mcp import QueryPurchaseHistoryTool  # noqa: F401
from backend.mcp.gateway import mcp_gateway, MCPToolCall
from backend.mcp.inventory_mcp import QueryStockTool, GetStockAlertTool  # noqa: F401


class ContextPrepareNode(BaseNode):
    """准备业务上下文：并行调用 ERP / Inventory / Budget MCP

    设计文档 §4.1 — 并行调用 3 个 MCP，任一失败时降级继续。
    """

    name = "context_prepare"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        try:
            user_id = state.get("user_id", "")
            messages = state.get("messages", [])
            user_input = ""
            if messages:
                for msg in reversed(messages):
                    if isinstance(msg, HumanMessage):
                        user_input = msg.content
                        break

            logger.info(f"需求澄清: 准备上下文 user_id={user_id}")

            # 从 business_context 获取部门信息（用于预算查询）
            business_ctx = state.get("business_context", {})
            department = business_ctx.get("department", "")

            # 并行调用 3 个 MCP（设计文档 §4.1 / §8）
            calls = [
                MCPToolCall(
                    server_name="erp",
                    tool_name="query_purchase_history",
                    params={
                        "keywords": user_input[:50],
                        "limit": 20,
                    },
                ),
                MCPToolCall(
                    server_name="inventory",
                    tool_name="query_stock",
                    params={
                        "keyword": user_input[:50],
                    },
                ),
                MCPToolCall(
                    server_name="budget",
                    tool_name="query_budget",
                    params={
                        "department": department,
                    },
                ),
            ]

            # 创建 DB session 供 MCP 工具查询真实数据
            async with AsyncSessionLocal() as db:
                results = await mcp_gateway.batch_call(calls, db=db)

            purchase_history: List[Dict[str, Any]] = []
            stock_info: List[Dict[str, Any]] = []
            budget_info: Dict[str, Any] = {}
            mcp_success_count = 0
            mcp_results_list = []

            for r in results:
                mcp_results_list.append(r.to_dict())

                if r.success and r.data:
                    mcp_success_count += 1

                    if r.tool_name == "query_purchase_history":
                        purchase_history = r.data.get("items", [])
                        logger.info(f"历史采购查询成功: {len(purchase_history)} 条记录")

                    elif r.tool_name == "query_stock":
                        stock_raw = r.data
                        stock_info = stock_raw.get("items", []) if isinstance(stock_raw, dict) else (stock_raw if isinstance(stock_raw, list) else [stock_raw])
                        logger.info(f"库存查询成功: {len(stock_info)} 个物料")

                    elif r.tool_name == "query_budget":
                        budget_info = r.data
                        available = r.data.get("remaining", 0)
                        logger.info(f"预算查询成功: 可用预算 {available}")
                else:
                    logger.warning(f"MCP 调用失败: {r.tool_name}, error={r.error}")

            # 降级策略（设计文档 §9）：全部 MCP 失败 → 结束
            if mcp_success_count == 0 and len(results) > 0:
                logger.error("全部 MCP 调用失败，结束 Graph")
                return {
                    "error_code": "GRAPH_CONTEXT_ERROR",
                    "error_message": "数据服务暂时不可用，请稍后重试",
                    "stream_output": "数据服务暂时不可用，请稍后重试",
                    "current_node": "context_prepare",
                    "mcp_results": mcp_results_list,
                }

            return {
                "business_context": {
                    **business_ctx,
                    "user_input": user_input,
                    "context_ready": True,
                },
                "user_requirement": user_input,
                "purchase_history": purchase_history,
                "stock_info": stock_info,
                "budget_info": budget_info,
                "mcp_results": mcp_results_list,
                "current_node": "context_prepare",
            }
        except Exception as e:
            logger.error(f"需求澄清上下文准备失败: {e}")
            return {
                "error_code": "GRAPH_CONTEXT_ERROR",
                "error_message": str(e),
                "stream_output": f"数据获取失败: {str(e)}",
                "current_node": "context_prepare",
            }
