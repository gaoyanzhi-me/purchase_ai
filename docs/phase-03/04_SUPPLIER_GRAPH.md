# 04 Supplier Graph — 供应商综合评估

> **文档版本:** v1.0
>
> **所属阶段:** Phase 03 — LangGraph Architecture
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / 01_LANGGRAPH_ARCHITECTURE.md / 02_MAIN_GRAPH.md
>
> **冻结原则:** Supplier Graph 的 State Schema、3 个 Node、MCP 调用列表、评分模型不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Supplier Graph 节点（固定 3 个）。
严禁修改评分维度与权重。
严禁修改 MCP Tool 调用列表。
严禁在 Graph 中直接访问数据库。
严禁在 Graph 中包含 SQL。
严禁硬编码 Prompt 文本。
```

---

## 1. 文档目标

定义供应商综合评估 Sub Graph 的完整设计，包括：

- 3 个 Node 的完整设计
- 供应商评估 State Schema
- 6 维度评分模型
- MCP 调用清单
- Prompt 模板
- DTO 定义

---

## 2. 业务流程

```mermaid
stateDiagram-v2
    [*] --> ContextPrepare: Main Graph 路由

    state ContextPrepare {
        [*] --> QuerySupplierList: 查询供应商列表
        QuerySupplierList --> QuerySupplierDetail: 查询供应商详情
        QuerySupplierDetail --> QueryDeliveryRecords: 查询历史交付记录
        QueryDeliveryRecords --> QueryQualityMetrics: 查询质量指标
        QueryQualityMetrics --> ContextReady: 数据就绪
    }

    state Reasoning {
        [*] --> ScoreByDimensions: 六维度评分
        ScoreByDimensions --> IdentifyRisks: 风险识别
        IdentifyRisks --> RankSuppliers: 供应商排序
        RankSuppliers --> GenerateRecommendation: 生成建议
        GenerateRecommendation --> ReasoningDone: 推理完成
    }

    state ResultFormat {
        [*] --> BuildScoreTable: 构建评分表
        BuildScoreTable --> BuildRiskList: 构建风险清单
        BuildRiskList --> BuildComparison: 构建对比表
        BuildComparison --> FormatDone: 格式化完成
    }

    ContextPrepare --> Reasoning: 数据就绪
    Reasoning --> ResultFormat: 推理完成
    ResultFormat --> [*]: 返回 Main Graph

    ContextPrepare --> ErrorHandler: MCP 调用失败
    Reasoning --> ErrorHandler: LLM 调用失败
    ErrorHandler --> [*]: 返回错误
```

### 2.1 评分模型

采用 6 维度加权评分模型，满分 100 分：

| 维度 | 权重 | 满分 | 数据来源 | 说明 |
|------|------|------|---------|------|
| 价格竞争力 | 25% | 25 | SRM MCP 报价数据 | 报价越低得分越高 |
| 交付准时率 | 20% | 20 | SRM MCP 交付记录 | 准时率 × 20 |
| 质量合格率 | 20% | 20 | SRM MCP 质检记录 | 合格率 × 20 |
| 售后服务 | 15% | 15 | SRM MCP 售后评价 | 综合评分 |
| 企业资质 | 10% | 10 | Supplier MCP 资质信息 | 资质等级映射 |
| 合作历史 | 10% | 10 | ERP MCP 历史订单 | 合作次数与金额 |

---

## 3. State 定义

### 3.1 扩展 State Schema

```python
# backend/graph/sub/supplier_graph.py (State 定义部分)

from typing import TypedDict, List, Optional, Annotated, Dict, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class SupplierGraphState(TypedDict, total=False):
    """供应商评估 Graph State"""

    # ===== 继承基础字段 =====
    session_id: str
    user_id: str
    tenant_id: str
    messages: Annotated[List[BaseMessage], add_messages]
    business_context: Dict[str, Any]
    mcp_results: List[Dict[str, Any]]
    stream_buffer: List[str]
    stream_output: str
    current_node: str
    node_results: Dict[str, Any]
    retry_count: int
    max_retries: int
    error_code: str
    error_message: str

    # ===== 供应商特有字段 =====

    # 用户查询上下文
    user_query: str
    """用户对供应商的查询描述"""

    target_suppliers: List[str]
    """目标供应商名称列表（如用户指定）"""

    supplier_category: str
    """采购品类"""

    # MCP 查询结果
    supplier_list: List[Dict[str, Any]]
    """供应商基本列表
    [{
        "supplier_id": "SUP-001",
        "supplier_name": "北京联想科技有限公司",
        "category": "IT设备",
        "contact": "张三",
        "phone": "13800138000",
        "registered_capital": 50000000,
        "established_year": 2000,
    }]
    """

    quotation_data: List[Dict[str, Any]]
    """报价数据
    [{
        "supplier_id": "SUP-001",
        "item_name": "联想笔记本电脑 X1",
        "unit_price": 8500.00,
        "discount": 0.05,
        "final_price": 8075.00,
        "min_quantity": 10,
        "valid_until": "2026-12-31",
    }]
    """

    delivery_records: List[Dict[str, Any]]
    """交付记录
    [{
        "supplier_id": "SUP-001",
        "total_orders": 150,
        "on_time_orders": 142,
        "on_time_rate": 0.947,
        "avg_delivery_days": 28,
        "late_orders": 8,
        "late_avg_days": 5.2,
    }]
    """

    quality_metrics: List[Dict[str, Any]]
    """质量指标
    [{
        "supplier_id": "SUP-001",
        "total_inspections": 200,
        "passed_inspections": 196,
        "pass_rate": 0.98,
        "defect_rate": 0.02,
        "return_rate": 0.01,
    }]
    """

    qualification_data: List[Dict[str, Any]]
    """资质信息
    [{
        "supplier_id": "SUP-001",
        "certifications": ["ISO9001", "ISO14001", "AAA信用等级"],
        "industry_experience_years": 20,
        "major_clients": ["企业A", "企业B"],
        "qualification_level": "A",
    }]
    """

    after_service_records: List[Dict[str, Any]]
    """售后服务记录
    [{
        "supplier_id": "SUP-001",
        "service_requests": 50,
        "resolved_in_24h": 45,
        "resolution_rate": 0.90,
        "avg_response_hours": 4.5,
        "customer_satisfaction": 4.2,
    }]
    """

    # LLM 评估结果
    supplier_evaluations: List[Dict[str, Any]]
    """供应商评估结果列表
    [{
        "supplier_id": "SUP-001",
        "supplier_name": "北京联想科技有限公司",
        "total_score": 88.5,
        "dimension_scores": {
            "price_competitiveness": {"score": 20, "max": 25},
            "delivery_reliability": {"score": 19, "max": 20},
            "quality_pass_rate": {"score": 19.6, "max": 20},
            "after_service": {"score": 13, "max": 15},
            "qualification": {"score": 9, "max": 10},
            "cooperation_history": {"score": 7.9, "max": 10}
        },
        "risk_items": [
            {
                "type": "price_risk",
                "level": "low",
                "detail": "报价有效期即将到期"
            }
        ],
        "strengths": ["质量合格率高", "交付准时"],
        "weaknesses": ["售后响应较慢"],
        "recommendation": "recommended",
        "rank": 1
    }]
    """

    formatted_output: str
    """格式化后的最终输出"""
```

---

## 4. Node 设计

### 4.1 context_prepare 节点

```python
# backend/graph/sub/supplier_graph.py (context_prepare 节点)

from typing import Dict, Any
from loguru import logger
from backend.graph.mcp.mcp_gateway import MCPGateway, MCPToolCall


async def supplier_context_prepare(
    state: SupplierGraphState,
    mcp_gateway: MCPGateway,
) -> SupplierGraphState:
    """供应商评估 - 上下文准备节点

    并行调用 MCP 获取供应商数据:
    1. SRM MCP: 报价、交付、质量
    2. Supplier MCP: 企业资质、售后服务
    """
    state["current_node"] = "context_prepare"

    target_suppliers = state.get("target_suppliers", [])
    supplier_category = state.get("supplier_category", "")

    try:
        # 并行调用 5 个 MCP
        calls = [
            MCPToolCall(
                server_name="srm",
                tool_name="query_suppliers",
                params={
                    "supplier_names": target_suppliers,
                    "category": supplier_category,
                },
            ),
            MCPToolCall(
                server_name="srm",
                tool_name="query_quotations",
                params={
                    "supplier_names": target_suppliers,
                    "category": supplier_category,
                },
            ),
            MCPToolCall(
                server_name="srm",
                tool_name="query_delivery_records",
                params={
                    "supplier_names": target_suppliers,
                    "period_months": 12,
                },
            ),
            MCPToolCall(
                server_name="srm",
                tool_name="query_quality_metrics",
                params={
                    "supplier_names": target_suppliers,
                    "period_months": 12,
                },
            ),
            MCPToolCall(
                server_name="supplier",
                tool_name="query_qualifications",
                params={
                    "supplier_names": target_suppliers,
                },
            ),
            MCPToolCall(
                server_name="supplier",
                tool_name="query_after_service",
                params={
                    "supplier_names": target_suppliers,
                    "period_months": 12,
                },
            ),
        ]

        logger.info(f"并行调用 6 个 MCP")
        results = await mcp_gateway.batch_call(calls)

        # 处理结果
        for result in results:
            state["mcp_results"].append({
                "server": result.server_name,
                "tool": result.tool_name,
                "success": result.success,
                "data": result.data,
                "error": result.error,
            })

            if result.success and result.data:
                if result.tool_name == "query_suppliers":
                    state["supplier_list"] = result.data.get("suppliers", [])
                elif result.tool_name == "query_quotations":
                    state["quotation_data"] = result.data.get("quotations", [])
                elif result.tool_name == "query_delivery_records":
                    state["delivery_records"] = result.data.get("records", [])
                elif result.tool_name == "query_quality_metrics":
                    state["quality_metrics"] = result.data.get("metrics", [])
                elif result.tool_name == "query_qualifications":
                    state["qualification_data"] = result.data.get("qualifications", [])
                elif result.tool_name == "query_after_service":
                    state["after_service_records"] = result.data.get("records", [])

        supplier_count = len(state.get("supplier_list", []))
        logger.info(f"供应商数据准备完成: {supplier_count} 个供应商")

        state["node_results"]["context_prepare"] = {
            "status": "success",
            "supplier_count": supplier_count,
            "quotation_count": len(state.get("quotation_data", [])),
            "delivery_count": len(state.get("delivery_records", [])),
        }

        return state

    except Exception as e:
        logger.error(f"context_prepare 异常: {e}")
        state["error_code"] = "4030"
        state["error_message"] = f"供应商数据获取失败: {str(e)}"
        state["node_results"]["context_prepare"] = {
            "status": "failed",
            "reason": str(e),
        }
        return state
```

### 4.2 reasoning 节点

```python
# backend/graph/sub/supplier_graph.py (reasoning 节点)

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import json
from loguru import logger


SUPPLIER_EVALUATION_PROMPT = """你是供应商评估专家。根据提供的供应商数据进行综合评分与风险分析。

## 数据

### 供应商列表
{supplier_list}

### 报价数据
{quotation_data}

### 交付记录
{delivery_records}

### 质量指标
{quality_metrics}

### 企业资质
{qualification_data}

### 售后服务
{after_service_records}

## 评分模型（满分 100 分）

| 维度 | 权重 | 满分 | 评分规则 |
|------|------|------|---------|
| 价格竞争力 | 25% | 25 | 报价在同品类中排序：前20%得25，前40%得20，前60%得15，前80%得10，其余5 |
| 交付准时率 | 20% | 20 | 准时率 × 20 |
| 质量合格率 | 20% | 20 | 合格率 × 20 |
| 售后服务 | 15% | 15 | 解决率 × 10 + 满意度(满分5分) × 1 |
| 企业资质 | 10% | 10 | A级10分, B级7分, C级5分, D级2分 |
| 合作历史 | 10% | 10 | 合作次数: >100次10分, >50次7分, >20次5分, >5次3分, ≤5次1分 |

## 风险识别

| 风险类型 | 判断条件 |
|---------|---------|
| price_risk | 报价高于品类均价 20% 以上 |
| delivery_risk | 准时率低于 80% |
| quality_risk | 合格率低于 90% |
| service_risk | 售后解决率低于 70% |
| qualification_risk | 缺少关键资质证书 |
| dependency_risk | 单一供应商，缺少备选 |

## 输出格式

严格按以下 JSON 输出:

```json
{
    "evaluations": [
        {
            "supplier_id": "SUP-001",
            "supplier_name": "供应商名称",
            "total_score": 88.5,
            "dimension_scores": {
                "price_competitiveness": {"score": 20, "max": 25, "detail": ""},
                "delivery_reliability": {"score": 19, "max": 20, "detail": ""},
                "quality_pass_rate": {"score": 19.6, "max": 20, "detail": ""},
                "after_service": {"score": 13, "max": 15, "detail": ""},
                "qualification": {"score": 9, "max": 10, "detail": ""},
                "cooperation_history": {"score": 7.9, "max": 10, "detail": ""}
            },
            "risk_items": [],
            "strengths": [],
            "weaknesses": [],
            "recommendation": "recommended",
            "rank": 1
        }
    ],
    "summary": "评估总结"
}
```

recommendation 取值:
- "recommended": 总分 ≥ 80，无高风险
- "conditional": 60 ≤ 总分 < 80
- "not_recommended": 总分 < 60 或存在高风险
"""


async def supplier_reasoning(
    state: SupplierGraphState,
    llm: ChatOpenAI,
) -> SupplierGraphState:
    """供应商评估 - 推理节点"""
    state["current_node"] = "reasoning"

    try:
        prompt = SUPPLIER_EVALUATION_PROMPT.format(
            supplier_list=json.dumps(state.get("supplier_list", []), ensure_ascii=False, indent=2),
            quotation_data=json.dumps(state.get("quotation_data", []), ensure_ascii=False, indent=2),
            delivery_records=json.dumps(state.get("delivery_records", []), ensure_ascii=False, indent=2),
            quality_metrics=json.dumps(state.get("quality_metrics", []), ensure_ascii=False, indent=2),
            qualification_data=json.dumps(state.get("qualification_data", []), ensure_ascii=False, indent=2),
            after_service_records=json.dumps(state.get("after_service_records", []), ensure_ascii=False, indent=2),
        )

        response = await llm.ainvoke([
            SystemMessage(content="你是供应商评估专家，严格按 JSON 格式输出评分结果。"),
            HumanMessage(content=prompt),
        ])

        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        result = json.loads(content)
        evaluations = result.get("evaluations", [])

        # 按总分排序
        evaluations.sort(key=lambda x: x.get("total_score", 0), reverse=True)
        for i, ev in enumerate(evaluations):
            ev["rank"] = i + 1

        state["supplier_evaluations"] = evaluations

        logger.info(
            f"供应商评估完成: {len(evaluations)} 个供应商, "
            f"最高分 {evaluations[0]['total_score'] if evaluations else 0}"
        )

        state["node_results"]["reasoning"] = {
            "status": "success",
            "evaluation_count": len(evaluations),
        }

        return state

    except Exception as e:
        logger.error(f"reasoning 节点异常: {e}")
        state["error_code"] = "4050"
        state["error_message"] = f"供应商评估失败: {str(e)}"
        state["node_results"]["reasoning"] = {"status": "failed", "reason": str(e)}
        return state
```

### 4.3 result_format 节点

```python
# backend/graph/sub/supplier_graph.py (result_format 节点)

from loguru import logger


async def supplier_result_format(state: SupplierGraphState) -> SupplierGraphState:
    """供应商评估 - 结果格式化节点"""
    state["current_node"] = "result_format"

    evaluations = state.get("supplier_evaluations", [])

    lines = []
    lines.append("## 供应商综合评估报告")
    lines.append("")

    if not evaluations:
        lines.append("未找到符合条件的供应商。")
        state["formatted_output"] = "\n".join(lines)
        state["stream_output"] = state["formatted_output"]
        return state

    # 1. 总体排名
    lines.append("### 评估排名")
    lines.append("")
    lines.append("| 排名 | 供应商 | 总分 | 价格(25) | 交付(20) | 质量(20) | 售后(15) | 资质(10) | 合作(10) | 建议 |")
    lines.append("|------|--------|------|----------|----------|----------|----------|----------|----------|------|")

    for ev in evaluations:
        ds = ev.get("dimension_scores", {})
        rec = ev.get("recommendation", "")
        rec_label = {"recommended": "推荐", "conditional": "有条件推荐", "not_recommended": "不推荐"}.get(rec, rec)
        lines.append(
            f"| {ev['rank']} "
            f"| {ev['supplier_name']} "
            f"| {ev['total_score']:.1f} "
            f"| {ds.get('price_competitiveness', {}).get('score', 0)} "
            f"| {ds.get('delivery_reliability', {}).get('score', 0)} "
            f"| {ds.get('quality_pass_rate', {}).get('score', 0)} "
            f"| {ds.get('after_service', {}).get('score', 0)} "
            f"| {ds.get('qualification', {}).get('score', 0)} "
            f"| {ds.get('cooperation_history', {}).get('score', 0)} "
            f"| {rec_label} |"
        )

    lines.append("")

    # 2. 每个供应商的详细分析
    for ev in evaluations:
        lines.append(f"### {ev['supplier_name']} — 详细分析")
        lines.append("")

        # 优势
        strengths = ev.get("strengths", [])
        if strengths:
            lines.append("**优势:**")
            for s in strengths:
                lines.append(f"- {s}")
            lines.append("")

        # 劣势
        weaknesses = ev.get("weaknesses", [])
        if weaknesses:
            lines.append("**改进点:**")
            for w in weaknesses:
                lines.append(f"- {w}")
            lines.append("")

        # 风险
        risks = ev.get("risk_items", [])
        if risks:
            lines.append("**风险项:**")
            lines.append("")
            level_icon = {"high": "高", "medium": "中", "low": "低"}
            for r in risks:
                level = level_icon.get(r.get("level", ""), "")
                lines.append(f"- **[{level}风险]** {r.get('type')}: {r.get('detail')}")
            lines.append("")

    # 3. 最终建议
    lines.append("### 综合建议")
    lines.append("")
    top = evaluations[0] if evaluations else None
    if top:
        lines.append(f"首选推荐: **{top['supplier_name']}** (评分: {top['total_score']:.1f})")

    lines.append("")
    lines.append("> 评估说明: 评分基于价格竞争力、交付准时率、质量合格率、售后服务、企业资质、合作历史六个维度加权计算。")

    output = "\n".join(lines)
    state["formatted_output"] = output
    state["stream_output"] = output

    state["node_results"]["result_format"] = {
        "status": "success",
        "output_length": len(output),
    }

    logger.info(f"供应商评估输出格式化完成: {len(output)} 字符")
    return state
```

---

## 5. Edge 与条件路由

### 5.1 固定边

| 源节点 | 目标节点 | 说明 |
|--------|---------|------|
| entry_point | context_prepare | Sub Graph 入口 |
| context_prepare | reasoning | 数据准备完成后推理 |
| reasoning | result_format | 推理完成后格式化 |
| result_format | END | 返回 Main Graph |

### 5.2 Graph 构建代码

```python
from langgraph.graph import StateGraph, END


def build_supplier_graph() -> StateGraph:
    """构建供应商评估 Sub Graph"""
    workflow = StateGraph(SupplierGraphState)

    workflow.add_node("context_prepare", supplier_context_prepare)
    workflow.add_node("reasoning", supplier_reasoning)
    workflow.add_node("result_format", supplier_result_format)

    workflow.set_entry_point("context_prepare")
    workflow.add_edge("context_prepare", "reasoning")
    workflow.add_edge("reasoning", "result_format")
    workflow.add_edge("result_format", END)

    return workflow.compile()
```

### 5.2 条件边

| 条件 | 源节点 | 条件逻辑 | 目标节点 |
|------|--------|---------|---------|
| 全部 MCP 失败 | context_prepare | `supplier_list` 为空 且 error_code 非空 | END（返回错误） |
| 数据为空 | context_prepare | `supplier_list` 为空 但无错误 | END（返回"未找到供应商"） |
| 推理异常 | reasoning | error_code 非空 | END（返回错误） |

### 5.3 带条件路由的 Graph 构建

```python
# backend/graph/sub/supplier_graph.py (完整构建)

from langgraph.graph import StateGraph, END


def _should_continue_after_context(state: SupplierGraphState) -> str:
    """context_prepare 后的路由决策"""
    if state.get("error_code"):
        return "end"
    if not state.get("supplier_list"):
        return "end"
    return "reasoning"


def _should_continue_after_reasoning(state: SupplierGraphState) -> str:
    """reasoning 后的路由决策"""
    if state.get("error_code"):
        return "end"
    return "result_format"


def build_supplier_graph() -> StateGraph:
    """构建供应商评估 Sub Graph（含条件路由）"""
    workflow = StateGraph(SupplierGraphState)

    workflow.add_node("context_prepare", supplier_context_prepare)
    workflow.add_node("reasoning", supplier_reasoning)
    workflow.add_node("result_format", supplier_result_format)

    workflow.set_entry_point("context_prepare")

    workflow.add_conditional_edges(
        "context_prepare",
        _should_continue_after_context,
        {
            "reasoning": "reasoning",
            "end": END,
        },
    )
    workflow.add_conditional_edges(
        "reasoning",
        _should_continue_after_reasoning,
        {
            "result_format": "result_format",
            "end": END,
        },
    )
    workflow.add_edge("result_format", END)

    return workflow.compile(
        checkpointer=None,  # 由 LangGraph Manager 注入
        interrupt_before=None,
    )
```

---

## 6. Streaming 流式输出

### 6.1 流式策略

Supplier Graph 采用 **Token 级流式** + **节点级事件** 双重流式输出：

| 阶段 | 流式方式 | 输出内容 | 前端显示 |
|------|---------|---------|---------|
| context_prepare | 节点事件 | 数据准备进度 | 进度条: "正在查询供应商数据..." |
| reasoning | Token 流式 | LLM 推理 Token | 逐字显示分析文本 |
| result_format | 块流式 | 格式化后的完整输出 | Markdown 表格渲染 |

### 6.2 流式实现

```python
# backend/graph/sub/supplier_graph.py (Streaming 实现)

from typing import AsyncGenerator, Dict, Any
from loguru import logger


async def supplier_graph_stream(
    state: SupplierGraphState,
    mcp_gateway: MCPGateway,
    llm: ChatOpenAI,
    checkpointer: Any,
) -> AsyncGenerator[Dict[str, Any], None]:
    """供应商评估 Graph - 流式执行器

    通过 async generator 逐事件推送 SSE 消息。
    """
    # 1. context_prepare
    yield {
        "event": "node_start",
        "node": "context_prepare",
        "message": "正在查询供应商数据...",
        "timestamp": state.get("session_id", ""),
    }
    state = await supplier_context_prepare(state, mcp_gateway)
    yield {
        "event": "node_end",
        "node": "context_prepare",
        "result": state.get("node_results", {}).get("context_prepare", {}),
    }

    if state.get("error_code"):
        yield {
            "event": "error",
            "code": state["error_code"],
            "message": state.get("error_message", ""),
        }
        return

    # 2. reasoning（Token 级流式）
    yield {
        "event": "node_start",
        "node": "reasoning",
        "message": "正在进行供应商评估分析...",
    }

    # Token 流式 —— 通过 LLM streaming
    from langchain_core.messages import HumanMessage, SystemMessage

    prompt = SUPPLIER_EVALUATION_PROMPT.format(
        supplier_list=json.dumps(state.get("supplier_list", []), ensure_ascii=False, indent=2),
        quotation_data=json.dumps(state.get("quotation_data", []), ensure_ascii=False, indent=2),
        delivery_records=json.dumps(state.get("delivery_records", []), ensure_ascii=False, indent=2),
        quality_metrics=json.dumps(state.get("quality_metrics", []), ensure_ascii=False, indent=2),
        qualification_data=json.dumps(state.get("qualification_data", []), ensure_ascii=False, indent=2),
        after_service_records=json.dumps(state.get("after_service_records", []), ensure_ascii=False, indent=2),
    )

    full_response = ""
    async for chunk in llm.astream([
        SystemMessage(content="你是供应商评估专家，严格按 JSON 格式输出评分结果。"),
        HumanMessage(content=prompt),
    ]):
        if hasattr(chunk, "content") and chunk.content:
            token = chunk.content
            full_response += token
            yield {
                "event": "token",
                "node": "reasoning",
                "token": token,
            }

    # 解析 LLM 完整响应
    content = full_response.strip()
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0].strip()
    elif "```" in content:
        content = content.split("```")[1].split("```")[0].strip()

    result = json.loads(content)
    evaluations = result.get("evaluations", [])
    evaluations.sort(key=lambda x: x.get("total_score", 0), reverse=True)
    for i, ev in enumerate(evaluations):
        ev["rank"] = i + 1
    state["supplier_evaluations"] = evaluations

    yield {
        "event": "node_end",
        "node": "reasoning",
        "evaluation_count": len(evaluations),
    }

    # 3. result_format
    yield {
        "event": "node_start",
        "node": "result_format",
        "message": "正在生成评估报告...",
    }
    state = await supplier_result_format(state)
    yield {
        "event": "node_end",
        "node": "result_format",
    }

    # 4. 最终结果
    yield {
        "event": "complete",
        "output": state.get("formatted_output", ""),
        "evaluations": state.get("supplier_evaluations", []),
    }
```

### 6.3 SSE 事件格式

```json
// node_start
{"event": "node_start", "node": "reasoning", "message": "正在进行供应商评估分析..."}

// token (逐 Token)
{"event": "token", "node": "reasoning", "token": "{"}

// node_end
{"event": "node_end", "node": "reasoning", "evaluation_count": 3}

// complete
{"event": "complete", "output": "## 供应商综合评估报告\\n...", "evaluations": [...]}

// error
{"event": "error", "code": "4030", "message": "供应商数据获取失败"}
```

---

## 7. Retry 重试策略

### 7.1 重试配置

```python
# backend/graph/sub/supplier_graph.py (Retry 配置)

from backend.graph.retry.retry_handler import RetryConfig, RetryHandler

# Supplier Graph 重试配置
SUPPLIER_RETRY_CONFIG = RetryConfig(
    max_retries=3,
    initial_delay_ms=1000,
    max_delay_ms=30000,
    backoff_multiplier=2.0,
    retryable_exceptions=[TimeoutError, ConnectionError],
    non_retryable_exceptions=[ValueError, TypeError],
)

retry_handler = RetryHandler(SUPPLIER_RETRY_CONFIG)
```

### 7.2 节点级重试

| 节点 | 重试次数 | 退避策略 | 重试条件 | 失败后行为 |
|------|---------|---------|---------|-----------|
| context_prepare | 3 | 指数退避 1s → 2s → 4s | MCP 超时/连接失败 | 记录 error_code=4030, 返回错误 |
| reasoning | 1 | 固定 2s | LLM JSON 解析失败 | 返回 JSON 解析错误提示 |
| result_format | 0 | 不重试 | N/A（纯内存操作） | N/A |

### 7.3 重试实现

```python
# backend/graph/sub/supplier_graph.py (context_prepare 带重试)

from backend.graph.retry.retry_handler import retry_with_backoff, RetryExhaustedError


@retry_with_backoff(
    max_retries=3,
    initial_delay=1.0,
    backoff_factor=2.0,
    retryable_exceptions=(TimeoutError, ConnectionError),
)
async def _call_mcp_with_retry(
    mcp_gateway: MCPGateway,
    calls: List[MCPToolCall],
) -> List[MCPResult]:
    """带重试的 MCP 批量调用"""
    return await mcp_gateway.batch_call(calls)


async def supplier_context_prepare_with_retry(
    state: SupplierGraphState,
    mcp_gateway: MCPGateway,
) -> SupplierGraphState:
    """供应商评估 - 上下文准备节点（含重试）"""
    state["current_node"] = "context_prepare"
    state["retry_count"] = 0

    calls = [
        MCPToolCall(server_name="srm", tool_name="query_suppliers",
                     params={"supplier_names": state.get("target_suppliers", []),
                             "category": state.get("supplier_category", "")}),
        MCPToolCall(server_name="srm", tool_name="query_quotations",
                     params={"supplier_names": state.get("target_suppliers", []),
                             "category": state.get("supplier_category", "")}),
        MCPToolCall(server_name="srm", tool_name="query_delivery_records",
                     params={"supplier_names": state.get("target_suppliers", []),
                             "period_months": 12}),
        MCPToolCall(server_name="srm", tool_name="query_quality_metrics",
                     params={"supplier_names": state.get("target_suppliers", []),
                             "period_months": 12}),
        MCPToolCall(server_name="supplier", tool_name="query_qualifications",
                     params={"supplier_names": state.get("target_suppliers", [])}),
        MCPToolCall(server_name="supplier", tool_name="query_after_service",
                     params={"supplier_names": state.get("target_suppliers", []),
                             "period_months": 12}),
    ]

    try:
        results = await _call_mcp_with_retry(mcp_gateway, calls)
        # ... 处理结果（同原实现）
        logger.info(f"[Retry] MCP 批量调用成功: {len(results)} 个结果")
    except RetryExhaustedError as e:
        logger.error(f"[Retry] MCP 调用重试耗尽: {e}")
        state["retry_count"] = 3
        state["error_code"] = "4030"
        state["error_message"] = f"供应商数据获取失败（已重试 {state['retry_count']} 次）: {str(e)}"

    return state
```

---

## 8. Checkpoint 检查点

### 8.1 Checkpoint 策略

Supplier Graph 采用 **节点级 Checkpoint**，每个节点执行完成后自动保存状态快照至 Redis。

| Checkpoint 时机 | 持久化内容 | 用途 |
|----------------|-----------|------|
| context_prepare 完成后 | State 全量快照 | 节点恢复、调试回溯 |
| reasoning 完成后 | State 全量快照 | 避免 LLM 重复调用 |
| result_format 完成后 | 最终输出 | 会话历史展示 |

### 8.2 Checkpoint 实现

```python
# backend/graph/sub/supplier_graph.py (Checkpoint 集成)

from langgraph.checkpoint.redis import RedisSaver
from langgraph.graph import StateGraph, END


def build_supplier_graph_with_checkpoint(
    redis_url: str = "redis://localhost:6379/0",
) -> StateGraph:
    """构建带 Checkpoint 的 Supplier Graph"""
    workflow = StateGraph(SupplierGraphState)

    workflow.add_node("context_prepare", supplier_context_prepare_with_retry)
    workflow.add_node("reasoning", supplier_reasoning)
    workflow.add_node("result_format", supplier_result_format)

    workflow.set_entry_point("context_prepare")

    workflow.add_conditional_edges("context_prepare", _should_continue_after_context,
                                    {"reasoning": "reasoning", "end": END})
    workflow.add_conditional_edges("reasoning", _should_continue_after_reasoning,
                                    {"result_format": "result_format", "end": END})
    workflow.add_edge("result_format", END)

    # Redis Checkpointer
    checkpointer = RedisSaver.from_conn_string(redis_url)

    return workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=None,  # 不中断，全自动执行
    )
```

### 8.3 Checkpoint 数据格式

```json
{
    "checkpoint_id": "ckpt_20260709_203000_abc123",
    "thread_id": "session_sup_001",
    "node": "reasoning",
    "state": {
        "supplier_list": [...],
        "supplier_evaluations": [...],
        "current_node": "reasoning",
        "retry_count": 0
    },
    "created_at": "2026-07-09T20:30:00+08:00",
    "ttl_seconds": 3600
}
```

---

## 9. Memory 记忆管理

### 9.1 Memory 策略

Supplier Graph 的 Memory 分两层：

| 层级 | 存储位置 | TTL | 内容 |
|------|---------|-----|------|
| Short-term Memory | Redis (对话内) | 会话期间 | 当前评估上下文、评估结果 |
| Long-term Memory | PostgreSQL + Milvus | 永久 | 历史评估记录、供应商偏好向量 |

### 9.2 Memory 操作

```python
# backend/graph/sub/supplier_graph.py (Memory 集成)

from langgraph.checkpoint.redis import RedisSaver
from backend.graph.memory.memory_manager import MemoryManager


class SupplierMemoryManager:
    """供应商评估记忆管理器"""

    def __init__(self, memory_manager: MemoryManager):
        self.memory = memory_manager

    async def save_evaluation_context(
        self,
        session_id: str,
        user_id: str,
        state: SupplierGraphState,
    ) -> None:
        """保存评估上下文到短时记忆"""
        key = f"supplier:eval:{session_id}"
        context = {
            "session_id": session_id,
            "user_id": user_id,
            "evaluations": state.get("supplier_evaluations", []),
            "supplier_list": state.get("supplier_list", []),
            "timestamp": datetime.now().isoformat(),
        }
        await self.memory.set_short_term(key, context, ttl=3600)
        logger.info(f"供应商评估记忆已保存: {key}")

    async def load_evaluation_context(
        self,
        session_id: str,
    ) -> Optional[Dict[str, Any]]:
        """加载评估上下文"""
        key = f"supplier:eval:{session_id}"
        return await self.memory.get_short_term(key)

    async def save_to_long_term(
        self,
        user_id: str,
        evaluation: Dict[str, Any],
    ) -> None:
        """保存评估记录到长期记忆（用于偏好学习）"""
        await self.memory.save_long_term(
            user_id=user_id,
            memory_type="supplier_evaluation",
            content={
                "supplier_name": evaluation.get("supplier_name"),
                "total_score": evaluation.get("total_score"),
                "recommendation": evaluation.get("recommendation"),
                "timestamp": datetime.now().isoformat(),
            },
        )
        logger.info(f"供应商评估长期记忆已保存: {evaluation.get('supplier_name')}")

    async def recall_similar_evaluations(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """召回相似的历史评估记录"""
        return await self.memory.search_long_term(
            user_id=user_id,
            query=query,
            memory_type="supplier_evaluation",
            limit=limit,
        )
```

---

## 10. 生命周期

### 10.1 Graph 生命周期

```mermaid
sequenceDiagram
    participant MG as Main Graph
    participant SG as Supplier Graph
    participant GW as MCP Gateway
    participant LLM as DeepSeek LLM
    participant CK as Redis Checkpoint
    participant MM as Memory Manager

    MG->>SG: 路由到 Supplier Graph
    SG->>SG: 初始化 State

    SG->>MM: 加载会话记忆
    MM-->>SG: 历史评估上下文

    SG->>GW: context_prepare (6 个 MCP 并行)
    GW-->>SG: 返回供应商数据

    SG->>CK: Save Checkpoint #1

    alt 数据为空
        SG-->>MG: 返回"未找到供应商"
    else 数据就绪
        SG->>LLM: reasoning (streaming)
        LLM-->>SG: Token 流式响应

        SG->>CK: Save Checkpoint #2

        SG->>SG: result_format

        SG->>MM: 保存评估记忆

        SG->>CK: Save Checkpoint #3
        SG-->>MG: 返回评估结果
    end
```

### 10.2 生命周期状态转换

| 阶段 | 状态 | 说明 | 超时 |
|------|------|------|------|
| 初始化 | `initialized` | State 初始化完成 | - |
| 数据准备中 | `preparing` | MCP 调用进行中 | 30s |
| 数据就绪 | `ready` | 数据已就绪 | - |
| 推理中 | `reasoning` | LLM 评估分析中 | 60s |
| 格式化中 | `formatting` | 结果格式化 | 5s |
| 完成 | `completed` | 评估完成 | - |
| 失败 | `failed` | 异常终止 | - |

---

## 11. 时序图

```mermaid
sequenceDiagram
    actor User as 用户
    participant MG as Main Graph
    participant SG as Supplier Graph
    participant GW as MCP Gateway
    participant SRM as SRM MCP
    participant SUP as Supplier MCP
    participant LLM as DeepSeek LLM
    participant CK as Redis Checkpoint

    User->>MG: "评估供应商A和供应商B"
    MG->>MG: intent_router → supplier
    MG->>SG: 路由到 Supplier Graph

    Note over SG: === context_prepare ===
    par 并行 MCP 调用
        SG->>GW: srm.query_suppliers
        GW->>SRM: 查询供应商列表
        SRM-->>GW: 供应商列表
    and
        SG->>GW: srm.query_quotations
        GW->>SRM: 查询报价
        SRM-->>GW: 报价数据
    and
        SG->>GW: srm.query_delivery_records
        GW->>SRM: 查询交付记录
        SRM-->>GW: 交付数据
    and
        SG->>GW: srm.query_quality_metrics
        GW->>SRM: 查询质量指标
        SRM-->>GW: 质量数据
    and
        SG->>GW: supplier.query_qualifications
        GW->>SUP: 查询企业资质
        SUP-->>GW: 资质数据
    and
        SG->>GW: supplier.query_after_service
        GW->>SUP: 查询售后服务
        SUP-->>GW: 售后数据
    end
    GW-->>SG: 汇总 MCP 结果

    SG->>CK: Save Checkpoint #1

    Note over SG: === reasoning ===
    SG->>LLM: 六维度评分 Prompt
    LLM-->>SG: 流式返回评分 JSON

    SG->>CK: Save Checkpoint #2

    Note over SG: === result_format ===
    SG->>SG: 构建评分表+风险清单

    SG->>CK: Save Checkpoint #3

    SG-->>MG: 返回评估结果
    MG-->>User: SSE 流式输出报告
```

---

## 12. 边界条件

| 边界场景 | 输入条件 | 预期行为 | 输出 |
|---------|---------|---------|------|
| 供应商列表为空 | `target_suppliers=[]`, 无品类匹配 | 立即返回 | "未找到符合条件的供应商" |
| 仅部分 MCP 成功 | 6 个 MCP 中 3 个返回数据 | 使用可用数据评估 | 标注缺失维度为 N/A |
| LLM 返回空 | reasoning 返回空 content | 重试 1 次后返回错误 | "供应商评估分析失败，请重试" |
| 评分超出范围 | LLM 计算总分 > 100 | 钳位至 100 | 正常输出，标注"已归一化" |
| 多供应商同名 | 不同 ID 的供应商名称相同 | 按 supplier_id 区分 | 分别评估 |
| 并发评估 | 同一 session 多次触发 | 锁定会话，拒绝重复请求 | "上一个评估正在进行中" |
| 超大报价数据 | 报价条目 > 1000 条 | 截取前 200 条 | 正常评估，标注"数据已采样" |
| 历史数据缺失 | 无历史交付/质量记录 | 对应维度评分标为 0 | 标注"无历史数据" |

---

## 13. 安全要求

| 安全维度 | 要求 | 实现方式 |
|---------|------|---------|
| 身份认证 | 所有请求需携带有效 JWT | Main Graph login_check 前置拦截 |
| 数据权限 | 用户仅可评估其租户范围内的供应商 | MCP Gateway 注入 tenant_id |
| 敏感数据 | 供应商报价信息脱敏 | 日志中隐藏具体金额，仅记录相对排序 |
| API 限流 | 单用户每分钟最多 5 次评估 | Redis 滑动窗口 + Rate Limiter |
| 输入校验 | SQL 注入/XSS 检测 | Pydantic validator 清洗输入 |
| 审计日志 | 所有评估操作记录审计日志 | 写入 `audit_log` 表 |
| 数据传输 | MCP 间通信加密 | gRPC TLS + Token 认证 |

---

## 14. 开发约束

| 约束项 | 规则 | 违反后果 |
|--------|------|---------|
| 节点数量 | 固定 3 个，不可新增/删除 | 影响 Main Graph 调度 |
| 评分维度 | 固定 6 维度，权重不可修改 | 影响评估结果一致性 |
| MCP 调用 | 固定 6 个 Tool，不可新增 | 影响数据获取逻辑 |
| 数据库访问 | Graph 层禁止直接访问 DB | 破坏分层架构 |
| SQL 语句 | Graph 层禁止包含 SQL | 破坏分层架构 |
| Prompt 存储 | 必须从 prompt/ 目录读取 | 影响 Prompt 管理 |
| State 字段 | 不可修改类型与名称 | 影响 Checkpoint 恢复 |
| 异常处理 | 必须使用统一错误码 (4xxx) | 影响前端错误展示 |
| 日志 | 必须使用 Loguru，禁止 print | 影响日志统一管理 |
| 类型注解 | 完整 Python 类型注解 | 影响代码可维护性 |

---

## 15. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.1 | 2026-07-09 | AI Architect | 补全 Conditional Edge / Streaming / Retry / Checkpoint / Memory / 生命周期 / 时序图 / 边界条件 / 安全要求 / 开发约束 |
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Supplier Graph 设计 |

```python
# backend/dto/supplier.py

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class DimensionScore(BaseModel):
    """维度评分"""
    score: float = Field(description="得分")
    max: float = Field(description="满分")
    detail: str = Field(default="", description="评分说明")


class SupplierRisk(BaseModel):
    """供应商风险项"""
    type: str = Field(description="风险类型")
    level: str = Field(description="风险等级: high/medium/low")
    detail: str = Field(description="风险详情")


class SupplierEvaluation(BaseModel):
    """供应商评估结果"""
    supplier_id: str = Field(description="供应商 ID")
    supplier_name: str = Field(description="供应商名称")
    total_score: float = Field(description="总分")
    dimension_scores: Dict[str, DimensionScore] = Field(description="各维度评分")
    risk_items: List[SupplierRisk] = Field(default_factory=list, description="风险项")
    strengths: List[str] = Field(default_factory=list, description="优势")
    weaknesses: List[str] = Field(default_factory=list, description="劣势")
    recommendation: str = Field(description="推荐: recommended/conditional/not_recommended")
    rank: int = Field(default=0, description="排名")
```

---

## 7. Prompt 模板

文件: `backend/prompt/supplier_evaluation.txt`

```
你是供应商评估专家。根据提供的供应商数据进行综合评分与风险分析。

## 评分模型（满分 100 分）

| 维度 | 权重 | 满分 | 评分规则 |
|------|------|------|---------|
| 价格竞争力 | 25% | 25 | 报价在同品类中排序得分 |
| 交付准时率 | 20% | 20 | 准时率 × 20 |
| 质量合格率 | 20% | 20 | 合格率 × 20 |
| 售后服务 | 15% | 15 | 解决率 × 10 + 满意度 × 1 |
| 企业资质 | 10% | 10 | A10/B7/C5/D2 |
| 合作历史 | 10% | 10 | 合作次数分档 |

## 风险识别
- price_risk: 报价高于品类均价 20%
- delivery_risk: 准时率 < 80%
- quality_risk: 合格率 < 90%
- service_risk: 售后解决率 < 70%
- qualification_risk: 缺少关键资质
- dependency_risk: 单一供应商

## 输出
严格按 JSON 格式输出 evaluations[] 和 summary。
```

---

## 8. MCP 调用清单

| 序号 | MCP Tool | 调用节点 | 参数 | 返回值 | 必填 |
|------|---------|---------|------|--------|------|
| 1 | `srm.query_suppliers` | context_prepare | `supplier_names`, `category` | `suppliers[]` | 是 |
| 2 | `srm.query_quotations` | context_prepare | `supplier_names`, `category` | `quotations[]` | 是 |
| 3 | `srm.query_delivery_records` | context_prepare | `supplier_names`, `period_months=12` | `records[]` | 是 |
| 4 | `srm.query_quality_metrics` | context_prepare | `supplier_names`, `period_months=12` | `metrics[]` | 是 |
| 5 | `supplier.query_qualifications` | context_prepare | `supplier_names` | `qualifications[]` | 是 |
| 6 | `supplier.query_after_service` | context_prepare | `supplier_names`, `period_months=12` | `records[]` | 是 |

---

## 9. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| 全部 MCP 调用失败 | 4030 | 返回"供应商数据查询失败" |
| 部分 MCP 调用失败 | 无 | 使用可用数据继续评估，标注缺失维度 |
| 供应商列表为空 | 无 | 返回"未找到符合条件的供应商" |
| LLM 返回格式异常 | 4023 | 重试 1 次 → 返回异常提示 |
| 评分计算结果超出范围 | 4041 | 取合法范围内的边界值 |

---

## 10. 性能要求

| 指标 | 目标值 | 测量方式 |
|------|--------|---------|
| context_prepare 执行时间 | < 3s | 6 个 MCP 并行调用 |
| reasoning 执行时间 | < 10s | LLM API 调用 |
| result_format 执行时间 | < 100ms | 纯内存操作 |
| Supplier Graph 总执行时间 | < 15s | 从入口到出口 |

---

## 11. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Supplier Graph 设计 |
