# backend/graph/sub/three_way_match_graph.py

import os
from typing import TypedDict, Literal, Dict, Any, List, Optional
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


def create_three_way_match_graph() -> StateGraph:
    """创建三单匹配 Sub Graph

    节点流程：
    - 有文件 → file_parse → data_prepare(选填) → match_compare → report_generate
    - 无文件 → data_prepare → match_compare → report_generate
    """
    workflow = StateGraph(ThreeWayMatchState)

    workflow.add_node("file_parse", file_parse_node)
    workflow.add_node("data_prepare", data_prepare_node)
    workflow.add_node("match_compare", match_compare_node)
    workflow.add_node("report_generate", report_generate_node)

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
    # 如果有 po_id/receipt_id/invoice_id 可补充 MCP 数据
    if state.get("po_id") or state.get("receipt_id") or state.get("invoice_id"):
        return "data_prepare"
    return "match_compare"


def route_after_prepare(state: ThreeWayMatchState) -> Literal["continue", "end"]:
    """数据就绪检查"""
    if state.get("error_code"):
        return "end"
    # 至少有两种数据才能比对
    data_count = sum([
        bool(state.get("purchase_order") or state.get("po_parsed")),
        bool(state.get("receipt_order") or state.get("receipt_parsed")),
        bool(state.get("invoice") or state.get("invoice_parsed")),
    ])
    return "continue" if data_count >= 2 else "end"


# ── 文件解析节点 ─────────────────────────────────────────────────

async def file_parse_node(state: ThreeWayMatchState) -> dict:
    """文件解析节点：调用 Qwen-VL 提取上传文件的结构化字段"""
    from backend.ai.qwenvl_client import qwenvl_client

    result: Dict[str, Any] = {}

    file_tasks = [
        ("po_file_path", "purchase_order", "po_parsed"),
        ("receipt_file_path", "receipt", "receipt_parsed"),
        ("invoice_file_path", "invoice", "invoice_parsed"),
    ]

    for path_key, doc_type, output_key in file_tasks:
        file_path = state.get(path_key, "")
        if not file_path or not os.path.exists(file_path):
            continue

        try:
            logger.info(f"Qwen-VL 解析: {doc_type} ← {file_path}")
            parsed = await qwenvl_client.parse_document(file_path, doc_type)
            result[output_key] = parsed
            logger.info(f"Qwen-VL 提取完成: {doc_type}, 字段数={len(parsed)}")
        except Exception as e:
            logger.error(f"Qwen-VL 解析失败 ({doc_type}): {e}")
            result[output_key] = {"error": str(e)}

    return {
        **result,
        "current_node": "file_parse",
        "stream_output": f"文件解析完成，已提取 {len(result)} 份文档的结构化字段。",
    }


# ── 数据准备节点 ─────────────────────────────────────────────────

async def data_prepare_node(state: ThreeWayMatchState) -> dict:
    """数据准备：优先用文件解析结果，缺失部分通过 MCP 查库补全"""
    result: Dict[str, Any] = {}
    all_loaded = True

    # PO 数据
    if state.get("po_parsed") and not state.get("purchase_order"):
        result["purchase_order"] = state["po_parsed"]
        logger.info("使用文件解析的 PO 数据")
    elif state.get("po_id"):
        try:
            calls = [
                MCPToolCall(
                    server_name="erp", tool_name="get_purchase_order",
                    params={"order_no": state["po_id"], "include_details": True},
                ),
            ]
            mcp_results = await mcp_gateway.batch_call(calls)
            if mcp_results[0].data:
                result["purchase_order"] = mcp_results[0].data
            else:
                all_loaded = False
        except Exception as e:
            logger.warning(f"ERP 查询 PO 失败: {e}")
            all_loaded = False

    # 入库单数据
    if state.get("receipt_parsed") and not state.get("receipt_order"):
        result["receipt_order"] = state["receipt_parsed"]
        logger.info("使用文件解析的入库单数据")
    elif state.get("receipt_id"):
        try:
            calls = [
                MCPToolCall(
                    server_name="erp", tool_name="get_contract",
                    params={"contract_no": state["receipt_id"]},
                ),
            ]
            mcp_results = await mcp_gateway.batch_call(calls)
            if mcp_results[0].data:
                result["receipt_order"] = mcp_results[0].data
            else:
                all_loaded = False
        except Exception as e:
            logger.warning(f"ERP 查询入库单失败: {e}")
            all_loaded = False

    # 发票数据
    if state.get("invoice_parsed") and not state.get("invoice"):
        result["invoice"] = state["invoice_parsed"]
        logger.info("使用文件解析的发票数据")
    elif state.get("invoice_id"):
        try:
            calls = [
                MCPToolCall(
                    server_name="erp", tool_name="get_invoice",
                    params={"invoice_no": state["invoice_id"]},
                ),
            ]
            mcp_results = await mcp_gateway.batch_call(calls)
            if mcp_results[0].data:
                result["invoice"] = mcp_results[0].data
            else:
                all_loaded = False
        except Exception as e:
            logger.warning(f"ERP 查询发票失败: {e}")
            all_loaded = False

    return {
        **result,
        "business_context": {**state.get("business_context", {}), "all_loaded": all_loaded},
        "current_node": "data_prepare",
    }


# ── 四维匹配引擎权重 ──────────────────────────────────────────────
MATCH_WEIGHTS = {
    "quantity": 0.30,
    "amount": 0.30,
    "items": 0.25,
    "dates": 0.15,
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
        po_qty = _safe_float(po, "total_quantity", "quantity")
        receipt_qty = _safe_float(receipt, "total_quantity", "quantity")
        invoice_qty = _safe_float(inv, "total_quantity", "quantity")

        qty_po_receipt = _ratio_diff(po_qty, receipt_qty)
        qty_receipt_inv = _ratio_diff(receipt_qty, invoice_qty)
        qty_max_ratio = max(qty_po_receipt, qty_receipt_inv)

        if qty_max_ratio <= 0.05:
            dim_results["quantity"] = {"status": "ok", "score": 1.0}
        elif qty_max_ratio <= 0.10:
            dim_results["quantity"] = {"status": "warning", "score": 0.7}
            discrepancies.append({
                "dimension": "数量", "severity": "warning",
                "po_qty": po_qty, "receipt_qty": receipt_qty, "invoice_qty": invoice_qty,
                "tolerance": f"{qty_max_ratio:.1%} (±5% 警告)",
            })
        else:
            dim_results["quantity"] = {"status": "critical", "score": 0.0}
            discrepancies.append({
                "dimension": "数量", "severity": "critical",
                "po_qty": po_qty, "receipt_qty": receipt_qty, "invoice_qty": invoice_qty,
                "tolerance": f"{qty_max_ratio:.1%} (±10% 严重)",
            })

        # ── 2. 金额比对 (权重 30%) ─────────────────────────────
        po_amt = _safe_float(po, "total_amount")
        receipt_amt = _safe_float(receipt, "total_amount")
        invoice_amt = _safe_float(inv, "total_amount", "amount")

        amt_po_receipt = _ratio_diff(po_amt, receipt_amt)
        amt_receipt_inv = _ratio_diff(receipt_amt, invoice_amt)
        amt_max_ratio = max(amt_po_receipt, amt_receipt_inv)
        amt_abs_diff = abs(po_amt - receipt_amt)

        if amt_max_ratio <= 0.01 and amt_abs_diff <= 100:
            dim_results["amount"] = {"status": "ok", "score": 1.0}
        elif amt_max_ratio <= 0.05:
            dim_results["amount"] = {"status": "warning", "score": 0.6}
            discrepancies.append({
                "dimension": "金额", "severity": "warning",
                "po_amount": po_amt, "receipt_amount": receipt_amt, "invoice_amount": invoice_amt,
                "tolerance": f"{amt_max_ratio:.1%} (±1% 或 ¥100 警告)",
            })
        else:
            dim_results["amount"] = {"status": "critical", "score": 0.0}
            discrepancies.append({
                "dimension": "金额", "severity": "critical",
                "po_amount": po_amt, "receipt_amount": receipt_amt, "invoice_amount": invoice_amt,
                "tolerance": f"{amt_max_ratio:.1%} (±5% 严重)",
            })

        # ── 3. 物料比对 (权重 25%) ─────────────────────────────
        po_items = po.get("items", [])
        receipt_items = receipt.get("items", [])
        inv_items = inv.get("items", [])

        po_codes = _extract_item_codes(po_items)
        receipt_codes = _extract_item_codes(receipt_items)
        inv_codes = _extract_item_codes(inv_items)

        if po_codes and receipt_codes and inv_codes and po_codes == receipt_codes == inv_codes:
            dim_results["items"] = {"status": "ok", "score": 1.0}
        else:
            dim_results["items"] = {"status": "critical", "score": 0.0}
            discrepancies.append({
                "dimension": "物料", "severity": "critical",
                "po_items": list(po_codes) if po_codes else [],
                "receipt_items": list(receipt_codes) if receipt_codes else [],
                "invoice_items": list(inv_codes) if inv_codes else [],
                "missing_in_receipt": list(po_codes - receipt_codes) if po_codes and receipt_codes else [],
                "missing_in_invoice": list(receipt_codes - inv_codes) if receipt_codes and inv_codes else [],
            })

        # ── 4. 日期比对 (权重 15%) ─────────────────────────────
        po_date = _safe_str(po, "order_date", "date")
        receipt_date = _safe_str(receipt, "receipt_date", "date")
        invoice_date = _safe_str(inv, "invoice_date", "date")

        date_issues = []
        if po_date and receipt_date and receipt_date < po_date:
            date_issues.append("入库日期早于PO日期")
        if receipt_date and invoice_date and invoice_date < receipt_date:
            date_issues.append("发票日期早于入库日期")

        if not date_issues:
            dim_results["dates"] = {"status": "ok", "score": 1.0}
        else:
            dim_results["dates"] = {"status": "warning", "score": 0.5}
            discrepancies.append({
                "dimension": "日期", "severity": "warning",
                "po_date": po_date, "receipt_date": receipt_date, "invoice_date": invoice_date,
                "issues": date_issues,
            })

        # ── 加权总分 ─────────────────────────────────────────────
        overall_score = sum(
            dim_results[dim]["score"] * weight
            for dim, weight in MATCH_WEIGHTS.items()
        )

        if overall_score >= 0.95:
            match_level, severity = "完全匹配", "OK"
        elif overall_score >= 0.70:
            match_level, severity = "轻微差异", "Warning"
        elif overall_score >= 0.40:
            match_level, severity = "显著差异", "Critical"
        else:
            match_level, severity = "严重差异", "Critical"

        suggested_actions: List[str] = []
        for d in discrepancies:
            if d.get("severity") == "critical":
                suggested_actions.append(f"[严重] {d['dimension']}不匹配，需人工审核")
            elif d.get("severity") == "warning":
                suggested_actions.append(f"[警告] {d['dimension']}偏差超阈值，建议复核")
        if not suggested_actions:
            suggested_actions.append("三方数据一致，可正常流转")

        return {
            "match_result": {
                "overall_score": round(overall_score, 4),
                "match_level": match_level,
                "severity": severity,
                "dimensions": dim_results,
            },
            "discrepancies": discrepancies,
            "suggested_actions": suggested_actions,
            "current_node": "match_compare",
        }
    except Exception as e:
        logger.error(f"三单匹配比对失败: {e}")
        return {"error_code": "GRAPH_MATCH_ERROR", "error_message": str(e)}


# ── 报告生成节点（PDF 输出）──────────────────────────────────────

async def report_generate_node(state: ThreeWayMatchState) -> dict:
    """生成 PDF 差异报告"""
    from backend.utils.pdf_generator import pdf_generator

    match_result = state.get("match_result", {})
    discrepancies = state.get("discrepancies", [])
    suggested_actions = state.get("suggested_actions", [])

    try:
        report_path = pdf_generator.generate(
            match_result=match_result,
            discrepancies=discrepancies,
            suggested_actions=suggested_actions,
            po_info=state.get("purchase_order"),
            receipt_info=state.get("receipt_order"),
            invoice_info=state.get("invoice"),
        )

        severity = match_result.get("severity", "OK")
        match_level = match_result.get("match_level", "未知")
        overall_score = match_result.get("overall_score", 0)
        dim_count = len(match_result.get("dimensions", {}))
        disc_count = len(discrepancies)

        # 生成流式文本摘要
        severity_icon = {"OK": "✅", "Warning": "⚠️", "Critical": "❌"}.get(severity, "")
        summary = (
            f"## 三单匹配结果\n\n"
            f"{severity_icon} **{match_level}**（得分 {overall_score:.1%}）\n\n"
            f"- 比对维度: {dim_count} 项\n"
            f"- 发现差异: {disc_count} 项\n"
            f"- PDF 报告: `{os.path.basename(report_path)}`\n"
        )

        return {
            "formatted_output": summary,
            "stream_output": summary,
            "report_file_path": report_path,
            "current_node": "report_generate",
        }
    except Exception as e:
        logger.error(f"PDF 报告生成失败: {e}")
        return {
            "error_code": "PDF_GENERATE_ERROR",
            "error_message": str(e),
            "formatted_output": f"报告生成失败: {str(e)}",
            "stream_output": f"报告生成失败: {str(e)}",
            "current_node": "report_generate",
        }


# ── 工具函数 ─────────────────────────────────────────────────────

def _safe_float(data: Dict[str, Any], *keys: str) -> float:
    """安全提取数值字段"""
    for key in keys:
        val = data.get(key)
        if val is not None:
            try:
                return float(val)
            except (ValueError, TypeError):
                continue
    return 0.0


def _safe_str(data: Dict[str, Any], *keys: str) -> str:
    """安全提取字符串字段"""
    for key in keys:
        val = data.get(key)
        if val:
            return str(val)
    return ""


def _ratio_diff(a: float, b: float) -> float:
    """计算相对差异率（避免除零）"""
    if a == 0 and b == 0:
        return 0.0
    denominator = (abs(a) + abs(b)) / 2
    if denominator == 0:
        return 0.0
    return abs(a - b) / denominator


def _extract_item_codes(items: list) -> set:
    """从物料列表中提取物料编码集合"""
    if not items:
        return set()
    codes = set()
    for item in items:
        code = item.get("material_code") or item.get("item_name") or item.get("name", "")
        if code:
            codes.add(str(code))
    return codes


three_way_match_graph = create_three_way_match_graph()
