# 03 Requirement Graph — 采购需求澄清

> **文档版本:** v1.0
>
> **所属阶段:** Phase 03 — LangGraph Architecture
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / 01_LANGGRAPH_ARCHITECTURE.md / 02_MAIN_GRAPH.md
>
> **冻结原则:** Requirement Graph 的 State Schema、3 个 Node、条件路由、Prompt 模板不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Requirement Graph 节点（固定 3 个）。
严禁修改节点名称和执行顺序。
严禁修改 State Schema 字段类型与名称。
严禁在 Graph 中直接访问数据库。
严禁在 Graph 中包含 SQL。
严禁硬编码 Prompt 文本（必须从 prompt/ 目录读取）。
严禁修改 MCP Tool 调用列表。
严禁新增 MCP Tool 调用。
```

---

## 1. 文档目标

定义采购需求澄清 Sub Graph 的完整设计，包括：

- 3 个 Node 的完整设计
- State Schema（扩展基础 State）
- 业务流程图
- MCP 调用列表与参数
- Prompt 模板
- DTO 定义
- 异常处理策略

---

## 2. 业务流程

```mermaid
stateDiagram-v2
    [*] --> ContextPrepare: Main Graph 路由

    state ContextPrepare {
        [*] --> QueryPurchaseHistory: 查询历史采购
        QueryPurchaseHistory --> QueryStock: 查询库存信息
        QueryStock --> CheckBudget: 校验预算
        CheckBudget --> ContextReady: 上下文就绪
    }

    state Reasoning {
        [*] --> AnalyzeRequirement: 分析需求特征
        AnalyzeRequirement --> IdentifyGaps: 识别缺失字段
        IdentifyGaps --> CheckAnomalies: 检测异常需求
        CheckAnomalies --> GenerateQuestions: 生成澄清问题
        GenerateQuestions --> ReasoningDone: 推理完成
    }

    state ResultFormat {
        [*] --> BuildChecklist: 构建澄清清单
        BuildChecklist --> FormatOutput: 格式化输出
        FormatOutput --> FormatDone: 格式化完成
    }

    ContextPrepare --> Reasoning: 上下文就绪
    Reasoning --> ResultFormat: 推理完成
    ResultFormat --> [*]: 返回 Main Graph

    ContextPrepare --> ErrorHandler: MCP 调用失败
    Reasoning --> ErrorHandler: LLM 调用失败
    ErrorHandler --> [*]: 返回错误
```

### 2.1 MCP 调用时序

```mermaid
sequenceDiagram
    participant SG as Requirement Graph
    participant GW as MCP Gateway
    participant ERP as ERP MCP
    participant INV as Inventory MCP
    participant BUD as Budget MCP

    SG->>SG: context_prepare 节点开始

    par 并行 MCP 调用
        SG->>GW: erp.query_purchase_history()
        GW->>ERP: 查询历史采购记录
        ERP-->>GW: PurchaseHistory[]
    and
        SG->>GW: inventory.query_stock()
        GW->>INV: 查询库存信息
        INV-->>GW: StockInfo[]
    and
        SG->>GW: budget.check_budget()
        GW->>BUD: 校验预算
        BUD-->>GW: BudgetStatus
    end

    GW-->>SG: 汇总 MCP 结果
    SG->>SG: reasoning 节点
    SG->>SG: LLM 分析需求
    SG->>SG: result_format 节点
    SG-->>SG: 返回澄清结果
```

---

## 3. State 定义

### 3.1 扩展 State Schema

```python
# backend/graph/sub/requirement_graph.py (State 定义部分)

from typing import TypedDict, List, Optional, Annotated, Dict, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class RequirementGraphState(TypedDict, total=False):
    """采购需求澄清 Graph State

    继承基础 State 字段，并扩展需求澄清特有字段。
    """

    # ===== 继承自 SubGraphBaseState =====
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

    # ===== 需求澄清特有字段 =====

    # 用户输入的需求描述
    user_requirement: str
    """用户原始需求文本"""

    # MCP 数据查询结果
    purchase_history: List[Dict[str, Any]]
    """历史采购记录
    [{
        "order_id": "PO-2026-001",
        "item_name": "联想笔记本电脑",
        "spec": "ThinkPad X1 Carbon i7-1365U",
        "quantity": 50,
        "unit_price": 8500.00,
        "supplier": "北京联想科技有限公司",
        "purchase_date": "2026-05-15",
        "category": "IT设备"
    }]
    """

    stock_info: List[Dict[str, Any]]
    """库存信息
    [{
        "item_id": "ITEM-001",
        "item_name": "联想笔记本电脑 X1",
        "current_stock": 120,
        "safety_stock": 30,
        "warehouse": "北京仓库",
        "last_restock_date": "2026-06-20"
    }]
    """

    budget_info: Dict[str, Any]
    """预算信息
    {
        "department": "IT部门",
        "budget_total": 500000.00,
        "budget_used": 350000.00,
        "budget_available": 150000.00,
        "budget_year": 2026,
        "status": "available"
    }
    """

    # LLM 推理结果
    requirement_analysis: Dict[str, Any]
    """需求分析结果
    {
        "category": "IT设备",
        "is_clear": false,
        "completeness_score": 0.65,
        "missing_fields": ["交付时间", "保修期限", "安装服务"],
        "ambiguous_fields": ["规格说明中缺少内存和硬盘配置"],
        "anomalies": ["采购数量(500台)超过历史平均数(50台)10倍"],
        "related_history": [...],
        "suggestions": ["建议确认交付时间要求", "建议补充具体配置参数"]
    }
    """

    clarification_questions: List[Dict[str, Any]]
    """澄清问题列表
    [{
        "id": "Q001",
        "field": "delivery_date",
        "question": "请问您期望的交货时间是什么时候？",
        "priority": "high",
        "context": "历史类似采购平均交期为30天"
    }]
    """

    formatted_output: str
    """格式化后的最终输出"""
```

### 3.2 State 初始化

```python
def _init_requirement_state() -> RequirementGraphState:
    """初始化 Requirement Graph State"""
    return {
        "user_requirement": "",
        "purchase_history": [],
        "stock_info": [],
        "budget_info": {},
        "requirement_analysis": {},
        "clarification_questions": [],
        "formatted_output": "",
    }
```

---

## 4. Node 设计

### 4.1 context_prepare 节点

**功能:** 调用 MCP 获取采购上下文数据

**MCP 调用:**

| MCP Tool | 调用时机 | 参数 | 返回值 |
|----------|---------|------|--------|
| `erp.query_purchase_history` | 始终调用 | `{"keywords": user_requirement, "limit": 20}` | PurchaseHistory[] |
| `inventory.query_stock` | 始终调用 | `{"keywords": user_requirement}` | StockInfo[] |
| `budget.check_budget` | 始终调用 | `{"department": user_department}` | BudgetStatus |

```python
# backend/graph/sub/requirement_graph.py (context_prepare 节点)

from typing import Dict, Any, List
from loguru import logger
from backend.graph.mcp.mcp_gateway import MCPGateway, MCPToolCall
from backend.graph.retry.retry_handler import retry_with_backoff, RetryableError


async def requirement_context_prepare(
    state: RequirementGraphState,
    mcp_gateway: MCPGateway,
) -> RequirementGraphState:
    """采购需求澄清 - 上下文准备节点

    并行调用 3 个 MCP 获取:
    1. 历史采购记录 (ERP MCP)
    2. 库存信息 (Inventory MCP)
    3. 预算信息 (Budget MCP)
    """
    state["current_node"] = "context_prepare"

    user_requirement = state.get("user_requirement", "")
    if not user_requirement:
        messages = state.get("messages", [])
        for msg in reversed(messages):
            if hasattr(msg, "content"):
                user_requirement = msg.content
                state["user_requirement"] = user_requirement
                break

    try:
        # 并行调用 3 个 MCP
        calls = [
            MCPToolCall(
                server_name="erp",
                tool_name="query_purchase_history",
                params={
                    "keywords": user_requirement,
                    "limit": 20,
                },
            ),
            MCPToolCall(
                server_name="inventory",
                tool_name="query_stock",
                params={
                    "keywords": user_requirement,
                },
            ),
            MCPToolCall(
                server_name="budget",
                tool_name="check_budget",
                params={
                    "department": state.get("business_context", {}).get("department", ""),
                },
            ),
        ]

        logger.info(f"并行调用 3 个 MCP: {len(calls)} 个调用")
        results = await mcp_gateway.batch_call(calls)

        # 处理结果
        for result in results:
            state["mcp_results"].append({
                "server": result.server_name,
                "tool": result.tool_name,
                "success": result.success,
                "data": result.data,
                "error": result.error,
                "elapsed_ms": result.elapsed_ms,
            })

            if result.success and result.data:
                if result.tool_name == "query_purchase_history":
                    state["purchase_history"] = result.data.get("records", [])
                    logger.info(
                        f"历史采购查询成功: {len(state['purchase_history'])} 条记录"
                    )

                elif result.tool_name == "query_stock":
                    state["stock_info"] = result.data.get("items", [])
                    logger.info(
                        f"库存查询成功: {len(state['stock_info'])} 个物料"
                    )

                elif result.tool_name == "check_budget":
                    state["budget_info"] = result.data
                    available = result.data.get("budget_available", 0)
                    logger.info(f"预算查询成功: 可用预算 {available}")

            else:
                logger.warning(
                    f"MCP 调用失败: {result.tool_name}, error={result.error}"
                )

        state["node_results"]["context_prepare"] = {
            "status": "success",
            "mcp_calls": len(calls),
            "history_count": len(state["purchase_history"]),
            "stock_count": len(state["stock_info"]),
            "has_budget": bool(state.get("budget_info")),
        }

        return state

    except Exception as e:
        logger.error(f"context_prepare 异常: {e}")
        state["error_code"] = "4030"
        state["error_message"] = f"上下文数据获取失败: {str(e)}"
        state["node_results"]["context_prepare"] = {
            "status": "failed",
            "reason": str(e),
        }
        return state
```

---

### 4.2 reasoning 节点

**功能:** LLM 分析需求、识别缺失信息、检测异常、生成澄清问题

**Prompt:** `backend/prompt/requirement_reasoning.txt`

```python
# backend/graph/sub/requirement_graph.py (reasoning 节点)

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import json
from loguru import logger


REQUIREMENT_REASONING_PROMPT = """你是采购需求澄清专家。分析用户需求，识别缺失信息和异常情况。

## 当前上下文

### 用户需求
{user_requirement}

### 历史采购记录
{purchase_history}

### 库存信息
{stock_info}

### 预算信息
{budget_info}

## 分析维度

### 1. 需求完整性检查
检查以下字段是否明确:
- 物品名称与规格型号
- 采购数量
- 预算金额（或单价 × 数量）
- 交付时间要求
- 质量与验收标准
- 保修与售后服务要求
- 供应商偏好（如有）

### 2. 异常检测
- **数量异常**: 数量超过历史平均的 5 倍
- **规格矛盾**: 规格参数之间存在矛盾
- **预算不足**: 预估金额超过可用预算
- **库存充足**: 当前库存已满足需求，但仍需采购
- **周期过短**: 要求交期短于过往平均交期

### 3. 生成澄清问题
对于每个缺失的字段和检测到的异常，生成一个澄清问题。
优先级: high（影响采购决策）, medium（影响执行效率）, low（锦上添花）

## 输出格式

严格按以下 JSON 格式输出（不要包含其他内容）:

```json
{
    "category": "IT设备",
    "is_clear": false,
    "completeness_score": 0.65,
    "fields": {
        "found": ["物品名称", "采购数量", "预算金额"],
        "missing": ["交付时间", "保修期限", "安装服务"],
        "ambiguous": ["规格说明中缺少内存和硬盘配置"]
    },
    "anomalies": [
        {
            "type": "quantity_anomaly",
            "severity": "high",
            "detail": "采购数量500台超过历史平均50台的10倍",
            "suggestion": "请确认采购数量是否正确"
        }
    ],
    "budget_assessment": {
        "estimated_total": 425000,
        "budget_available": 150000,
        "is_sufficient": false,
        "gap": 275000,
        "suggestion": "预算不足，建议调整采购数量或申请追加预算"
    },
    "stock_relevance": {
        "current_stock": 120,
        "sufficient_for_new_order": false
    },
    "clarification_questions": [
        {
            "id": "Q001",
            "field": "delivery_date",
            "question": "请问您期望的交货时间是什么时候？历史类似采购平均交期为30天",
            "priority": "high",
            "expected_answer_format": "日期 或 时间范围"
        },
        {
            "id": "Q002",
            "field": "warranty",
            "question": "请问对设备的保修期限有什么要求？行业标准通常为1-3年",
            "priority": "medium",
            "expected_answer_format": "年数"
        }
    ],
    "summary": "需求总体清晰度为65%，主要缺失交付时间和具体配置参数。检测到采购数量异常偏高。"
}
```
"""


async def requirement_reasoning(
    state: RequirementGraphState,
    llm: ChatOpenAI,
) -> RequirementGraphState:
    """采购需求澄清 - 推理节点

    使用 LLM 分析用户需求:
    1. 检查需求完整性
    2. 检测异常情况
    3. 生成澄清问题
    """
    state["current_node"] = "reasoning"

    try:
        # 组装 Prompt
        prompt = REQUIREMENT_REASONING_PROMPT.format(
            user_requirement=state.get("user_requirement", ""),
            purchase_history=json.dumps(
                state.get("purchase_history", []),
                ensure_ascii=False,
                indent=2,
            ),
            stock_info=json.dumps(
                state.get("stock_info", []),
                ensure_ascii=False,
                indent=2,
            ),
            budget_info=json.dumps(
                state.get("budget_info", {}),
                ensure_ascii=False,
                indent=2,
            ),
        )

        # 调用 LLM
        response = await llm.ainvoke([
            SystemMessage(content="你是采购需求澄清专家，严格按 JSON 格式输出分析结果。"),
            HumanMessage(content=prompt),
        ])

        # 解析 JSON 结果
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        analysis = json.loads(content)
        state["requirement_analysis"] = analysis

        # 提取澄清问题
        state["clarification_questions"] = analysis.get(
            "clarification_questions", []
        )

        logger.info(
            f"需求分析完成: completeness={analysis.get('completeness_score')}, "
            f"anomalies={len(analysis.get('anomalies', []))}, "
            f"questions={len(state['clarification_questions'])}"
        )

        state["node_results"]["reasoning"] = {
            "status": "success",
            "completeness_score": analysis.get("completeness_score"),
            "anomaly_count": len(analysis.get("anomalies", [])),
            "question_count": len(state["clarification_questions"]),
        }

        return state

    except json.JSONDecodeError as e:
        logger.error(f"LLM 返回 JSON 解析失败: {e}")
        state["error_code"] = "4023"
        state["error_message"] = "需求分析结果格式异常"
        state["node_results"]["reasoning"] = {
            "status": "failed",
            "reason": "json_parse_error",
        }
        return state

    except Exception as e:
        logger.error(f"reasoning 节点异常: {e}")
        state["error_code"] = "4050"
        state["error_message"] = f"需求推理失败: {str(e)}"
        state["node_results"]["reasoning"] = {
            "status": "failed",
            "reason": str(e),
        }
        return state
```

---

### 4.3 result_format 节点

**功能:** 将分析结果格式化为清晰的输出

```python
# backend/graph/sub/requirement_graph.py (result_format 节点)

from loguru import logger


async def requirement_result_format(
    state: RequirementGraphState,
) -> RequirementGraphState:
    """采购需求澄清 - 结果格式化节点

    格式化输出:
    1. 需求概览摘要
    2. 缺失/模糊字段清单
    3. 异常检测结果
    4. 澄清问题（按优先级排列）
    5. 预算与库存参考
    """
    state["current_node"] = "result_format"

    analysis = state.get("requirement_analysis", {})
    questions = state.get("clarification_questions", [])
    budget = state.get("budget_info", {})
    history = state.get("purchase_history", [])

    # 按优先级排序问题
    priority_order = {"high": 0, "medium": 1, "low": 2}
    sorted_questions = sorted(
        questions,
        key=lambda q: priority_order.get(q.get("priority", "low"), 2),
    )

    # 构建格式化输出
    lines = []

    # 1. 需求概览
    lines.append("## 需求分析概览")
    lines.append("")
    lines.append(f"- **需求类别**: {analysis.get('category', '未知')}")
    lines.append(f"- **完整度评分**: {analysis.get('completeness_score', 0) * 100:.0f}%")
    lines.append(f"- **需求是否明确**: {'是' if analysis.get('is_clear') else '否'}")

    # 2. 已明确字段
    fields = analysis.get("fields", {})
    found_fields = fields.get("found", [])
    if found_fields:
        lines.append("")
        lines.append("### 已明确的字段")
        for field in found_fields:
            lines.append(f"- {field}")

    # 3. 缺失字段
    missing_fields = fields.get("missing", [])
    if missing_fields:
        lines.append("")
        lines.append("### 需要补充的字段")
        for field in missing_fields:
            lines.append(f"- {field}")

    # 4. 模糊字段
    ambiguous_fields = fields.get("ambiguous", [])
    if ambiguous_fields:
        lines.append("")
        lines.append("### 需要明确的字段")
        for field in ambiguous_fields:
            lines.append(f"- {field}")

    # 5. 异常检测
    anomalies = analysis.get("anomalies", [])
    if anomalies:
        lines.append("")
        lines.append("## 异常提醒")
        for anomaly in anomalies:
            severity_icon = {"high": "高", "medium": "中", "low": "低"}.get(
                anomaly.get("severity"), "未知"
            )
            lines.append(
                f"- **[{severity_icon}风险]** {anomaly.get('detail')}"
            )
            lines.append(f"  → 建议: {anomaly.get('suggestion')}")
            lines.append("")

    # 6. 预算评估
    budget_assessment = analysis.get("budget_assessment", {})
    if budget_assessment:
        lines.append("## 预算评估")
        lines.append(f"- 预估总金额: ¥{budget_assessment.get('estimated_total', 0):,.2f}")
        lines.append(f"- 可用预算: ¥{budget_assessment.get('budget_available', 0):,.2f}")
        lines.append(f"- 预算是否充足: {'是' if budget_assessment.get('is_sufficient') else '否'}")
        if not budget_assessment.get("is_sufficient"):
            lines.append(f"- 缺口金额: ¥{budget_assessment.get('gap', 0):,.2f}")
            lines.append(f"- {budget_assessment.get('suggestion', '')}")

    # 7. 历史采购参考
    if history:
        lines.append("")
        lines.append("## 历史采购参考")
        lines.append("")
        lines.append("| 订单编号 | 物品名称 | 数量 | 单价 | 供应商 | 采购日期 |")
        lines.append("|---------|---------|------|------|--------|---------|")
        for item in history[:5]:
            lines.append(
                f"| {item.get('order_id', '')} "
                f"| {item.get('item_name', '')} "
                f"| {item.get('quantity', '')} "
                f"| ¥{item.get('unit_price', 0):,.2f} "
                f"| {item.get('supplier', '')} "
                f"| {item.get('purchase_date', '')} |"
            )

    # 8. 需要您回答的问题
    if sorted_questions:
        lines.append("")
        lines.append("## 需要您确认的信息")
        lines.append("")
        for i, q in enumerate(sorted_questions, 1):
            priority_label = {"high": "重要", "medium": "中等", "low": "参考"}
            priority = priority_label.get(q.get("priority", ""), "")
            lines.append(f"{i}. **[{priority}]** {q.get('question')}")
            lines.append(f"   - 期望格式: {q.get('expected_answer_format', '')}")

    # 9. 总结
    lines.append("")
    lines.append(f"**总结**: {analysis.get('summary', '')}")

    output = "\n".join(lines)
    state["formatted_output"] = output
    state["stream_output"] = output

    state["node_results"]["result_format"] = {
        "status": "success",
        "output_length": len(output),
    }

    logger.info(f"需求澄清输出格式化完成: {len(output)} 字符")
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

### 5.2 条件边

| 条件 | 源节点 | 条件逻辑 | 目标节点 |
|------|--------|---------|---------|
| MCP 全部失败 | context_prepare | 所有 MCP 调用都失败 | END（返回错误） |
| 推理异常 | reasoning | error_code 非空 | END（返回错误） |

### 5.3 Graph 构建代码

```python
# backend/graph/sub/requirement_graph.py (构建部分)

from langgraph.graph import StateGraph, END


def build_requirement_graph() -> StateGraph:
    """构建采购需求澄清 Sub Graph"""

    workflow = StateGraph(RequirementGraphState)

    # 添加 3 个节点
    workflow.add_node("context_prepare", requirement_context_prepare)
    workflow.add_node("reasoning", requirement_reasoning)
    workflow.add_node("result_format", requirement_result_format)

    # 设置入口
    workflow.set_entry_point("context_prepare")

    # 固定边
    workflow.add_edge("context_prepare", "reasoning")
    workflow.add_edge("reasoning", "result_format")
    workflow.add_edge("result_format", END)

    return workflow.compile()
```

---

## 6. DTO 定义

```python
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
```

---

## 7. Prompt 模板

### 7.1 需求分析 Prompt

文件: `backend/prompt/requirement_reasoning.txt`

```
你是采购需求澄清专家。分析用户需求，识别缺失信息和异常情况。

## 分析维度

### 1. 需求完整性检查
- 物品名称与规格型号
- 采购数量
- 预算金额
- 交付时间要求
- 质量与验收标准
- 保修与售后服务
- 供应商偏好

### 2. 异常检测
- 数量异常: 超过历史平均 5 倍
- 规格矛盾: 参数之间存在矛盾
- 预算不足: 预估金额超过可用预算
- 库存充足: 当前库存已满足需求
- 周期过短: 要求交期短于过往平均

### 3. 澄清问题
每个缺失字段生成一个问题，按优先级排序。

## 输出格式
严格输出 JSON，包含 category / is_clear / completeness_score / fields / anomalies / budget_assessment / clarification_questions / summary。
```

### 7.2 澄清问题生成 Prompt

文件: `backend/prompt/requirement_clarify.txt`

```
你是采购需求澄清助手。根据分析结果，生成友好的澄清问题。

## 问题生成规则
1. 每个缺失字段生成一个具体问题
2. 使用业务语言，避免技术术语
3. 提供上下文（历史数据、行业参考）
4. 说明期望的回答格式
5. 按优先级排序：high > medium > low

## 当前需求分析
{analysis_json}

请输出澄清问题列表。
```

---

## 8. MCP 调用清单

| 序号 | MCP Tool | 调用节点 | 参数 | 返回值 | 必填 |
|------|---------|---------|------|--------|------|
| 1 | `erp.query_purchase_history` | context_prepare | `keywords`, `limit=20` | `records[]` | 是 |
| 2 | `inventory.query_stock` | context_prepare | `keywords` | `items[]` | 是 |
| 3 | `budget.check_budget` | context_prepare | `department` | `BudgetStatus` | 是 |

---

## 9. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| `erp.query_purchase_history` 返回空 | 无错误 | 继续执行，标注无历史记录 |
| `inventory.query_stock` 返回空 | 无错误 | 继续执行，标注无库存信息 |
| `budget.check_budget` 返回空 | 无错误 | 继续执行，跳过预算评估 |
| 单个 MCP 调用超时 | 4030 | 记录日志，继续使用其他 MCP 结果 |
| 全部 MCP 调用失败 | 4030 | 结束 Graph，返回"数据服务暂时不可用" |
| LLM 返回非 JSON | 4023 | 重试 1 次 → 返回解析错误 |
| LLM 调用超时 | 4020 | 重试 3 次 → 返回服务不可用 |
| 用户需求为空 | 4040 | 返回"请描述您的采购需求" |

### 降级策略

| 降级场景 | 降级方案 |
|---------|---------|
| 全部 MCP 不可用 | 仅基于 LLM 进行需求分析，标注"数据查询不可用，分析仅供参考" |
| 预算 MCP 不可用 | 跳过预算评估部分 |
| 库存 MCP 不可用 | 跳过库存参考部分 |
| LLM 不可用 | 返回固定模板 + 通用澄清问题 |

---

## 10. 性能要求

| 指标 | 目标值 | 测量方式 |
|------|--------|---------|
| context_prepare 执行时间 | < 3s | MCP 并行调用，取最慢的 |
| reasoning 执行时间 | < 8s | LLM API 调用耗时 |
| result_format 执行时间 | < 100ms | 纯内存操作 |
| Requirement Graph 总执行时间 | < 12s | 从入口到出口 |
| 单次 MCP 调用超时 | 30s | Gateway 超时配置 |

---

## 11. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Requirement Graph 设计 |
