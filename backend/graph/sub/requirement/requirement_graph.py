# backend/graph/sub/requirement/requirement_graph.py

from typing import Literal

from langgraph.graph import StateGraph, START, END
from loguru import logger

from backend.graph.checkpoint.checkpoint_config import create_redis_saver
from backend.graph.sub.requirement.nodes.context_prepare import ContextPrepareNode
from backend.graph.sub.requirement.nodes.reasoning import ReasoningNode
from backend.graph.sub.requirement.nodes.result_format import ResultFormatNode
from backend.graph.sub.requirement.state import RequirementGraphState


def create_requirement_graph() -> StateGraph:
    """创建采购需求澄清 Sub Graph（固定 3 节点：context_prepare / reasoning / result_format）"""
    workflow = StateGraph(RequirementGraphState)

    # 实例化节点（BaseNode.__call__ 作为 LangGraph 节点入口）
    context_prepare = ContextPrepareNode()
    reasoning = ReasoningNode()
    result_format = ResultFormatNode()

    workflow.add_node("context_prepare", context_prepare)
    workflow.add_node("reasoning", reasoning)
    workflow.add_node("result_format", result_format)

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


requirement_graph = create_requirement_graph()
