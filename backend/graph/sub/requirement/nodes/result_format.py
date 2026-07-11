# backend/graph/sub/requirement/nodes/result_format.py

from typing import Dict, Any, List

from backend.graph.sub.base_node import BaseNode


class ResultFormatNode(BaseNode):
    """结果格式化：生成完整的需求澄清报告

    设计文档 §4.3 — 输出 9 个部分。
    """

    name = "result_format"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        analysis = state.get("requirement_analysis", {})
        questions = state.get("clarification_questions", [])
        history = state.get("purchase_history", [])
        stock_info = state.get("stock_info", [])

        # 按优先级排序问题（设计文档 §4.3）
        priority_order = {"high": 0, "medium": 1, "low": 2}
        sorted_questions = sorted(
            questions,
            key=lambda q: priority_order.get(q.get("priority", "low"), 2),
        )

        lines: List[str] = []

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
                severity_icon = {"high": "🔴 高", "medium": "🟡 中", "low": "🟢 低"}.get(
                    anomaly.get("severity"), "未知"
                )
                lines.append(f"- **[{severity_icon}风险]** {anomaly.get('detail')}")
                lines.append(f"  → 建议: {anomaly.get('suggestion')}")
                lines.append("")

        # 6. 预算评估
        budget_assessment = analysis.get("budget_assessment", {})
        if budget_assessment:
            lines.append("")
            lines.append("## 预算评估")
            lines.append(f"- 预估总金额: ¥{budget_assessment.get('estimated_total', 0):,.2f}")
            lines.append(f"- 可用预算: ¥{budget_assessment.get('budget_available', 0):,.2f}")
            lines.append(f"- 预算是否充足: {'是' if budget_assessment.get('is_sufficient') else '否'}")
            if not budget_assessment.get("is_sufficient"):
                lines.append(f"- 缺口金额: ¥{budget_assessment.get('gap', 0):,.2f}")
            if budget_assessment.get("suggestion"):
                lines.append(f"- {budget_assessment['suggestion']}")

        # 7. 库存参考
        stock_relevance = analysis.get("stock_relevance", {})
        if stock_relevance and stock_info:
            lines.append("")
            lines.append("## 库存参考")
            lines.append(f"- 当前库存: {stock_relevance.get('current_stock', len(stock_info))} 个物料")
            lines.append(f"- 库存是否充足: {'是' if stock_relevance.get('sufficient_for_new_order') else '否'}")
            for item in stock_info[:3]:
                item_name = item.get("material_name", item.get("item_name", "未知"))
                qty = item.get("current_quantity", item.get("current_stock", "N/A"))
                lines.append(f"  - {item_name}: {qty}")

        # 8. 历史采购参考
        if history:
            lines.append("")
            lines.append("## 历史采购参考")
            lines.append("")
            lines.append("| 订单编号 | 物品名称 | 数量 | 单价 | 供应商 | 采购日期 |")
            lines.append("|---------|---------|------|------|--------|---------|")
            for item in history[:5]:
                lines.append(
                    f"| {item.get('order_no', item.get('order_id', ''))} "
                    f"| {item.get('item_name', '')} "
                    f"| {item.get('quantity', '')} "
                    f"| ¥{item.get('unit_price', 0):,.2f} "
                    f"| {item.get('supplier', item.get('supplier_name', ''))} "
                    f"| {item.get('purchase_date', item.get('order_date', ''))} |"
                )

        # 9. 澄清问题
        if sorted_questions:
            lines.append("")
            lines.append("## 需要您确认的信息")
            lines.append("")
            for i, q in enumerate(sorted_questions, 1):
                priority_label = {"high": "重要", "medium": "中等", "low": "参考"}
                priority = priority_label.get(q.get("priority", ""), "")
                lines.append(f"{i}. **[{priority}]** {q.get('question')}")
                if q.get("expected_answer_format"):
                    lines.append(f"   - 期望格式: {q['expected_answer_format']}")

        # 10. 总结
        lines.append("")
        lines.append(f"**总结**: {analysis.get('summary', '')}")

        output = "\n".join(lines)

        return {
            "formatted_output": output,
            "stream_output": output,
            "current_node": "result_format",
        }
