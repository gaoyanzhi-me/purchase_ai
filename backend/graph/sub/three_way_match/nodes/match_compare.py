# backend/graph/sub/three_way_match/nodes/match_compare.py

from typing import Dict, Any, List

from loguru import logger

from backend.graph.sub.base_node import BaseNode
from backend.graph.sub.three_way_match.state import MATCH_WEIGHTS


class MatchCompareNode(BaseNode):
    """四维比对引擎：数量(30%) / 金额(30%) / 物料(25%) / 日期(15%) 加权评分"""

    name = "match_compare"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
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
            po_codes = _extract_item_codes(po.get("items", []))
            receipt_codes = _extract_item_codes(receipt.get("items", []))
            inv_codes = _extract_item_codes(inv.get("items", []))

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


# ── 工具函数（模块级别，供测试直接导入）─────────────────────────────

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
