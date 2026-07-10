# backend/graph/sub/requirement_graph.py

from typing import TypedDict, Literal, Dict, Any, List
from langgraph.graph import StateGraph, START, END
from backend.graph.checkpoint.checkpoint_config import create_redis_saver
from loguru import logger

from backend.graph.state import SubGraphBaseState
from backend.mcp.gateway import mcp_gateway, MCPToolCall
from backend.mcp.erp_mcp import QueryPurchaseHistoryTool  # noqa: F401 — 触发注册
from backend.mcp.inventory_mcp import QueryStockTool, GetStockAlertTool  # noqa: F401
from backend.mcp.budget_mcp import QueryBudgetTool, ValidateBudgetTool  # noqa: F401


class RequirementGraphState(SubGraphBaseState):
    """采购需求澄清 Graph State（设计文档对齐：固定 7 个特有字段）"""
    user_requirement: str
    purchase_history: List[Dict[str, Any]]
    stock_info: List[Dict[str, Any]]
    budget_info: Dict[str, Any]
    requirement_analysis: Dict[str, Any]
    clarification_questions: List[Dict[str, Any]]
    formatted_output: str


def create_requirement_graph() -> StateGraph:
    """创建采购需求澄清 Sub Graph（固定 3 节点：context_prepare / reasoning / result_format）"""
    workflow = StateGraph(RequirementGraphState)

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
    logger.info("Requirement Graph 编译完成（RedisSaver，3 节点）")
    return compiled_graph


def route_after_prepare(state: RequirementGraphState) -> Literal["continue", "end"]:
    """条件路由：数据就绪 → 继续推理，否则 → 结束"""
    if state.get("error_code"):
        return "end"
    return "continue"


async def context_prepare_node(state: RequirementGraphState) -> dict:
    """准备业务上下文：并行调用 ERP / Inventory / Budget MCP"""
    try:
        user_id = state.get("user_id", "")
        messages = state.get("messages", [])
        user_input = ""
        if messages:
            from langchain_core.messages import HumanMessage
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    user_input = msg.content
                    break

        logger.info(f"需求澄清: 准备上下文 user_id={user_id}")

        # 并行调用 MCP 获取数据
        calls = [
            MCPToolCall(
                server_name="erp", tool_name="query_purchase_history",
                params={"keyword": user_input[:50]},
            ),
            MCPToolCall(
                server_name="inventory", tool_name="query_stock",
                params={"keyword": user_input[:50]},
            ),
            MCPToolCall(
                server_name="budget", tool_name="query_budget",
                params={},
            ),
        ]

        results = await mcp_gateway.batch_call(calls)

        purchase_history: List[Dict[str, Any]] = []
        stock_info: List[Dict[str, Any]] = []
        budget_info: Dict[str, Any] = {}

        for r in results:
            if r.server_name == "erp" and r.data:
                purchase_history = r.data.get("items", [])
            elif r.server_name == "inventory" and r.data:
                stock_raw = r.data
                stock_info = stock_raw if isinstance(stock_raw, list) else [stock_raw]
            elif r.server_name == "budget" and r.data:
                budget_info = r.data

        return {
            "business_context": {
                "user_input": user_input,
                "context_ready": True,
            },
            "user_requirement": user_input,
            "purchase_history": purchase_history,
            "stock_info": stock_info,
            "budget_info": budget_info,
            "mcp_results": [r.to_dict() for r in results],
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


async def reasoning_node(state: RequirementGraphState) -> dict:
    """LLM 推理：分析需求完整性、识别异常、生成澄清问题"""
    try:
        user_input = state.get("user_requirement", "")
        purchase_history = state.get("purchase_history", [])
        stock_info = state.get("stock_info", [])
        budget_info = state.get("budget_info", {})

        logger.info(f"需求澄清: LLM 推理 user_input='{user_input[:50]}'")

        # 识别已提供和缺失的字段
        identified_fields: List[str] = []
        missing_fields: List[str] = []

        if user_input:
            identified_fields.append("需求描述")
        else:
            missing_fields.append("需求描述")

        if purchase_history:
            identified_fields.append("历史采购参考")
        if not stock_info:
            missing_fields.append("库存信息")
        if not budget_info:
            missing_fields.append("预算信息")

        # 计算完整度
        total_fields = max(len(identified_fields) + len(missing_fields), 1)
        completeness_score = round(len(identified_fields) / total_fields, 2)

        # 生成澄清问题（结构化）
        clarification_questions: List[Dict[str, Any]] = [
            {
                "id": "q1",
                "field": "物品明细",
                "question": "请明确采购物品的具体名称、规格和型号",
                "importance": "critical",
                "current_value": user_input if user_input else None,
            },
            {
                "id": "q2",
                "field": "采购数量",
                "question": "您期望的采购数量是多少？",
                "importance": "critical",
                "current_value": None,
            },
            {
                "id": "q3",
                "field": "预算",
                "question": "是否有指定的预算限制？",
                "importance": "high",
                "current_value": f"可用预算: ¥{budget_info.get('remaining', '未知')}" if budget_info else None,
            },
            {
                "id": "q4",
                "field": "交货时间",
                "question": "期望的交货时间？",
                "importance": "medium",
                "current_value": None,
            },
        ]

        if purchase_history:
            clarification_questions.append({
                "id": "q5",
                "field": "供应商偏好",
                "question": "您是否考虑复用之前的供应商？",
                "importance": "medium",
                "current_value": None,
            })

        # 结构化分析结果
        analysis: Dict[str, Any] = {
            "category": "采购需求",
            "is_clear": completeness_score >= 0.7,
            "completeness_score": completeness_score,
            "identified_fields": identified_fields,
            "missing_fields": missing_fields,
            "anomalies": [],
            "rationale": f"需求完整度 {completeness_score*100:.0f}%，{'需求基本清晰' if completeness_score >= 0.7 else '需要补充信息'}",
        }

        return {
            "requirement_analysis": analysis,
            "clarification_questions": clarification_questions,
            "stream_output": analysis["rationale"],
            "current_node": "reasoning",
        }
    except Exception as e:
        logger.error(f"需求澄清推理失败: {e}")
        return {
            "error_code": "GRAPH_REASONING_ERROR",
            "error_message": str(e),
            "stream_output": f"需求分析失败: {str(e)}",
            "current_node": "reasoning",
        }


async def result_format_node(state: RequirementGraphState) -> dict:
    """结果格式化：生成完整的需求澄清报告"""
    analysis = state.get("requirement_analysis", {})
    questions = state.get("clarification_questions", [])

    formatted_parts: List[str] = []

    formatted_parts.append("## 需求澄清报告")
    formatted_parts.append("")

    if analysis:
        formatted_parts.append(f"- **需求类型**: {analysis.get('category', '未知')}")
        formatted_parts.append(f"- **完整度**: {analysis.get('completeness_score', 0) * 100:.0f}%")
        formatted_parts.append(f"- **状态**: {'✅ 基本清晰' if analysis.get('is_clear') else '⚠️ 需要补充'}")
        formatted_parts.append(f"- **分析**: {analysis.get('rationale', '')}")
        formatted_parts.append("")

    if questions:
        formatted_parts.append("## 需要补充的信息:")
        formatted_parts.append("")
        for q in questions:
            importance_icon = {"critical": "❌", "high": "⚠️", "medium": "ℹ️"}.get(q.get("importance", ""), "")
            formatted_parts.append(f"{importance_icon} **{q.get('question', '')}**")
            if q.get("current_value"):
                formatted_parts.append(f"   当前值: {q['current_value']}")
            formatted_parts.append("")

    output = "\n".join(formatted_parts)

    return {
        "formatted_output": output,
        "stream_output": output,
        "current_node": "result_format",
    }


requirement_graph = create_requirement_graph()
