# backend/graph/sub/three_way_match/nodes/report_generate.py

import os
from typing import Dict, Any

from loguru import logger

from backend.graph.sub.base_node import BaseNode


class ReportGenerateNode(BaseNode):
    """生成 PDF 差异报告"""

    name = "report_generate"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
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
