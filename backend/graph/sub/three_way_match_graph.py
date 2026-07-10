# backend/graph/sub/three_way_match_graph.py

from typing import TypedDict, Literal, Dict, Any, List
from langgraph.graph import StateGraph, START, END
from loguru import logger

from backend.graph.state import SubGraphBaseState
from backend.graph.checkpoint.checkpoint_config import create_redis_saver
from backend.mcp.gateway import mcp_gateway, MCPToolCall
from backend.mcp.erp_mcp import (  # noqa: F401 — 触发注册
    GetPurchaseOrderTool, GetContractTool, GetInvoiceTool,
)


class ThreeWayMatchState(SubGraphBaseState):
    """三单匹配 Graph State"""
    # 文档标识符
    po_id: str
    receipt_id: str
    invoice_id: str
    # MCP 查询结果
    purchase_order: Dict[str, Any]
    receipt_order: Dict[str, Any]
    invoice: Dict[str, Any]
    # 匹配结果
    match_result: Dict[str, Any]
    discrepancies: List[Dict[str, Any]]
    suggested_actions: List[str]
    formatted_output: str


def create_three_way_match_graph() -> StateGraph:
    """创建三单匹配 Sub Graph（3 节点：data_prepare / match_compare / report_generate）"""
    workflow = StateGraph(ThreeWayMatchState)

    workflow.add_node("data_prepare", data_prepare_node)
    workflow.add_node("match_compare", match_compare_node)
    workflow.add_node("report_generate", report_generate_node)

    # START → data_prepare → (conditional) → match_compare → report_generate → END
    workflow.add_edge(START, "data_prepare")
    workflow.add_conditional_edges(
        "data_prepare",
        route_after_prepare,
        {"continue": "match_compare", "end": END},
    )
    workflow.add_edge("match_compare", "report_generate")
    workflow.add_edge("report_generate", END)

    saver = create_redis_saver(ttl=3600)
    compiled_graph = workflow.compile(checkpointer=saver)
    logger.info("ThreeWayMatch Graph 编译完成（RedisSaver）")
    return compiled_graph


async def data_prepare_node(state: ThreeWayMatchState) -> dict:
    """数据准备：并行调用 ERP MCP 获取 PO、入库单、发票"""
    try:
        po_id = state.get("po_id", "")
        receipt_id = state.get("receipt_id", "")
        invoice_id = state.get("invoice_id", "")

        logger.info(f"三单匹配: 数据准备 po_id={po_id} receipt_id={receipt_id} invoice_id={invoice_id}")

        calls = [
            MCPToolCall(
                server_name="erp", tool_name="get_purchase_order",
                params={"order_no": po_id, "include_details": True},
            ),
            MCPToolCall(
                server_name="erp", tool_name="get_contract",
                params={"contract_no": receipt_id},
            ),
            MCPToolCall(
                server_name="erp", tool_name="get_invoice",
                params={"invoice_no": invoice_id},
            ),
        ]

        results = await mcp_gateway.batch_call(calls)

        purchase_order: Dict[str, Any] = {}
        receipt_order: Dict[str, Any] = {}
        invoice: Dict[str, Any] = {}

        for r in results:
            if r.tool_name == "get_purchase_order" and r.data:
                purchase_order = r.data
            elif r.tool_name == "get_contract" and r.data:
                receipt_order = r.data
            elif r.tool_name == "get_invoice" and r.data:
                invoice = r.data

        all_loaded = bool(purchase_order and receipt_order and invoice)

        return {
            "purchase_order": purchase_order,
            "receipt_order": receipt_order,
            "invoice": invoice,
            "mcp_results": [r.to_dict() for r in results],
            "current_node": "data_prepare",
            "business_context": {**state.get("business_context", {}), "all_loaded": all_loaded},
        }
    except Exception as e:
        logger.error(f"三单匹配数据准备失败: {e}")
        return {
            "error_code": "GRAPH_MATCH_ERROR",
            "error_message": str(e),
            "business_context": {**state.get("business_context", {}), "all_loaded": False},
        }


def route_after_prepare(state: ThreeWayMatchState) -> Literal["continue", "end"]:
    """PO/Receipt/Invoice 全部加载成功 → match_compare，否则 → END"""
    if state.get("error_code"):
        return "end"
    if state.get("business_context", {}).get("all_loaded", False):
        return "continue"
    return "end"


# ── 四维匹配引擎权重 ──────────────────────────────────────────────
MATCH_WEIGHTS = {
    "quantity": 0.30,   # 数量
    "amount": 0.30,     # 金额
    "items": 0.25,      # 物料
    "dates": 0.15,      # 日期
}


async def match_compare_node(state: ThreeWayMatchState) -> dict:
    """四维比对引擎：数量(30%) / 金额(30%) / 物料(25%) / 日期(15%) 加权评分"""
    try:
        po = state.get("purchase_order", {})
        receipt = state.get("receipt_order", {})
        inv = state.get("invoice", {})

        logger.info("三单匹配: 执行四维加权比对")

        discrepancies: List[Dict[str, Any]] = []
        dim_results: Dict[str, Any] = {}

        # ── 1. 数量比对 (权重 30%) ─────────────────────────────
        po_qty = po.get("total_quantity") or po.get("quantity", 0)
        receipt_qty = receipt.get("total_quantity") or receipt.get("quantity", 0)
        invoice_qty = inv.get("total_quantity") or inv.get("quantity", 0)

        qty_po_receipt = _ratio_diff(po_qty, receipt_qty)
        qty_receipt_inv = _ratio_diff(receipt_qty, invoice_qty)
        qty_max_ratio = max(qty_po_receipt, qty_receipt_inv)

        if qty_max_ratio <= 0.05:
            qty_status = "ok"
            qty_score = 1.0
        elif qty_max_ratio <= 0.10:
            qty_status = "warning"
            qty_score = 0.7
            discrepancies.append({
                "dimension": "数量",
                "severity": "warning",
                "po_qty": po_qty,
                "receipt_qty": receipt_qty,
                "invoice_qty": invoice_qty,
                "tolerance": f"{qty_max_ratio:.1%} (±5% 警告)",
            })
        else:
            qty_status = "critical"
            qty_score = 0.0
            discrepancies.append({
                "dimension": "数量",
                "severity": "critical",
                "po_qty": po_qty,
                "receipt_qty": receipt_qty,
                "invoice_qty": invoice_qty,
                "tolerance": f"{qty_max_ratio:.1%} (±10% 严重)",
            })

        dim_results["quantity"] = {"status": qty_status, "score": qty_score}

        # ── 2. 金额比对 (权重 30%) ─────────────────────────────
        po_amt = po.get("total_amount", 0)
        receipt_amt = receipt.get("total_amount", 0)
        invoice_amt = inv.get("total_amount") or inv.get("amount", 0)

        amt_po_receipt = _ratio_diff(po_amt, receipt_amt)
        amt_abs_diff = abs(po_amt - receipt_amt)
        amt_receipt_inv = _ratio_diff(receipt_amt, invoice_amt)

        amt_max_ratio = max(amt_po_receipt, amt_receipt_inv)

        if amt_max_ratio <= 0.01 and amt_abs_diff <= 100:
            amt_status = "ok"
            amt_score = 1.0
        elif amt_max_ratio <= 0.05:
            amt_status = "warning"
            amt_score = 0.6
            discrepancies.append({
                "dimension": "金额",
                "severity": "warning",
                "po_amount": po_amt,
                "receipt_amount": receipt_amt,
                "invoice_amount": invoice_amt,
                "tolerance": f"{amt_max_ratio:.1%} (±1% 或 ¥100 警告)",
            })
        else:
            amt_status = "critical"
            amt_score = 0.0
            discrepancies.append({
                "dimension": "金额",
                "severity": "critical",
                "po_amount": po_amt,
                "receipt_amount": receipt_amt,
                "invoice_amount": invoice_amt,
                "tolerance": f"{amt_max_ratio:.1%} (±5% 严重)",
            })

        dim_results["amount"] = {"status": amt_status, "score": amt_score}

        # ── 3. 物料比对 (权重 25%) ─────────────────────────────
        po_items = po.get("items", [])
        receipt_items = receipt.get("items", [])
        invoice_items = inv.get("items", [])

        po_codes = {i.get("material_code") or i.get("item_name") or i.get("name", "") for i in po_items}
        receipt_codes = {i.get("material_code") or i.get("item_name") or i.get("name", "") for i in receipt_items}
        invoice_codes = {i.get("material_code") or i.get("item_name") or i.get("name", "") for i in invoice_items}

        item_match = (po_codes == receipt_codes == invoice_codes)

        if item_match:
            item_status = "ok"
            item_score = 1.0
        else:
            item_status = "critical"
            item_score = 0.0
            missing_in_receipt = po_codes - receipt_codes
            missing_in_invoice = receipt_codes - invoice_codes
            extra_in_invoice = invoice_codes - po_codes
            discrepancies.append({
                "dimension": "物料",
                "severity": "critical",
                "po_items": list(po_codes),
                "receipt_items": list(receipt_codes),
                "invoice_items": list(invoice_codes),
                "missing_in_receipt": list(missing_in_receipt),
                "missing_in_invoice": list(missing_in_invoice),
                "extra_in_invoice": list(extra_in_invoice),
            })

        dim_results["items"] = {"status": item_status, "score": item_score}

        # ── 4. 日期比对 (权重 15%) ─────────────────────────────
        po_date = str(po.get("order_date") or po.get("date", ""))
        receipt_date = str(receipt.get("receipt_date") or receipt.get("date", ""))
        invoice_date = str(inv.get("invoice_date") or inv.get("date", ""))

        date_issues = []
        if po_date and receipt_date and receipt_date < po_date:
            date_issues.append("入库日期早于PO日期")
        if receipt_date and invoice_date and invoice_date < receipt_date:
            date_issues.append("发票日期早于入库日期")

        if not date_issues:
            date_status = "ok"
            date_score = 1.0
        else:
            date_status = "warning"
            date_score = 0.5
            discrepancies.append({
                "dimension": "日期",
                "severity": "warning",
                "po_date": po_date,
                "receipt_date": receipt_date,
                "invoice_date": invoice_date,
                "issues": date_issues,
            })

        dim_results["dates"] = {"status": date_status, "score": date_score}

        # ── 加权总分 ─────────────────────────────────────────────
        overall_score = sum(
            dim_results[dim]["score"] * weight
            for dim, weight in MATCH_WEIGHTS.items()
        )

        if overall_score >= 0.95:
            match_level = "完全匹配"
            severity = "OK"
        elif overall_score >= 0.70:
            match_level = "轻微差异"
            severity = "Warning"
        elif overall_score >= 0.40:
            match_level = "显著差异"
            severity = "Critical"
        else:
            match_level = "严重差异"
            severity = "Critical"

        # ── 建议操作 ─────────────────────────────────────────────
        suggested_actions: List[str] = []
        for d in discrepancies:
            if d.get("severity") == "critical":
                suggested_actions.append(f"[严重] {d['dimension']}不匹配，需人工审核")
            elif d.get("severity") == "warning":
                suggested_actions.append(f"[警告] {d['dimension']}偏差超阈值，建议复核")

        if not suggested_actions:
            suggested_actions.append("三方数据一致，可正常流转")

        match_result = {
            "overall_score": round(overall_score, 4),
            "match_level": match_level,
            "severity": severity,
            "dimensions": dim_results,
        }

        return {
            "match_result": match_result,
            "discrepancies": discrepancies,
            "suggested_actions": suggested_actions,
            "current_node": "match_compare",
        }
    except Exception as e:
        logger.error(f"三单匹配比对失败: {e}")
        return {"error_code": "GRAPH_MATCH_ERROR", "error_message": str(e)}


async def report_generate_node(state: ThreeWayMatchState) -> dict:
    """生成差异报告（Markdown 格式）"""
    import json

    match_result = state.get("match_result", {})
    discrepancies = state.get("discrepancies", [])
    suggested_actions = state.get("suggested_actions", [])

    parts = ["## 三单匹配结果", ""]

    severity = match_result.get("severity", "OK")
    match_level = match_result.get("match_level", "未知")
    overall_score = match_result.get("overall_score", 1.0)

    if severity == "OK":
        parts.append(f":white_check_mark: **匹配结果: {match_level}** (得分: {overall_score:.2%})")
    elif severity == "Warning":
        parts.append(f":warning: **匹配结果: {match_level}** (得分: {overall_score:.2%})")
    else:
        parts.append(f":x: **匹配结果: {match_level}** (得分: {overall_score:.2%})")

    parts.append("")

    # 各维度详情
    dimensions = match_result.get("dimensions", {})
    dim_names = {"quantity": "数量", "amount": "金额", "items": "物料", "dates": "日期"}
    parts.append("### 各维度评分 (权重)")
    for dim_key, weight in MATCH_WEIGHTS.items():
        name = dim_names.get(dim_key, dim_key)
        dim_data = dimensions.get(dim_key, {})
        status = dim_data.get("status", "unknown")
        score = dim_data.get("score", 0)
        icon = ":white_check_mark:" if status == "ok" else ":warning:" if status == "warning" else ":x:"
        parts.append(f"- {icon} {name} ({weight:.0%}): {score:.0%} [{status}]")

    # 差异明细
    if discrepancies:
        parts.append("")
        parts.append("### 差异明细")
        for i, d in enumerate(discrepancies, 1):
            sev_icon = ":x:" if d.get("severity") == "critical" else ":warning:"
            parts.append(f"{i}. {sev_icon} **{d['dimension']}** ({d.get('severity', '')})")
            details = {k: v for k, v in d.items() if k not in ("dimension", "severity")}
            parts.append(f"   ```json\n   {json.dumps(details, ensure_ascii=False)}\n   ```")

    # 建议操作
    if suggested_actions:
        parts.append("")
        parts.append("### 建议操作")
        for action in suggested_actions:
            parts.append(f"- {action}")

    formatted_output = "\n".join(parts)

    return {
        "formatted_output": formatted_output,
        "stream_output": formatted_output,
        "current_node": "report_generate",
    }


def _ratio_diff(a: float, b: float) -> float:
    """计算两个数值的相对差异率（避免除零）"""
    if a == 0 and b == 0:
        return 0.0
    denominator = (abs(a) + abs(b)) / 2
    if denominator == 0:
        return 0.0
    return abs(a - b) / denominator


three_way_match_graph = create_three_way_match_graph()
