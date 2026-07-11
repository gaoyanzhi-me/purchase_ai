# backend/graph/sub/supplier/state.py

from typing import Dict, Any, List

from backend.graph.state import SubGraphBaseState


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
    structured_data: Dict[str, Any]  # 结构化评估结果，供前端消费
