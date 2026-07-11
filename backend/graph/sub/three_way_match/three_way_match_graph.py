# backend/graph/sub/three_way_match/three_way_match_graph.py

from typing import Literal

from langgraph.graph import StateGraph, START, END
from loguru import logger

from backend.graph.checkpoint.checkpoint_config import create_redis_saver
from backend.graph.sub.three_way_match.state import ThreeWayMatchState
from backend.graph.sub.three_way_match.nodes.file_parse import FileParseNode
from backend.graph.sub.three_way_match.nodes.data_prepare import DataPrepareNode
from backend.graph.sub.three_way_match.nodes.match_compare import MatchCompareNode
from backend.graph.sub.three_way_match.nodes.report_generate import ReportGenerateNode


def create_three_way_match_graph() -> StateGraph:
    """创建三单匹配 Sub Graph

    节点流程：
    - 有文件 → file_parse → data_prepare(选填) → match_compare → report_generate
    - 无文件 → data_prepare → match_compare → report_generate
    """
    workflow = StateGraph(ThreeWayMatchState)

    file_parse = FileParseNode()
    data_prepare = DataPrepareNode()
    match_compare = MatchCompareNode()
    report_generate = ReportGenerateNode()

    workflow.add_node("file_parse", file_parse)
    workflow.add_node("data_prepare", data_prepare)
    workflow.add_node("match_compare", match_compare)
    workflow.add_node("report_generate", report_generate)

    # START → 判断是否有文件 → file_parse 或 data_prepare
    workflow.add_conditional_edges(
        START,
        route_start,
        {"file_parse": "file_parse", "data_prepare": "data_prepare"},
    )

    # file_parse → data_prepare（补查 MCP 数据）或直接 match_compare
    workflow.add_conditional_edges(
        "file_parse",
        route_after_file_parse,
        {"data_prepare": "data_prepare", "match_compare": "match_compare", "end": END},
    )

    # data_prepare → match_compare 或 END
    workflow.add_conditional_edges(
        "data_prepare",
        route_after_prepare,
        {"continue": "match_compare", "end": END},
    )

    workflow.add_edge("match_compare", "report_generate")
    workflow.add_edge("report_generate", END)

    saver = create_redis_saver(ttl=3600)
    compiled_graph = workflow.compile(checkpointer=saver)
    logger.info("ThreeWayMatch Graph 编译完成（含文件解析 + PDF 报告）")
    return compiled_graph


# ── 路由函数 ───────────────────────────────────────────────────

def route_start(state: ThreeWayMatchState) -> Literal["file_parse", "data_prepare"]:
    """入口路由：有文件路径 → 文件解析，否则 → MCP 查库"""
    if state.get("po_file_path") or state.get("receipt_file_path") or state.get("invoice_file_path"):
        return "file_parse"
    return "data_prepare"


def route_after_file_parse(state: ThreeWayMatchState) -> Literal["data_prepare", "match_compare", "end"]:
    """文件解析后路由：有 ID 可补查 → data_prepare，否则直接比对"""
    if state.get("error_code"):
        return "end"
    if state.get("po_id") or state.get("receipt_id") or state.get("invoice_id"):
        return "data_prepare"
    return "match_compare"


def route_after_prepare(state: ThreeWayMatchState) -> Literal["continue", "end"]:
    """数据就绪检查"""
    if state.get("error_code"):
        return "end"
    data_count = sum([
        bool(state.get("purchase_order") or state.get("po_parsed")),
        bool(state.get("receipt_order") or state.get("receipt_parsed")),
        bool(state.get("invoice") or state.get("invoice_parsed")),
    ])
    return "continue" if data_count >= 2 else "end"


three_way_match_graph = create_three_way_match_graph()
