# backend/graph/sub/three_way_match/state.py

from typing import Dict, Any, List

from backend.graph.state import SubGraphBaseState


# 四维匹配引擎权重
MATCH_WEIGHTS = {
    "quantity": 0.30,
    "amount": 0.30,
    "items": 0.25,
    "dates": 0.15,
}


class ThreeWayMatchState(SubGraphBaseState):
    """三单匹配 Graph State"""
    # 文档标识符（通过 MCP 查库场景）
    po_id: str
    receipt_id: str
    invoice_id: str

    # 文件路径（文件上传场景）— 三个文档各一个路径
    po_file_path: str
    receipt_file_path: str
    invoice_file_path: str

    # 文件解析结果（Qwen-VL 提取的字段）
    po_parsed: Dict[str, Any]
    receipt_parsed: Dict[str, Any]
    invoice_parsed: Dict[str, Any]

    # MCP 查询结果
    purchase_order: Dict[str, Any]
    receipt_order: Dict[str, Any]
    invoice: Dict[str, Any]

    # 匹配结果
    match_result: Dict[str, Any]
    discrepancies: List[Dict[str, Any]]
    suggested_actions: List[str]
    formatted_output: str

    # PDF 报告路径
    report_file_path: str
