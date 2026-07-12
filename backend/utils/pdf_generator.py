# backend/utils/pdf_generator.py

import os
from datetime import datetime
from typing import Dict, Any, List, Optional

from loguru import logger

from backend.settings import settings


class PDFReportGenerator:
    """三单匹配差异报告 PDF 生成器

    使用 HTML → PDF 方案（weasyprint），支持：
    - 中文渲染
    - 表格（维度评分 + 差异明细）
    - 颜色标记（绿色=正常/橙色=警告/红色=严重）
    """

    HEADER_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  @page { size: A4; margin: 2cm; }
  body { font-family: "Microsoft YaHei", "SimHei", sans-serif; font-size: 14px; color: #333; line-height: 1.8; }
  h1 { font-size: 24px; color: #1a1a2e; border-bottom: 2px solid #1a1a2e; padding-bottom: 10px; margin-bottom: 20px; }
  h2 { font-size: 18px; color: #2d3436; margin-top: 24px; margin-bottom: 12px; }
  .meta { color: #666; font-size: 12px; margin-bottom: 30px; }
  .summary { background: #f8f9fa; padding: 16px; border-radius: 8px; margin-bottom: 20px; }
  .summary .label { font-weight: bold; display: inline-block; width: 100px; }
  .ok { color: #10b981; font-weight: bold; }
  .warning { color: #f59e0b; font-weight: bold; }
  .critical { color: #ef4444; font-weight: bold; }
  table { width: 100%; border-collapse: collapse; margin: 12px 0 20px 0; }
  th { background: #1a1a2e; color: white; padding: 10px 12px; text-align: left; font-size: 13px; }
  td { padding: 10px 12px; border-bottom: 1px solid #e5e7eb; font-size: 13px; }
  tr:nth-child(even) { background: #f9fafb; }
  .badge-ok { background: #d1fae5; color: #065f46; padding: 2px 8px; border-radius: 4px; font-size: 12px; }
  .badge-warning { background: #fef3c7; color: #92400e; padding: 2px 8px; border-radius: 4px; font-size: 12px; }
  .badge-critical { background: #fee2e2; color: #991b1b; padding: 2px 8px; border-radius: 4px; font-size: 12px; }
  .actions { margin-top: 20px; }
  .actions li { margin-bottom: 8px; }
  .footer { margin-top: 40px; border-top: 1px solid #e5e7eb; padding-top: 12px; font-size: 11px; color: #999; text-align: center; }
</style>
</head>
<body>
"""

    FOOTER_HTML = """
<div class="footer">
  <p>此报告由采购智能 AI Agent 平台自动生成 | 生成时间: {gen_time}</p>
</div>
</body>
</html>
"""

    def __init__(self):
        os.makedirs(settings.upload_dir, exist_ok=True)

    def generate(
        self,
        match_result: Dict[str, Any],
        discrepancies: List[Dict[str, Any]],
        suggested_actions: List[str],
        po_info: Optional[Dict[str, Any]] = None,
        receipt_info: Optional[Dict[str, Any]] = None,
        invoice_info: Optional[Dict[str, Any]] = None,
    ) -> str:
        """生成三单匹配差异报告 PDF

        Returns:
            生成的报告文件路径（PDF 或 HTML）
        """
        html = self._build_html(
            match_result, discrepancies, suggested_actions,
            po_info, receipt_info, invoice_info,
        )

        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"three_way_match_report_{timestamp}"
        filepath = os.path.join(settings.upload_dir, filename)

        # 尝试使用 weasyprint 渲染 PDF
        try:
            from weasyprint import HTML as WeasyprintHTML
            pdf_path = filepath + ".pdf"
            WeasyprintHTML(string=html).write_pdf(pdf_path)
            logger.info(f"PDF 报告已生成: {pdf_path}")
            return pdf_path
        except (ImportError, OSError) as e:
            # 回退：保存 HTML
            logger.warning(f"weasyprint 不可用 ({e.__class__.__name__})，保存为 HTML 文件")
            html_path = filepath + ".html"
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html)
            logger.info(f"HTML 报告已保存: {html_path}")
            return html_path

    def _build_html(
        self,
        match_result: Dict[str, Any],
        discrepancies: List[Dict[str, Any]],
        suggested_actions: List[str],
        po_info: Optional[Dict[str, Any]] = None,
        receipt_info: Optional[Dict[str, Any]] = None,
        invoice_info: Optional[Dict[str, Any]] = None,
    ) -> str:
        """构建 HTML 报告"""
        overall_score = match_result.get("overall_score", 0)
        match_level = match_result.get("match_level", "未知")
        severity = match_result.get("severity", "OK")
        dimensions = match_result.get("dimensions", {})

        # 结果等级样式
        if severity == "OK":
            score_class = "ok"
        elif severity == "Warning":
            score_class = "warning"
        else:
            score_class = "critical"

        html_parts = [self.HEADER_HTML]

        # 标题
        html_parts.append("<h1>三单匹配差异报告</h1>")
        html_parts.append(
            f'<div class="meta">报告编号: RPT-{datetime.now().strftime("%Y%m%d%H%M%S")} '
            f'| 生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>'
        )

        # 总体结果
        html_parts.append('<div class="summary">')
        html_parts.append(
            f'<p><span class="label">匹配结果:</span> '
            f'<span class="{score_class}">{match_level}</span></p>'
        )
        html_parts.append(
            f'<p><span class="label">综合得分:</span> {overall_score:.2%}</p>'
        )
        html_parts.append(
            f'<p><span class="label">差异等级:</span> {severity}</p>'
        )
        html_parts.append("</div>")

        # 三方数据概览
        html_parts.append("<h2>三方数据概览</h2>")
        html_parts.append("<table><tr><th>数据来源</th><th>编号</th><th>日期</th><th>总金额</th><th>总数量</th></tr>")

        # po_info 实际是 contract_info
        if po_info:
            html_parts.append(
                f"<tr><td>合同</td>"
                f"<td>{po_info.get('contract_no', '-')}</td>"
                f"<td>{po_info.get('contract_start_date', '-')}</td>"
                f"<td>¥{po_info.get('total_amount', 0):,.2f}</td>"
                f"<td>{po_info.get('total_quantity', 0)}</td></tr>"
            )

        # receipt_info 实际是 po_info
        if receipt_info:
            html_parts.append(
                f"<tr><td>采购订单</td>"
                f"<td>{receipt_info.get('order_no', '-')}</td>"
                f"<td>{receipt_info.get('order_date', '-')}</td>"
                f"<td>¥{receipt_info.get('total_amount', 0):,.2f}</td>"
                f"<td>{receipt_info.get('total_quantity', 0)}</td></tr>"
            )

        if invoice_info:
            html_parts.append(
                f"<tr><td>发票</td>"
                f"<td>{invoice_info.get('invoice_no', '-')}</td>"
                f"<td>{invoice_info.get('invoice_date', '-')}</td>"
                f"<td>¥{invoice_info.get('total_amount', 0):,.2f}</td>"
                f"<td>{invoice_info.get('total_quantity', 0)}</td></tr>"
            )

        html_parts.append("</table>")

        # 各维度评分
        dim_names = {
            "price": "价格匹配",
            "quantity": "数量匹配",
            "items": "物料匹配",
            "dates": "日期匹配",
        }
        weights = {"price": 0.35, "quantity": 0.25, "items": 0.25, "dates": 0.15}

        html_parts.append("<h2>各维度评分</h2>")
        html_parts.append(
            "<table><tr><th>维度</th><th>权重</th><th>得分</th><th>状态</th></tr>"
        )

        for dim_key, weight in weights.items():
            name = dim_names.get(dim_key, dim_key)
            dim_data = dimensions.get(dim_key, {})
            score = dim_data.get("score", 0)
            status = dim_data.get("status", "unknown")

            if status == "ok":
                badge = '<span class="badge-ok">正常</span>'
            elif status == "warning":
                badge = '<span class="badge-warning">警告</span>'
            else:
                badge = '<span class="badge-critical">异常</span>'

            html_parts.append(
                f"<tr><td>{name}</td><td>{weight:.0%}</td>"
                f"<td>{score:.0%}</td><td>{badge}</td></tr>"
            )

        html_parts.append("</table>")

        # 差异明细
        if discrepancies:
            html_parts.append("<h2>差异明细</h2>")
            html_parts.append(
                "<table><tr><th>#</th><th>维度</th><th>严重程度</th><th>详情</th></tr>"
            )
            for i, d in enumerate(discrepancies, 1):
                sev = d.get("severity", "")
                if sev == "critical":
                    sev_badge = '<span class="badge-critical">严重</span>'
                elif sev == "warning":
                    sev_badge = '<span class="badge-warning">警告</span>'
                else:
                    sev_badge = '<span class="badge-ok">提示</span>'

                # 提取关键差异数据
                details = d.get("tolerance", "")
                if not details:
                    # 取前两个非 dimension/severity 的字段
                    detail_parts = [
                        f"{k}: {v}"
                        for k, v in d.items()
                        if k not in ("dimension", "severity")
                    ][:2]
                    details = "; ".join(str(p) for p in detail_parts)

                html_parts.append(
                    f"<tr><td>{i}</td><td>{d.get('dimension', '')}</td>"
                    f"<td>{sev_badge}</td><td>{details}</td></tr>"
                )
            html_parts.append("</table>")

        # 建议操作
        if suggested_actions:
            html_parts.append("<h2>建议操作</h2>")
            html_parts.append('<ol class="actions">')
            for action in suggested_actions:
                html_parts.append(f"<li>{action}</li>")
            html_parts.append("</ol>")

        # Footer
        html_parts.append(
            self.FOOTER_HTML.format(
                gen_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )

        return "\n".join(html_parts)


# 全局单例
pdf_generator = PDFReportGenerator()
