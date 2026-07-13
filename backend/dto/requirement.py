# backend/dto/requirement.py

from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field


class RequirementAnalysisField(BaseModel):
    """需求分析字段"""
    found: List[str] = Field(default_factory=list, description="已明确字段")
    missing: List[str] = Field(default_factory=list, description="缺失字段")
    ambiguous: List[str] = Field(default_factory=list, description="模糊字段")


class RequirementAnomaly(BaseModel):
    """需求异常"""
    type: str = Field(description="异常类型")
    severity: str = Field(description="严重程度: high/medium/low")
    detail: str = Field(description="异常详情")
    suggestion: str = Field(description="建议")


class BudgetAssessment(BaseModel):
    """预算评估"""
    estimated_total: float = Field(description="预估总金额")
    budget_available: float = Field(description="可用预算")
    is_sufficient: bool = Field(description="预算是否充足")
    gap: float = Field(default=0, description="缺口金额")
    suggestion: str = Field(default="", description="建议")


class ClarificationQuestion(BaseModel):
    """澄清问题"""
    id: str = Field(description="问题编号")
    field: str = Field(description="关联字段")
    question: str = Field(description="问题内容")
    priority: str = Field(description="优先级: high/medium/low")
    expected_answer_format: str = Field(default="", description="期望回答格式")


class RequirementAnalysisResult(BaseModel):
    """需求分析结果"""
    category: str = Field(description="需求类别")
    is_clear: bool = Field(description="需求是否清晰")
    completeness_score: float = Field(description="完整度评分 0-1")
    fields: RequirementAnalysisField = Field(description="字段分析")
    anomalies: List[RequirementAnomaly] = Field(default_factory=list, description="异常列表")
    budget_assessment: BudgetAssessment = Field(description="预算评估")
    clarification_questions: List[ClarificationQuestion] = Field(
        default_factory=list, description="澄清问题"
    )
    summary: str = Field(description="分析摘要")


class MissingFieldItem(BaseModel):
    """缺失字段项（前端交互用）"""
    field: str = Field(description="字段名称")
    question: str = Field(description="补充提示")
    level: str = Field(description="重要程度: required / recommended / optional")
    answer: str = Field(default="", description="用户填写的答案")


class StructuredAnalysisResult(BaseModel):
    """结构化分析结果（前端消费）"""
    category: str = Field(description="需求类别")
    is_clear: bool = Field(description="需求是否清晰")
    completeness_score: int = Field(description="完整度评分 0-100")
    identified_fields: List[str] = Field(default_factory=list, description="已识别字段")
    missing_fields: List[MissingFieldItem] = Field(default_factory=list, description="缺失字段")
    anomalies: List[Dict[str, Any]] = Field(default_factory=list, description="异常列表")
    budget: Dict[str, Any] = Field(default_factory=dict, description="预算状态")
    stock: List[Dict[str, Any]] = Field(default_factory=list, description="库存状态")
    summary: str = Field(description="分析摘要")


# ── 需求分析状态持久化 DTO ──────────────────────────────────

class RequirementSaveRequest(BaseModel):
    """保存需求分析状态请求"""
    session_id: str
    stage: str = Field(description="当前阶段: idle/streaming/analyzed/submitted")
    query_text: str = ""
    analysis: Optional[Dict[str, Any]] = None
    markdown_content: str = ""
    filled_fields: Dict[str, str] = Field(default_factory=dict, description="用户已填写的字段")
    locked: bool = False


class RequirementStateResponse(BaseModel):
    """需求分析状态响应"""
    session_id: str
    stage: str
    query_text: str
    analysis: Optional[Dict[str, Any]] = None
    markdown_content: str = ""
    filled_fields: Dict[str, str] = Field(default_factory=dict)
    locked: bool = False


class RequirementHistoryItem(BaseModel):
    """需求分析历史列表项"""
    session_id: str
    title: str
    query_text: str
    stage: str
    locked: bool
    created_at: str
    updated_at: str


class RequirementHistoryResponse(BaseModel):
    """需求分析历史列表响应"""
    items: List[RequirementHistoryItem]
    total: int
    page: int
    page_size: int
