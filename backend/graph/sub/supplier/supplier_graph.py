# backend/graph/sub/supplier/supplier_graph.py

from typing import Literal

from langgraph.graph import StateGraph, START, END
from loguru import logger

from backend.graph.checkpoint.checkpoint_config import create_redis_saver
from backend.graph.sub.supplier.nodes.context_prepare import ContextPrepareNode
from backend.graph.sub.supplier.nodes.reasoning import ReasoningNode
from backend.graph.sub.supplier.nodes.result_format import ResultFormatNode
from backend.graph.sub.supplier.state import SupplierGraphState


def create_supplier_graph() -> StateGraph:
    """创建供应商评估 Sub Graph（固定 3 节点：context_prepare / reasoning / result_format）"""
    workflow = StateGraph(SupplierGraphState)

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
    logger.info("Supplier Graph 编译完成（RedisSaver，3 节点）")
    return compiled_graph


def route_after_prepare(state: SupplierGraphState) -> Literal["continue", "end"]:
    """条件路由：数据就绪 → 继续推理，否则 → 结束"""
    if state.get("error_code"):
        return "end"
    return "continue"


supplier_graph = create_supplier_graph()
