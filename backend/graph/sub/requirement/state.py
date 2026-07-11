# backend/graph/sub/requirement/state.py

from typing import Dict, Any, List

from backend.graph.state import SubGraphBaseState


class RequirementGraphState(SubGraphBaseState):
    """采购需求澄清 Graph State（设计文档对齐：固定 7 个特有字段）"""
    user_requirement: str
    purchase_history: List[Dict[str, Any]]
    stock_info: List[Dict[str, Any]]
    budget_info: Dict[str, Any]
    requirement_analysis: Dict[str, Any]
    clarification_questions: List[Dict[str, Any]]
    formatted_output: str
    structured_data: Dict[str, Any]  # 结构化分析结果，供前端消费
