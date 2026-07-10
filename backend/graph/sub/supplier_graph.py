# backend/graph/sub/supplier_graph.py

from typing import TypedDict, Literal, Dict, Any, List
from langgraph.graph import StateGraph, START, END
from backend.graph.checkpoint.checkpoint_config import create_redis_saver
from loguru import logger

from backend.graph.state import SubGraphBaseState
from backend.mcp.gateway import mcp_gateway, MCPToolCall
from backend.mcp.srm_mcp import (  # noqa: F401 — 触发注册
    QuerySupplierTool, QuerySupplierDetailTool, GetSupplierListTool,
    QueryQuotationsTool, QueryDeliveryRecordsTool, QueryQualityMetricsTool,
)
from backend.mcp.supplier_mcp import (  # noqa: F401
    EvaluateSupplierTool, RankSuppliersTool,
    QueryQualificationsTool, QueryAfterServiceTool,
)


# 六维度评估权重（设计文档对齐）
EVALUATION_WEIGHTS = {
    "price_competitiveness": 0.25,
    "delivery_reliability": 0.20,
    "quality_qualification": 0.20,
    "after_service": 0.15,
    "qualifications": 0.10,
    "history_cooperation": 0.10,
}


class SupplierGraphState(SubGraphBaseState):
    """供应商评估 Graph State（设计文档对齐：固定 10 个特有字段）"""
    # 用户查询上下文
    user_query: str
    target_suppliers: List[str]
    supplier_category: str

    # MCP 查询结果
    supplier_list: List[Dict[str, Any]]
    quotation_data: List[Dict[str, Any]]
    delivery_records: List[Dict[str, Any]]
    quality_metrics: List[Dict[str, Any]]
    qualification_data: List[Dict[str, Any]]
    after_service_records: List[Dict[str, Any]]

    # 评估结果
    supplier_evaluations: List[Dict[str, Any]]
    formatted_output: str


def create_supplier_graph() -> StateGraph:
    """创建供应商评估 Sub Graph（固定 3 节点：context_prepare / reasoning / result_format）"""
    workflow = StateGraph(SupplierGraphState)

    workflow.add_node("context_prepare", context_prepare_node)
    workflow.add_node("reasoning", reasoning_node)
    workflow.add_node("result_format", result_format_node)

    workflow.add_edge(START, "context_prepare")
    workflow.add_conditional_edges(
        "context_prepare",
        route_after_prepare,
        {"continue": "reasoning", "end": END},
    )
    workflow.add_edge("reasoning", "result_format")
    workflow.add_edge("result_format", END)

    saver = create_redis_saver(ttl=3600)
    compiled_graph = workflow.compile(checkpointer=saver)
    logger.info("Supplier Graph 编译完成（RedisSaver，3 节点）")
    return compiled_graph


def route_after_prepare(state: SupplierGraphState) -> Literal["continue", "end"]:
    """条件路由：数据就绪 → 继续推理，否则 → 结束"""
    if state.get("error_code"):
        return "end"
    return "continue"


async def context_prepare_node(state: SupplierGraphState) -> dict:
    """准备供应商数据：并行调用 SRM + Supplier MCP"""
    try:
        business_ctx = state.get("business_context", {})
        supplier_id = business_ctx.get("supplier_id", 1)
        messages = state.get("messages", [])
        user_query = ""
        if messages:
            from langchain_core.messages import HumanMessage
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

        results = await mcp_gateway.batch_call(calls)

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


async def reasoning_node(state: SupplierGraphState) -> dict:
    """供应商评估推理：六维度加权评分 + 风险识别"""
    try:
        supplier_list = state.get("supplier_list", [])
        quotation_data = state.get("quotation_data", [])
        delivery_records = state.get("delivery_records", [])
        quality_metrics = state.get("quality_metrics", [])
        qualification_data = state.get("qualification_data", [])
        after_service_records = state.get("after_service_records", [])

        evaluations: List[Dict[str, Any]] = []

        for supplier in supplier_list:
            supplier_id = supplier.get("supplier_id", "unknown")
            supplier_name = supplier.get("supplier_name", supplier.get("name", "未知供应商"))

            # 计算各维度分数
            scores: Dict[str, float] = {}

            # 1. 价格竞争力 (25%) — 基于报价数据
            quote_entries = [q for q in quotation_data if q.get("supplier_id") == supplier_id]
            if quote_entries:
                avg_competitiveness = quote_entries[0].get("avg_price_competitiveness", 70.0)
                scores["price_competitiveness"] = avg_competitiveness
            else:
                scores["price_competitiveness"] = 70.0

            # 2. 交付可靠性 (20%) — 基于交付记录
            delivery_entries = [d for d in delivery_records if d.get("supplier_id") == supplier_id]
            if delivery_entries:
                scores["delivery_reliability"] = delivery_entries[0].get("on_time_rate", 80.0)
            else:
                scores["delivery_reliability"] = 80.0

            # 3. 质量合格率 (20%) — 基于质量指标
            quality_entries = [q for q in quality_metrics if q.get("supplier_id") == supplier_id]
            if quality_entries:
                scores["quality_qualification"] = quality_entries[0].get("qualification_rate", 85.0)
            else:
                scores["quality_qualification"] = 85.0

            # 4. 售后服务 (15%) — 基于售后记录
            after_svc_entries = [a for a in after_service_records if a.get("supplier_id") == supplier_id]
            if after_svc_entries:
                scores["after_service"] = after_svc_entries[0].get("satisfaction_rate", 80.0)
            else:
                scores["after_service"] = 80.0

            # 5. 企业资质 (10%) — 基于资质数量
            qual_entries = [q for q in qualification_data if q.get("supplier_id") == supplier_id]
            if qual_entries:
                certs = len(qual_entries[0].get("certifications", []))
                scores["qualifications"] = min(100.0, certs * 20.0 + 60.0)
            else:
                scores["qualifications"] = 60.0

            # 6. 历史合作 (10%)
            scores["history_cooperation"] = 75.0

            # 加权总分
            overall_score = sum(
                scores.get(dim, 0) * weight
                for dim, weight in EVALUATION_WEIGHTS.items()
            )

            # 风险等级评估
            if overall_score >= 85:
                risk_level = "低风险"
                recommendation = "建议优先合作"
            elif overall_score >= 70:
                risk_level = "中风险"
                recommendation = "建议关注并定期评估"
            elif overall_score >= 60:
                risk_level = "较高风险"
                recommendation = "建议限制合作规模"
            else:
                risk_level = "高风险"
                recommendation = "不建议继续合作"

            dimension_names = {
                "price_competitiveness": "价格竞争力",
                "delivery_reliability": "交付可靠性",
                "quality_qualification": "质量合格率",
                "after_service": "售后服务",
                "qualifications": "企业资质",
                "history_cooperation": "历史合作",
            }

            evaluations.append({
                "supplier_id": supplier_id,
                "supplier_name": supplier_name,
                "total_score": round(overall_score, 1),
                "risk_level": risk_level,
                "recommendation": recommendation,
                "dimensions": [
                    {
                        "name": key,
                        "label": dimension_names.get(key, key),
                        "score": round(scores[key], 1),
                        "max_score": 100,
                        "weight": weight,
                        "comment": "",
                    }
                    for key, weight in EVALUATION_WEIGHTS.items()
                ],
                "risks": [
                    {
                        "type": "综合评估",
                        "description": f"供应商 {supplier_name} 综合得分 {overall_score:.1f}",
                        "level": "low" if overall_score >= 85 else ("medium" if overall_score >= 70 else "high"),
                        "impact": recommendation,
                    }
                ],
            })

        # 按总分排序
        evaluations.sort(key=lambda x: x["total_score"], reverse=True)
        for i, ev in enumerate(evaluations):
            ev["rank"] = i + 1

        # 生成流式输出
        output_parts: List[str] = ["## 供应商综合评估", ""]
        for ev in evaluations:
            output_parts.append(f"### {ev['rank']}. {ev['supplier_name']}")
            output_parts.append(f"- **综合得分**: {ev['total_score']:.1f} / 100")
            output_parts.append(f"- **风险等级**: {ev['risk_level']}")
            output_parts.append(f"- **建议**: {ev['recommendation']}")
            output_parts.append("")
            output_parts.append("| 维度 | 权重 | 得分 |")
            output_parts.append("|------|------|------|")
            for dim in ev["dimensions"]:
                output_parts.append(f"| {dim['label']} | {dim['weight']*100:.0f}% | {dim['score']:.0f} |")
            output_parts.append("")

        output = "\n".join(output_parts)

        return {
            "supplier_evaluations": evaluations,
            "formatted_output": output,
            "stream_output": output,
            "current_node": "reasoning",
        }
    except Exception as e:
        logger.error(f"供应商评估推理失败: {e}")
        return {
            "error_code": "GRAPH_REASONING_ERROR",
            "error_message": str(e),
            "stream_output": f"供应商评估失败: {str(e)}",
            "current_node": "reasoning",
        }


async def result_format_node(state: SupplierGraphState) -> dict:
    """结果格式化"""
    output = state.get("formatted_output", state.get("stream_output", "供应商评估完成。"))
    return {
        "stream_output": output,
        "formatted_output": output,
        "current_node": "result_format",
    }


supplier_graph = create_supplier_graph()
