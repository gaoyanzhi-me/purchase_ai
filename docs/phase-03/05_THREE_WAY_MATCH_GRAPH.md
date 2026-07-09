# 06 Three-Way Match Graph — 三单匹配

> **文档版本:** v1.0
>
> **所属阶段:** Phase 03 — LangGraph Architecture
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 02 全部文档 / 01_LANGGRAPH_ARCHITECTURE.md / 02_MAIN_GRAPH.md
>
> **冻结原则:** Three-Way Match Graph 的 State Schema、3 个 Node、匹配规则、差异级别不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁新增 Three-Way Match Graph 节点（固定 3 个）。
严禁修改节点名称和执行顺序。
严禁修改 State Schema 字段类型与名称。
严禁在 Graph 中直接访问数据库。
严禁在 Graph 中包含 SQL。
严禁修改匹配规则和容差阈值。
严禁修改差异级别定义。
严禁硬编码 Prompt 文本（必须从 prompt/ 目录读取）。
```

---

## 1. 文档目标

定义三单匹配 Sub Graph 的完整设计，实现采购订单（PO）、入库单（Receipt）、发票（Invoice）的自动比对，包括：

- 3 个 Node 的完整设计（data_prepare / match_compare / report_generate）
- 三单匹配规则引擎（数量/金额/日期/物料四维度匹配）
- 差异分级体系（Critical / Warning / Info）
- MCP 调用清单
- DTO 定义

---

## 2. 业务流程

```mermaid
stateDiagram-v2
    [*] --> DataPrepare: Main Graph 路由

    state DataPrepare {
        [*] --> LoadPO: 加载采购订单
        LoadPO --> LoadReceipt: 加载入库单
        LoadReceipt --> LoadInvoice: 加载发票
        LoadInvoice --> StandardizeData: 数据标准化
        StandardizeData --> DataReady: 数据就绪
    }

    state MatchCompare {
        [*] --> MatchQuantity: 数量匹配
        MatchQuantity --> MatchAmount: 金额匹配
        MatchAmount --> MatchItems: 物料匹配
        MatchItems --> MatchDates: 日期逻辑匹配
        MatchDates --> CalculateScore: 计算匹配得分
        CalculateScore --> MatchDone: 匹配完成
    }

    state ReportGenerate {
        [*] --> BuildSummary: 生成匹配摘要
        BuildSummary --> ListDiscrepancies: 列出差异清单
        ListDiscrepancies --> SuggestActions: 建议处理方案
        SuggestActions --> ReportDone: 报告完成
    }

    DataPrepare --> MatchCompare: 数据就绪
    MatchCompare --> ReportGenerate: 匹配完成
    ReportGenerate --> [*]: 返回 Main Graph

    DataPrepare --> ErrorHandler: MCP 加载失败
    ErrorHandler --> [*]: 返回错误
```

### 2.1 三单匹配模型

```
采购订单(PO)          入库单(Receipt)         发票(Invoice)
┌─────────────┐      ┌─────────────┐       ┌─────────────┐
│ PO-2026-001 │      │ REC-2026-001│       │ INV-2026-001│
│ 物料A × 100 │ ←──→ │ 物料A × 98  │ ←──→  │ 物料A × 100 │
│ 单价 500    │      │ 实际入库 98  │       │ 单价 500    │
│ 总额 50000  │      │             │       │ 总额 50000  │
└─────────────┘      └─────────────┘       └─────────────┘
       │                    │                      │
       └────────────────────┼──────────────────────┘
                           ▼
                   ┌───────────────┐
                   │  三单匹配引擎  │
                   │  数量: 98≠100 │  ← 差异
                   │  金额: 49000≠50000│ ← 差异
                   └───────────────┘
```

### 2.2 匹配维度与容差

| 维度 | 容差 | 匹配规则 | 差异级别 |
|------|------|---------|---------|
| 数量匹配 | ±5% | PO.quantity ≈ Receipt.quantity ≈ Invoice.quantity | >10%: Critical, 5-10%: Warning |
| 金额匹配 | ±1% 或 ±¥100 | PO.total ≈ Invoice.total（含税修正） | >5%: Critical, 1-5%: Warning |
| 物料匹配 | 精确 | PO.items ⊆ Receipt.items ∩ Invoice.items | 任何不匹配: Warning |
| 日期逻辑 | 无 | Receipt.date ≥ PO.date, Invoice.date ≥ Receipt.date | 日期倒挂: Critical |

---

## 3. State 定义

### 3.1 扩展 State Schema

```python
# backend/graph/sub/three_way_match_graph.py (State 定义)

from typing import TypedDict, List, Optional, Annotated, Dict, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class ThreeWayMatchState(TypedDict, total=False):
    """三单匹配 Graph State"""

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

    # ===== 三单匹配特有字段 =====

    # 单据标识
    po_id: str
    """采购订单编号"""
    receipt_id: str
    """入库单编号"""
    invoice_id: str
    """发票编号"""

    # MCP 查询结果
    purchase_order: Dict[str, Any]
    """采购订单
    {
        "po_id": "PO-2026-001",
        "supplier_name": "北京联想科技有限公司",
        "po_date": "2026-06-01",
        "items": [
            {
                "item_code": "ITEM-001",
                "item_name": "联想笔记本电脑 X1",
                "spec": "ThinkPad X1 Carbon i7-1365U 16GB 512GB",
                "quantity": 100,
                "unit": "台",
                "unit_price": 5000.00,
                "total_price": 500000.00,
                "tax_rate": 0.13
            }
        ],
        "total_amount": 500000.00,
        "tax_amount": 65000.00,
        "total_with_tax": 565000.00,
        "currency": "CNY",
        "status": "approved"
    }
    """

    receipt_order: Dict[str, Any]
    """入库单
    {
        "receipt_id": "REC-2026-001",
        "po_id": "PO-2026-001",
        "warehouse": "北京仓库",
        "receipt_date": "2026-06-20",
        "items": [
            {
                "item_code": "ITEM-001",
                "item_name": "联想笔记本电脑 X1",
                "quantity_received": 98,
                "quantity_accepted": 98,
                "quantity_rejected": 0,
                "unit": "台"
            }
        ],
        "inspector": "王五",
        "status": "completed"
    }
    """

    invoice: Dict[str, Any]
    """发票
    {
        "invoice_id": "INV-2026-001",
        "po_id": "PO-2026-001",
        "supplier_name": "北京联想科技有限公司",
        "invoice_date": "2026-06-25",
        "invoice_type": "增值税专用发票",
        "invoice_code": "1100XXXXXX",
        "items": [
            {
                "item_code": "ITEM-001",
                "item_name": "联想笔记本电脑 X1",
                "quantity": 100,
                "unit_price": 5000.00,
                "total_price": 500000.00,
                "tax_rate": 0.13,
                "tax_amount": 65000.00
            }
        ],
        "total_amount": 500000.00,
        "tax_amount": 65000.00,
        "total_with_tax": 565000.00,
        "currency": "CNY"
    }
    """

    # 匹配结果
    match_result: Dict[str, Any]
    """匹配结果
    {
        "overall_match": false,
        "match_score": 85.0,
        "dimensions": {
            "quantity": {
                "match": false,
                "score": 80.0,
                "po_total_qty": 100,
                "receipt_total_qty": 98,
                "invoice_total_qty": 100,
                "deviation_pct": 2.0,
                "level": "warning"
            },
            "amount": {
                "match": true,
                "score": 100.0,
                "po_total": 565000.00,
                "invoice_total": 565000.00,
                "deviation_pct": 0.0,
                "level": "ok"
            },
            "items": {
                "match": true,
                "score": 100.0,
                "po_items": 1,
                "receipt_items": 1,
                "invoice_items": 1,
                "mismatched_items": [],
                "level": "ok"
            },
            "dates": {
                "match": true,
                "score": 100.0,
                "po_date": "2026-06-01",
                "receipt_date": "2026-06-20",
                "invoice_date": "2026-06-25",
                "level": "ok"
            }
        }
    }
    """

    discrepancies: List[Dict[str, Any]]
    """差异清单
    [{
        "dimension": "quantity",
        "item_code": "ITEM-001",
        "item_name": "联想笔记本电脑 X1",
        "level": "warning",
        "po_value": 100,
        "receipt_value": 98,
        "invoice_value": 100,
        "deviation": -2,
        "deviation_pct": 2.0,
        "description": "入库数量(98)少于采购数量(100)，差异2台(2%)",
        "suggested_action": "核实是否后续补发，或发起退货流程"
    }]
    """

    suggested_actions: List[str]
    """建议处理方案"""

    formatted_output: str
    """格式化后的最终输出"""
```

---

## 4. Node 设计

### 4.1 data_prepare 节点

**功能:** 并行调用 MCP 获取三张单据数据，并进行标准化。

```python
# backend/graph/sub/three_way_match_graph.py (data_prepare 节点)

from typing import Dict, Any
from loguru import logger
from backend.graph.mcp.mcp_gateway import MCPGateway, MCPToolCall


async def match_data_prepare(
    state: ThreeWayMatchState,
    mcp_gateway: MCPGateway,
) -> ThreeWayMatchState:
    """三单匹配 - 数据准备节点

    并行调用 3 个 MCP 获取:
    1. ERP MCP: 采购订单
    2. Inventory MCP: 入库单
    3. ERP MCP: 发票
    """
    state["current_node"] = "data_prepare"

    po_id = state.get("po_id", "")
    receipt_id = state.get("receipt_id", "")
    invoice_id = state.get("invoice_id", "")

    if not po_id or not receipt_id or not invoice_id:
        state["error_code"] = "4090"
        state["error_message"] = "缺少必要的单据编号（需要 PO编号 + 入库单编号 + 发票编号）"
        return state

    try:
        calls = [
            MCPToolCall(
                server_name="erp",
                tool_name="get_purchase_order",
                params={"po_id": po_id},
            ),
            MCPToolCall(
                server_name="inventory",
                tool_name="get_receipt_order",
                params={"receipt_id": receipt_id},
            ),
            MCPToolCall(
                server_name="erp",
                tool_name="get_invoice",
                params={"invoice_id": invoice_id},
            ),
        ]

        logger.info(f"并行调用 3 个 MCP 获取三单数据: PO={po_id}, REC={receipt_id}, INV={invoice_id}")
        results = await mcp_gateway.batch_call(calls)

        for result in results:
            state["mcp_results"].append({
                "server": result.server_name,
                "tool": result.tool_name,
                "success": result.success,
                "data": result.data,
                "error": result.error,
            })

            if result.success and result.data:
                if result.tool_name == "get_purchase_order":
                    state["purchase_order"] = result.data
                    logger.info(f"采购订单加载成功: {result.data.get('po_id')}")
                elif result.tool_name == "get_receipt_order":
                    state["receipt_order"] = result.data
                    logger.info(f"入库单加载成功: {result.data.get('receipt_id')}")
                elif result.tool_name == "get_invoice":
                    state["invoice"] = result.data
                    logger.info(f"发票加载成功: {result.data.get('invoice_id')}")

        # 校验关联关系
        po = state.get("purchase_order", {})
        receipt = state.get("receipt_order", {})
        invoice = state.get("invoice", {})

        if receipt.get("po_id") != po_id:
            logger.warning(f"入库单 {receipt_id} 关联的 PO({receipt.get('po_id')}) 与目标 PO({po_id}) 不一致")
        if invoice.get("po_id") != po_id:
            logger.warning(f"发票 {invoice_id} 关联的 PO({invoice.get('po_id')}) 与目标 PO({po_id}) 不一致")

        state["node_results"]["data_prepare"] = {
            "status": "success",
            "po_loaded": bool(po),
            "receipt_loaded": bool(receipt),
            "invoice_loaded": bool(invoice),
        }

        return state

    except Exception as e:
        logger.error(f"data_prepare 异常: {e}")
        state["error_code"] = "4090"
        state["error_message"] = f"三单数据获取失败: {str(e)}"
        state["node_results"]["data_prepare"] = {
            "status": "failed",
            "reason": str(e),
        }
        return state
```

---

### 4.2 match_compare 节点

**功能:** 四维度（数量/金额/物料/日期）匹配比对，计算匹配得分。

```python
# backend/graph/sub/three_way_match_graph.py (match_compare 节点)

import math
from typing import List, Dict, Any
from loguru import logger


# 匹配容差配置
MATCH_TOLERANCE = {
    "quantity": {
        "warning_threshold": 0.05,   # 5%
        "critical_threshold": 0.10,  # 10%
    },
    "amount": {
        "warning_threshold": 0.01,   # 1%
        "critical_threshold": 0.05,  # 5%
        "absolute_warning": 100.0,   # ¥100
    },
    "items": {
        "match_mode": "exact",       # 精确匹配
    },
    "dates": {
        "allow_receipt_after_po": True,
        "allow_invoice_after_receipt": True,
    },
}


async def match_compare(state: ThreeWayMatchState) -> ThreeWayMatchState:
    """三单匹配 - 匹配比对节点"""
    state["current_node"] = "match_compare"

    po = state.get("purchase_order", {})
    receipt = state.get("receipt_order", {})
    invoice = state.get("invoice", {})

    discrepancies: List[Dict[str, Any]] = []
    dimension_results = {}

    try:
        # ===== 1. 数量匹配 =====
        quantity_result = _match_quantity(po, receipt, invoice)
        dimension_results["quantity"] = quantity_result
        for disc in quantity_result.get("discrepancies", []):
            discrepancies.append(disc)

        # ===== 2. 金额匹配 =====
        amount_result = _match_amount(po, invoice)
        dimension_results["amount"] = amount_result
        for disc in amount_result.get("discrepancies", []):
            discrepancies.append(disc)

        # ===== 3. 物料匹配 =====
        items_result = _match_items(po, receipt, invoice)
        dimension_results["items"] = items_result
        for disc in items_result.get("discrepancies", []):
            discrepancies.append(disc)

        # ===== 4. 日期逻辑匹配 =====
        dates_result = _match_dates(po, receipt, invoice)
        dimension_results["dates"] = dates_result
        for disc in dates_result.get("discrepancies", []):
            discrepancies.append(disc)

        # ===== 计算总得分 =====
        # 加权: 数量30% + 金额30% + 物料25% + 日期15%
        weights = {"quantity": 0.30, "amount": 0.30, "items": 0.25, "dates": 0.15}
        overall_score = sum(
            dimension_results[dim].get("score", 0) * weight
            for dim, weight in weights.items()
        )

        # 总体匹配判定
        critical_count = len([d for d in discrepancies if d.get("level") == "critical"])
        overall_match = critical_count == 0 and overall_score >= 90.0

        state["match_result"] = {
            "overall_match": overall_match,
            "match_score": round(overall_score, 1),
            "dimensions": dimension_results,
        }
        state["discrepancies"] = discrepancies

        logger.info(
            f"三单匹配完成: score={overall_score:.1f}, "
            f"match={overall_match}, "
            f"discrepancies={len(discrepancies)}, "
            f"critical={critical_count}"
        )

        state["node_results"]["match_compare"] = {
            "status": "success",
            "overall_match": overall_match,
            "match_score": overall_score,
            "discrepancy_count": len(discrepancies),
            "critical_count": critical_count,
        }

        return state

    except Exception as e:
        logger.error(f"match_compare 节点异常: {e}")
        state["error_code"] = "4100"
        state["error_message"] = f"三单匹配计算失败: {str(e)}"
        state["node_results"]["match_compare"] = {
            "status": "failed",
            "reason": str(e),
        }
        return state


def _match_quantity(po: Dict, receipt: Dict, invoice: Dict) -> Dict[str, Any]:
    """数量维度匹配"""
    discrepancies = []

    po_items = {item["item_code"]: item for item in po.get("items", [])}
    receipt_items = {item["item_code"]: item for item in receipt.get("items", [])}
    invoice_items = {item["item_code"]: item for item in invoice.get("items", [])}

    total_po_qty = sum(item.get("quantity", 0) for item in po.get("items", []))
    total_rec_qty = sum(item.get("quantity_received", 0) for item in receipt.get("items", []))
    total_inv_qty = sum(item.get("quantity", 0) for item in invoice.get("items", []))

    # PO vs Receipt
    if total_po_qty > 0:
        rec_deviation = abs(total_rec_qty - total_po_qty) / total_po_qty
        if rec_deviation > MATCH_TOLERANCE["quantity"]["critical_threshold"]:
            discrepancies.append({
                "dimension": "quantity",
                "level": "critical",
                "po_qty": total_po_qty,
                "receipt_qty": total_rec_qty,
                "deviation_pct": round(rec_deviation * 100, 1),
                "description": f"入库数量({total_rec_qty})与采购数量({total_po_qty})差异 {rec_deviation*100:.1f}%",
            })
        elif rec_deviation > MATCH_TOLERANCE["quantity"]["warning_threshold"]:
            discrepancies.append({
                "dimension": "quantity",
                "level": "warning",
                "po_qty": total_po_qty,
                "receipt_qty": total_rec_qty,
                "deviation_pct": round(rec_deviation * 100, 1),
                "description": f"入库数量({total_rec_qty})与采购数量({total_po_qty})差异 {rec_deviation*100:.1f}%",
            })

    # Receipt vs Invoice
    if total_rec_qty > 0:
        inv_deviation = abs(total_inv_qty - total_rec_qty) / total_rec_qty
        if inv_deviation > MATCH_TOLERANCE["quantity"]["critical_threshold"]:
            discrepancies.append({
                "dimension": "quantity",
                "level": "critical",
                "receipt_qty": total_rec_qty,
                "invoice_qty": total_inv_qty,
                "deviation_pct": round(inv_deviation * 100, 1),
                "description": f"发票数量({total_inv_qty})与入库数量({total_rec_qty})差异 {inv_deviation*100:.1f}%",
            })

    # 得分: 无差异100, warning扣20, critical扣40
    score = 100.0
    for d in discrepancies:
        if d["level"] == "critical":
            score -= 40
        elif d["level"] == "warning":
            score -= 20
    score = max(0, score)

    level = "ok"
    if any(d["level"] == "critical" for d in discrepancies):
        level = "critical"
    elif discrepancies:
        level = "warning"

    return {
        "match": level == "ok",
        "score": score,
        "po_total_qty": total_po_qty,
        "receipt_total_qty": total_rec_qty,
        "invoice_total_qty": total_inv_qty,
        "level": level,
        "discrepancies": discrepancies,
    }


def _match_amount(po: Dict, invoice: Dict) -> Dict[str, Any]:
    """金额维度匹配"""
    discrepancies = []

    po_total = po.get("total_with_tax", po.get("total_amount", 0))
    inv_total = invoice.get("total_with_tax", invoice.get("total_amount", 0))

    score = 100.0
    level = "ok"

    if po_total > 0:
        deviation_pct = abs(inv_total - po_total) / po_total
        deviation_abs = abs(inv_total - po_total)

        if deviation_pct > MATCH_TOLERANCE["amount"]["critical_threshold"]:
            discrepancies.append({
                "dimension": "amount",
                "level": "critical",
                "po_amount": po_total,
                "invoice_amount": inv_total,
                "deviation_pct": round(deviation_pct * 100, 1),
                "deviation_amount": round(deviation_abs, 2),
                "description": f"发票金额(¥{inv_total:,.2f})与采购金额(¥{po_total:,.2f})差异 {deviation_pct*100:.1f}%",
            })
            score -= 50
            level = "critical"
        elif deviation_pct > MATCH_TOLERANCE["amount"]["warning_threshold"] or \
             deviation_abs > MATCH_TOLERANCE["amount"]["absolute_warning"]:
            discrepancies.append({
                "dimension": "amount",
                "level": "warning",
                "po_amount": po_total,
                "invoice_amount": inv_total,
                "deviation_pct": round(deviation_pct * 100, 1),
                "deviation_amount": round(deviation_abs, 2),
                "description": f"发票金额(¥{inv_total:,.2f})与采购金额(¥{po_total:,.2f})存在差异",
            })
            score -= 25
            level = "warning"

    return {
        "match": level == "ok",
        "score": score,
        "po_total": po_total,
        "invoice_total": inv_total,
        "level": level,
        "discrepancies": discrepancies,
    }


def _match_items(po: Dict, receipt: Dict, invoice: Dict) -> Dict[str, Any]:
    """物料维度匹配"""
    discrepancies = []

    po_codes = {item["item_code"] for item in po.get("items", [])}
    receipt_codes = {item["item_code"] for item in receipt.get("items", [])}
    invoice_codes = {item["item_code"] for item in invoice.get("items", [])}

    # PO中有但入库单中没有的
    missing_in_receipt = po_codes - receipt_codes
    for code in missing_in_receipt:
        item = next(i for i in po["items"] if i["item_code"] == code)
        discrepancies.append({
            "dimension": "items",
            "level": "warning",
            "item_code": code,
            "item_name": item.get("item_name", ""),
            "description": f"物料 {item.get('item_name', code)} 在入库单中未找到",
        })

    # PO中有但发票中没有的
    missing_in_invoice = po_codes - invoice_codes
    for code in missing_in_invoice:
        item = next(i for i in po["items"] if i["item_code"] == code)
        discrepancies.append({
            "dimension": "items",
            "level": "warning",
            "item_code": code,
            "item_name": item.get("item_name", ""),
            "description": f"物料 {item.get('item_name', code)} 在发票中未找到",
        })

    # 发票中有但PO中没有的
    extra_in_invoice = invoice_codes - po_codes
    for code in extra_in_invoice:
        item = next(i for i in invoice["items"] if i["item_code"] == code)
        discrepancies.append({
            "dimension": "items",
            "level": "critical",
            "item_code": code,
            "item_name": item.get("item_name", ""),
            "description": f"物料 {item.get('item_name', code)} 在发票中存在但采购订单中未找到",
        })

    score = 100.0
    for d in discrepancies:
        if d["level"] == "critical":
            score -= 50
        elif d["level"] == "warning":
            score -= 25
    score = max(0, score)

    level = "ok"
    if any(d["level"] == "critical" for d in discrepancies):
        level = "critical"
    elif discrepancies:
        level = "warning"

    return {
        "match": level == "ok",
        "score": score,
        "po_items": len(po_codes),
        "receipt_items": len(receipt_codes),
        "invoice_items": len(invoice_codes),
        "level": level,
        "discrepancies": discrepancies,
    }


def _match_dates(po: Dict, receipt: Dict, invoice: Dict) -> Dict[str, Any]:
    """日期逻辑匹配"""
    discrepancies = []

    po_date = po.get("po_date", "")
    receipt_date = receipt.get("receipt_date", "")
    invoice_date = invoice.get("invoice_date", "")

    score = 100.0
    level = "ok"

    # 入库日期应 >= 采购日期
    if po_date and receipt_date and receipt_date < po_date:
        discrepancies.append({
            "dimension": "dates",
            "level": "critical",
            "po_date": po_date,
            "receipt_date": receipt_date,
            "description": f"入库日期({receipt_date})早于采购日期({po_date})，逻辑异常",
        })
        score -= 50
        level = "critical"

    # 发票日期应 >= 入库日期
    if receipt_date and invoice_date and invoice_date < receipt_date:
        discrepancies.append({
            "dimension": "dates",
            "level": "critical",
            "receipt_date": receipt_date,
            "invoice_date": invoice_date,
            "description": f"发票日期({invoice_date})早于入库日期({receipt_date})，逻辑异常",
        })
        score -= 50
        level = "critical"

    return {
        "match": level == "ok",
        "score": score,
        "po_date": po_date,
        "receipt_date": receipt_date,
        "invoice_date": invoice_date,
        "level": level,
        "discrepancies": discrepancies,
    }
```

---

### 4.3 report_generate 节点

**功能:** 生成三单匹配报告和差异处理建议。

```python
# backend/graph/sub/three_way_match_graph.py (report_generate 节点)

from loguru import logger


async def match_report_generate(state: ThreeWayMatchState) -> ThreeWayMatchState:
    """三单匹配 - 报告生成节点"""
    state["current_node"] = "report_generate"

    match_result = state.get("match_result", {})
    discrepancies = state.get("discrepancies", [])
    po = state.get("purchase_order", {})
    receipt = state.get("receipt_order", {})
    invoice = state.get("invoice", {})

    # 生成建议方案
    actions = _generate_actions(match_result, discrepancies)
    state["suggested_actions"] = actions

    # 格式化报告
    lines = []
    score = match_result.get("match_score", 0)
    overall_match = match_result.get("overall_match", False)

    # 1. 总体结果
    status_icon = "✅" if overall_match else ("⚠️" if score >= 70 else "❌")
    lines.append(f"## {status_icon} 三单匹配报告")
    lines.append("")
    lines.append(f"- **匹配结果**: {'通过' if overall_match else '未通过'}")
    lines.append(f"- **匹配得分**: {score:.1f}/100")
    lines.append(f"- **采购订单**: {po.get('po_id', '')}")
    lines.append(f"- **入库单**: {receipt.get('receipt_id', '')}")
    lines.append(f"- **发票**: {invoice.get('invoice_id', '')}")
    lines.append("")

    # 2. 各维度得分
    dimensions = match_result.get("dimensions", {})
    lines.append("### 维度得分")
    lines.append("")
    lines.append("| 维度 | 得分 | 状态 |")
    lines.append("|------|------|------|")
    dim_labels = {
        "quantity": "数量匹配",
        "amount": "金额匹配",
        "items": "物料匹配",
        "dates": "日期逻辑",
    }
    for dim_key, dim_label in dim_labels.items():
        dim = dimensions.get(dim_key, {})
        dim_score = dim.get("score", 0)
        level = dim.get("level", "ok")
        icon = {"ok": "✅", "warning": "⚠️", "critical": "❌"}.get(level, "")
        lines.append(f"| {dim_label} | {dim_score:.0f} | {icon} {level} |")
    lines.append("")

    # 3. 差异明细
    if discrepancies:
        lines.append("### 差异明细")
        lines.append("")
        lines.append("| 级别 | 维度 | 描述 |")
        lines.append("|------|------|------|")
        for disc in discrepancies:
            level_label = {"critical": "严重", "warning": "警告", "info": "提示"}
            lines.append(
                f"| {level_label.get(disc.get('level', ''), '')} "
                f"| {disc.get('dimension', '')} "
                f"| {disc.get('description', '')} |"
            )
        lines.append("")

    # 4. 处理建议
    if actions:
        lines.append("### 处理建议")
        lines.append("")
        for i, action in enumerate(actions, 1):
            lines.append(f"{i}. {action}")
        lines.append("")

    # 5. 三单对比表
    lines.append("### 三单对比")
    lines.append("")
    po_items = po.get("items", [])
    if po_items:
        lines.append("| 物料名称 | PO 数量 | 入库数量 | 发票数量 | PO 单价 | 发票单价 |")
        lines.append("|---------|--------|---------|---------|--------|--------|")
        receipt_items_map = {
            item["item_code"]: item for item in receipt.get("items", [])
        }
        invoice_items_map = {
            item["item_code"]: item for item in invoice.get("items", [])
        }
        for po_item in po_items:
            code = po_item["item_code"]
            rec_item = receipt_items_map.get(code, {})
            inv_item = invoice_items_map.get(code, {})
            lines.append(
                f"| {po_item.get('item_name', '')} "
                f"| {po_item.get('quantity', '-')} "
                f"| {rec_item.get('quantity_received', '-')} "
                f"| {inv_item.get('quantity', '-')} "
                f"| ¥{po_item.get('unit_price', 0):,.2f} "
                f"| ¥{inv_item.get('unit_price', 0) if inv_item else '-'} |"
            )

    output = "\n".join(lines)
    state["formatted_output"] = output
    state["stream_output"] = output

    state["node_results"]["report_generate"] = {
        "status": "success",
        "output_length": len(output),
    }

    logger.info(f"三单匹配报告生成完成: {len(output)} 字符, {len(actions)} 条建议")
    return state


def _generate_actions(
    match_result: Dict[str, Any],
    discrepancies: List[Dict[str, Any]],
) -> List[str]:
    """生成处理建议"""
    actions = []
    score = match_result.get("match_score", 0)

    if score >= 95:
        actions.append("三单匹配通过，可直接进入付款流程")
        return actions

    # 按差异生成建议
    for disc in discrepancies:
        dim = disc.get("dimension", "")
        level = disc.get("level", "")

        if dim == "quantity":
            if level == "critical":
                actions.append(f"数量严重差异，建议暂停付款，联系供应商核实原因")
            elif level == "warning":
                actions.append(f"数量存在差异({disc.get('deviation_pct', 0)}%)，建议与供应商确认后调整付款金额")

        elif dim == "amount":
            if level == "critical":
                actions.append(f"金额严重差异(¥{disc.get('deviation_amount', 0):,.2f})，建议拒付并要求重新开票")
            elif level == "warning":
                actions.append(f"金额存在差异，建议按实际入库金额付款")

        elif dim == "items":
            if level == "critical":
                actions.append(f"发票中存在采购订单外的物料，建议退回重开")
            elif level == "warning":
                actions.append(f"部分物料未在入库单/发票中体现，请核实是否已入库")

        elif dim == "dates":
            if level == "critical":
                actions.append(f"单据日期逻辑异常，建议核实单据真实性")

    if not actions:
        actions.append("建议人工复核差异后确认付款")

    return actions
```

---

## 5. Edge 与条件路由

### 5.1 固定边

| 源节点 | 目标节点 | 说明 |
|--------|---------|------|
| entry_point | data_prepare | Sub Graph 入口 |
| data_prepare | match_compare | 数据就绪后匹配 |
| match_compare | report_generate | 匹配完成后生成报告 |
| report_generate | END | 返回 Main Graph |

### 5.2 条件边

| 条件 | 源节点 | 条件逻辑 | 目标节点 |
|------|--------|---------|---------|
| 数据缺失 | data_prepare | PO/Receipt/Invoice 任一为空 | END（返回错误） |
| 匹配通过 | match_compare | overall_match=true | report_generate（简化报告） |
| 匹配未通过 | match_compare | overall_match=false | report_generate（详细报告+建议） |

### 5.3 Graph 构建代码

```python
# backend/graph/sub/three_way_match_graph.py (构建部分)

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.redis import RedisSaver


def _should_continue_after_prepare(state: ThreeWayMatchState) -> str:
    if state.get("error_code"):
        return "end"
    po = state.get("purchase_order", {})
    receipt = state.get("receipt_order", {})
    invoice = state.get("invoice", {})
    if not po or not receipt or not invoice:
        return "end"
    return "match_compare"


def build_three_way_match_graph(redis_url: str = "redis://localhost:6379/2") -> StateGraph:
    """构建三单匹配 Sub Graph"""
    workflow = StateGraph(ThreeWayMatchState)

    workflow.add_node("data_prepare", match_data_prepare)
    workflow.add_node("match_compare", match_compare)
    workflow.add_node("report_generate", match_report_generate)

    workflow.set_entry_point("data_prepare")

    workflow.add_conditional_edges(
        "data_prepare",
        _should_continue_after_prepare,
        {"match_compare": "match_compare", "end": END},
    )
    workflow.add_edge("match_compare", "report_generate")
    workflow.add_edge("report_generate", END)

    checkpointer = RedisSaver.from_conn_string(redis_url)

    return workflow.compile(checkpointer=checkpointer)
```

---

## 6. Streaming 流式输出

### 6.1 流式策略

| 阶段 | 流式方式 | 输出内容 |
|------|---------|---------|
| data_prepare | 节点事件 | "正在加载采购订单...", "正在加载入库单...", "正在加载发票..." |
| match_compare | 进度事件 | "正在执行数量匹配...", "正在执行金额匹配..." |
| report_generate | 块流式 | Markdown 报告逐段输出 |

### 6.2 流式实现

```python
async def match_graph_stream(
    state: ThreeWayMatchState,
    mcp_gateway: MCPGateway,
    checkpointer: Any,
) -> AsyncGenerator[Dict[str, Any], None]:
    """三单匹配 Graph - 流式执行器"""

    # 1. data_prepare
    yield {"event": "node_start", "node": "data_prepare",
           "message": "正在加载三单数据..."}
    state = await match_data_prepare(state, mcp_gateway)
    yield {"event": "node_end", "node": "data_prepare"}

    if state.get("error_code"):
        yield {"event": "error", "code": state["error_code"],
               "message": state["error_message"]}
        return

    # 2. match_compare
    yield {"event": "node_start", "node": "match_compare",
           "message": "正在进行三单匹配..."}

    # 逐维度推送进度
    dimensions = ["quantity", "amount", "items", "dates"]
    dim_labels = {"quantity": "数量匹配", "amount": "金额匹配",
                   "items": "物料匹配", "dates": "日期逻辑"}

    state = await match_compare(state)
    for dim_key in dimensions:
        dim = state["match_result"]["dimensions"].get(dim_key, {})
        yield {
            "event": "progress",
            "node": "match_compare",
            "dimension": dim_labels.get(dim_key, dim_key),
            "score": dim.get("score", 0),
            "level": dim.get("level", "ok"),
        }

    yield {"event": "node_end", "node": "match_compare",
           "match_score": state["match_result"]["match_score"]}

    # 3. report_generate
    yield {"event": "node_start", "node": "report_generate",
           "message": "正在生成匹配报告..."}
    state = await match_report_generate(state)
    yield {"event": "node_end", "node": "report_generate"}

    yield {
        "event": "complete",
        "output": state.get("formatted_output", ""),
        "match_result": state.get("match_result", {}),
        "discrepancies": state.get("discrepancies", []),
        "suggested_actions": state.get("suggested_actions", []),
    }
```

---

## 7. Retry 重试策略

| 节点 | 重试次数 | 退避策略 | 重试条件 | 失败后行为 |
|------|---------|---------|---------|-----------|
| data_prepare | 3 | 指数退避 1s→2s→4s | MCP 超时/连接失败 | 返回"三单数据获取失败" |
| match_compare | 0 | 不重试 | N/A（纯规则计算） | N/A |
| report_generate | 0 | 不重试 | N/A（纯内存操作） | N/A |

---

## 8. Checkpoint 检查点

| Checkpoint 时机 | 持久化内容 | TTL |
|----------------|-----------|-----|
| data_prepare 完成后 | 三单原始数据 | 1小时 |
| match_compare 完成后 | 匹配结果 + 差异清单 | 1小时 |
| report_generate 完成后 | 最终报告 | 24小时（供审计） |

```python
CKPT_KEY_FORMAT = "t3m:checkpoint:{session_id}:{node_name}"
CKPT_TTL_SHORT = 3600   # 1小时
CKPT_TTL_LONG = 86400   # 24小时
```

---

## 9. Memory 记忆管理

### 9.1 历史匹配模式记忆

```python
class MatchMemoryManager:
    """三单匹配记忆管理器"""

    async def save_match_pattern(
        self, tenant_id: str, supplier_name: str, match_result: Dict
    ) -> None:
        """保存匹配模式（用于异常供应商行为分析）"""
        await self.redis.hset(
            f"match:patterns:{tenant_id}",
            supplier_name,
            json.dumps({
                "last_match_score": match_result["match_score"],
                "discrepancy_count": len(match_result.get("discrepancies", [])),
                "timestamp": datetime.now().isoformat(),
            }),
        )

    async def get_supplier_match_history(
        self, tenant_id: str, supplier_name: str
    ) -> Optional[Dict]:
        """获取供应商历史匹配记录"""
        data = await self.redis.hget(
            f"match:patterns:{tenant_id}", supplier_name
        )
        return json.loads(data) if data else None
```

---

## 10. 生命周期

```mermaid
sequenceDiagram
    participant MG as Main Graph
    participant TM as Three-Way Match Graph
    participant ERP as ERP MCP
    participant INV as Inventory MCP
    participant CK as Redis Checkpoint

    MG->>TM: 路由到 Three-Way Match Graph
    TM->>TM: 初始化 State(po_id, receipt_id, invoice_id)

    Note over TM: === data_prepare ===
    par 并行 MCP 调用
        TM->>ERP: get_purchase_order(po_id)
        ERP-->>TM: 采购订单数据
    and
        TM->>INV: get_receipt_order(receipt_id)
        INV-->>TM: 入库单数据
    and
        TM->>ERP: get_invoice(invoice_id)
        ERP-->>TM: 发票数据
    end
    TM->>CK: Save Checkpoint #1

    Note over TM: === match_compare ===
    TM->>TM: 数量匹配 (规则引擎)
    TM->>TM: 金额匹配 (规则引擎)
    TM->>TM: 物料匹配 (规则引擎)
    TM->>TM: 日期逻辑匹配 (规则引擎)
    TM->>CK: Save Checkpoint #2

    Note over TM: === report_generate ===
    TM->>TM: 生成差异报告 + 处理建议
    TM->>CK: Save Checkpoint #3

    TM-->>MG: 返回匹配报告
```

---

## 11. DTO 定义

```python
# backend/dto/three_way_match.py

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class MatchDimension(BaseModel):
    """匹配维度结果"""
    match: bool = Field(description="是否匹配")
    score: float = Field(description="维度得分")
    level: str = Field(description="级别: ok/warning/critical")


class MatchDiscrepancy(BaseModel):
    """匹配差异"""
    dimension: str = Field(description="差异维度")
    level: str = Field(description="差异级别")
    description: str = Field(description="差异描述")
    deviation_pct: float = Field(default=0, description="偏差百分比")
    deviation_amount: float = Field(default=0, description="偏差金额")


class ThreeWayMatchResult(BaseModel):
    """三单匹配结果"""
    overall_match: bool = Field(description="总体是否匹配")
    match_score: float = Field(description="匹配得分 0-100")
    dimensions: Dict[str, MatchDimension] = Field(description="各维度结果")
    discrepancies: List[MatchDiscrepancy] = Field(default_factory=list, description="差异清单")
    suggested_actions: List[str] = Field(default_factory=list, description="处理建议")
```

---

## 12. MCP 调用清单

| 序号 | MCP Tool | 调用节点 | 参数 | 返回值 | 必填 |
|------|---------|---------|------|--------|------|
| 1 | `erp.get_purchase_order` | data_prepare | `po_id` | `purchase_order{}` | 是 |
| 2 | `inventory.get_receipt_order` | data_prepare | `receipt_id` | `receipt_order{}` | 是 |
| 3 | `erp.get_invoice` | data_prepare | `invoice_id` | `invoice{}` | 是 |

---

## 13. 时序图

```mermaid
sequenceDiagram
    actor User as 财务人员
    participant MG as Main Graph
    participant TM as Three-Way Match Graph
    participant ERP as ERP MCP
    participant INV as Inventory MCP
    participant CK as Redis Checkpoint

    User->>MG: "匹配 PO-2026-001 的三单"
    MG->>MG: intent_router → three_way_match
    MG->>TM: 路由到 Three-Way Match Graph

    par 并行获取三单
        TM->>ERP: get_purchase_order("PO-2026-001")
        ERP-->>TM: 采购订单 (100台, ¥565,000)
    and
        TM->>INV: get_receipt_order("REC-2026-001")
        INV-->>TM: 入库单 (98台)
    and
        TM->>ERP: get_invoice("INV-2026-001")
        ERP-->>TM: 发票 (100台, ¥565,000)
    end

    TM->>CK: Save Checkpoint #1

    TM->>TM: 数量匹配: 98 vs 100 → 差异2%
    TM->>TM: 金额匹配: ¥565,000 vs ¥565,000 → 通过
    TM->>TM: 物料匹配: ITEM-001 → 通过
    TM->>TM: 日期逻辑: 6/1→6/20→6/25 → 通过

    TM->>CK: Save Checkpoint #2

    TM->>TM: 生成差异报告 + 建议
    TM->>CK: Save Checkpoint #3

    TM-->>MG: 匹配得分 85, 1个差异
    MG-->>User: SSE 流式输出报告
```

---

## 14. 异常处理

| 场景 | 错误码 | 处理方式 |
|------|--------|---------|
| 缺少 PO/Receipt/Invoice 编号 | 4090 | 返回"请提供完整的三单编号" |
| PO 不存在 | 4091 | 返回"采购订单不存在" |
| 入库单不存在 | 4092 | 返回"入库单不存在" |
| 发票不存在 | 4093 | 返回"发票不存在" |
| 单据关联不一致 | 无 | 记录 Warning，继续匹配 |
| 全部 MCP 调用失败 | 4090 | 返回"三单数据获取失败" |
| 部分 MCP 调用失败 | 无 | 使用可用数据匹配，标注缺失单据 |
| PO 无明细行 | 无 | 返回"采购订单无明细行" |

---

## 15. 差异分级标准

| 级别 | 图标 | 定义 | 财务处理 | 审批要求 |
|------|------|------|---------|---------|
| Critical | ❌ | 数量差异>10% 或 金额差异>5% 或 日期逻辑错误 | 暂停付款 | 需要财务主管审批 |
| Warning | ⚠️ | 数量差异 5-10% 或 金额差异 1-5% 或 物料不完整 | 按实收金额付款 | 需要财务人员确认 |
| Info | ℹ️ | 微小偏差 | 正常付款 | 无需特殊审批 |
| OK | ✅ | 完全匹配 | 正常付款 | 无需审批 |

---

## 16. 性能要求

| 指标 | 目标值 |
|------|--------|
| data_prepare 执行时间 | < 2s（3个 MCP 并行调用） |
| match_compare 执行时间 | < 500ms（纯规则引擎计算） |
| report_generate 执行时间 | < 200ms |
| Three-Way Match 总执行时间 | < 5s |
| 单次 MCP 调用超时 | 10s |

---

## 17. 边界条件

| 边界场景 | 预期行为 |
|---------|---------|
| 分批次入库 | 按入库单编号逐一匹配，汇总数量 |
| 部分退货 | 入库单标注 rejected 数量，匹配时扣除 |
| 红字发票（冲红） | 负金额发票，反向匹配 |
| 外币采购 | 金额匹配前按 PO 币种统一汇率折算 |
| 预付款发票 | 标注"预付款"，仅匹配金额不匹配物料 |
| 含赠品 | Invoice 中赠品行标注 gift=true，忽略数量匹配 |
| PO 含多批次明细 | 按 item_code 逐物料匹配 |

---

## 18. 安全要求

| 安全维度 | 要求 |
|---------|------|
| 身份认证 | JWT 验证（Main Graph 前置拦截） |
| 数据权限 | 租户隔离，仅可访问本租户单据 |
| 操作审计 | 每次匹配操作记录 audit_log |
| 金额敏感 | 日志中金额脱敏（仅记录差异百分比） |

---

## 19. 开发约束

| 约束项 | 规则 |
|--------|------|
| 匹配规则 | 定义在 MATCH_TOLERANCE 字典中，不可分散 |
| 差异级别 | 严格按 4 级标准，不可新增 |
| 节点数量 | 固定 3 个 |
| MCP 调用 | 固定 3 个 Tool |
| 数据库访问 | Graph 层禁止直接访问 DB |
| 日志 | 使用 Loguru |

---

## 20. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Three-Way Match Graph 设计 |
