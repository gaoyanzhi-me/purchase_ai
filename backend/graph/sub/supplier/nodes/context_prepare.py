# backend/graph/sub/supplier/nodes/context_prepare.py

from typing import Dict, Any, List

from langchain_core.messages import HumanMessage
from loguru import logger

from backend.graph.sub.base_node import BaseNode
from backend.mcp.gateway import mcp_gateway, MCPToolCall
from backend.mcp.srm_mcp import (  # noqa: F401
    QuerySupplierTool, QuerySupplierDetailTool, GetSupplierListTool,
    QueryQuotationsTool, QueryDeliveryRecordsTool, QueryQualityMetricsTool,
)
from backend.mcp.supplier_mcp import (  # noqa: F401
    EvaluateSupplierTool, RankSuppliersTool,
    QueryQualificationsTool, QueryAfterServiceTool,
)


class ContextPrepareNode(BaseNode):
    """准备供应商数据：并行调用 SRM + Supplier MCP"""

    name = "context_prepare"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        try:
            business_ctx = state.get("business_context", {})
            supplier_id = business_ctx.get("supplier_id", 1)
            messages = state.get("messages", [])
            user_query = ""
            if messages:
                for msg in reversed(messages):
                    if isinstance(msg, HumanMessage):
                        user_query = msg.content
                        break

            logger.info(f"供应商评估: 准备上下文 supplier_id={supplier_id}")

            # 并行调用 6 个 MCP Tool
            calls = [
                MCPToolCall(
                    server_name="srm", tool_name="query_supplier_detail",
                    params={"supplier_id": supplier_id},
                ),
                MCPToolCall(
                    server_name="srm", tool_name="query_quotations",
                    params={"supplier_id": supplier_id},
                ),
                MCPToolCall(
                    server_name="srm", tool_name="query_delivery_records",
                    params={"supplier_id": supplier_id},
                ),
                MCPToolCall(
                    server_name="srm", tool_name="query_quality_metrics",
                    params={"supplier_id": supplier_id},
                ),
                MCPToolCall(
                    server_name="supplier", tool_name="query_qualifications",
                    params={"supplier_id": supplier_id},
                ),
                MCPToolCall(
                    server_name="supplier", tool_name="query_after_service",
                    params={"supplier_id": supplier_id},
                ),
            ]

            results = await mcp_gateway.batch_call(calls, use_db=True)

            supplier_info: Dict[str, Any] = {}
            quotation_data: List[Dict[str, Any]] = []
            delivery_records: List[Dict[str, Any]] = []
            quality_metrics: List[Dict[str, Any]] = []
            qualification_data: List[Dict[str, Any]] = []
            after_service_records: List[Dict[str, Any]] = []

            for r in results:
                if r.server_name == "srm":
                    if r.tool_name == "query_supplier_detail" and r.data:
                        supplier_info = r.data
                    elif r.tool_name == "query_quotations" and r.data:
                        quotation_data = r.data if isinstance(r.data, list) else [r.data]
                    elif r.tool_name == "query_delivery_records" and r.data:
                        delivery_records = r.data if isinstance(r.data, list) else [r.data]
                    elif r.tool_name == "query_quality_metrics" and r.data:
                        quality_metrics = r.data if isinstance(r.data, list) else [r.data]
                elif r.server_name == "supplier":
                    if r.tool_name == "query_qualifications" and r.data:
                        qualification_data = r.data if isinstance(r.data, list) else [r.data]
                    elif r.tool_name == "query_after_service" and r.data:
                        after_service_records = r.data if isinstance(r.data, list) else [r.data]

            supplier_list = [supplier_info] if supplier_info else []

            return {
                "business_context": {**business_ctx, "context_ready": True, "supplier_id": supplier_id},
                "user_query": user_query,
                "supplier_list": supplier_list,
                "quotation_data": quotation_data,
                "delivery_records": delivery_records,
                "quality_metrics": quality_metrics,
                "qualification_data": qualification_data,
                "after_service_records": after_service_records,
                "mcp_results": [r.to_dict() for r in results],
                "current_node": "context_prepare",
            }
        except Exception as e:
            logger.error(f"供应商评估上下文准备失败: {e}")
            return {
                "error_code": "GRAPH_CONTEXT_ERROR",
                "error_message": str(e),
                "stream_output": f"数据获取失败: {str(e)}",
                "current_node": "context_prepare",
            }
