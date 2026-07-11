# backend/graph/sub/requirement/nodes/result_format.py

from typing import Dict, Any, List

from backend.graph.sub.base_node import BaseNode


class ResultFormatNode(BaseNode):
    """结果格式化：生成完整的需求澄清报告 + 结构化数据

    设计文档 §4.3 — 输出 9 个部分（Markdown）+ structured_data（JSON）。
    """

    name = "result_format"

    @staticmethod
    def _safe_float(value, default: float = 0.0) -> float:
        """安全取浮点值，None / 非数值类型均返回 default"""
        if value is None:
            return default
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        analysis = state.get("requirement_analysis", {})
        questions = state.get("clarification_questions", [])
        history = state.get("purchase_history", [])
        stock_info = state.get("stock_info", [])
        budget_info = state.get("budget_info", {})

        # 按优先级排序问题（设计文档 §4.3）
        priority_order = {"high": 0, "medium": 1, "low": 2}
        sorted_questions = sorted(
            questions,
            key=lambda q: priority_order.get(q.get("priority", "low"), 2),
        )

        # ========== Markdown 报告 ==========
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
            lines.append(f"- 预估总金额: ¥{self._safe_float(budget_assessment.get('estimated_total')):,.2f}")
            lines.append(f"- 可用预算: ¥{self._safe_float(budget_assessment.get('budget_available')):,.2f}")
            lines.append(f"- 预算是否充足: {'是' if budget_assessment.get('is_sufficient') else '否'}")
            if not budget_assessment.get("is_sufficient"):
                lines.append(f"- 缺口金额: ¥{self._safe_float(budget_assessment.get('gap')):,.2f}")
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

        # ========== 结构化数据（前端消费） ==========
        raw_score = analysis.get("completeness_score", 0)
        completeness_score = int(raw_score * 100) if raw_score <= 1 else int(raw_score)

        structured_missing = []
        for q in sorted_questions:
            structured_missing.append({
                "field": q.get("field", ""),
                "question": q.get("question", ""),
                "level": self._map_priority_to_level(q.get("priority", "low")),
                "answer": "",
            })

        structured_anomalies = []
        for a in anomalies:
            structured_anomalies.append({
                "type": a.get("type", ""),
                "severity": self._map_severity(a.get("severity", "medium")),
                "description": a.get("detail", ""),
                "suggestion": a.get("suggestion", ""),
            })

        structured_data = {
            "category": analysis.get("category", "未知"),
            "is_clear": analysis.get("is_clear", False),
            "completeness_score": completeness_score,
            "identified_fields": found_fields,
            "missing_fields": structured_missing,
            "anomalies": structured_anomalies,
            "budget": self._build_budget(budget_assessment, budget_info),
            "stock": self._build_stock(stock_info),
            "summary": analysis.get("summary", ""),
        }

        return {
            "formatted_output": output,
            "stream_output": output,
            "structured_data": structured_data,
            "current_node": "result_format",
        }

    @staticmethod
    def _map_priority_to_level(priority: str) -> str:
        """将 LLM 输出的 priority 映射为前端使用的 level"""
        return {"high": "required", "medium": "recommended", "low": "optional"}.get(
            priority, "optional"
        )

    @staticmethod
    def _map_severity(severity: str) -> str:
        """将 LLM 输出的 severity 映射为前端使用的 error/warning"""
        return {"high": "error", "medium": "warning", "low": "warning"}.get(
            severity, "warning"
        )

    @staticmethod
    def _build_budget(budget_assessment: Dict[str, Any], budget_info: Dict[str, Any]) -> Dict[str, Any]:
        """构建前端预算数据结构"""
        _safe = ResultFormatNode._safe_float
        budget_available = _safe(budget_assessment.get("budget_available"))
        budget_total = _safe(budget_info.get("total") or budget_info.get("budget_total"))
        budget_used = _safe(budget_info.get("used") or budget_info.get("budget_used"))

        # 如果 budget_info 有总量但 assessment 没有可用额，计算之
        if budget_total and not budget_available:
            budget_available = budget_total - budget_used

        usage_rate = round(budget_used / budget_total * 100, 1) if budget_total else 0

        if budget_total == 0:
            status = "available"  # 无预算信息时默认可用
        elif budget_available <= 0:
            status = "exceeded"
        elif usage_rate > 85:
            status = "insufficient"
        else:
            status = "available"

        return {
            "department": budget_info.get("department", "未知部门"),
            "budget_total": budget_total,
            "budget_used": budget_used,
            "budget_available": budget_available,
            "usage_rate": usage_rate,
            "status": status,
        }

    @staticmethod
    def _build_stock(stock_info: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """构建前端库存数据结构"""
        _safe = ResultFormatNode._safe_float
        result = []
        for item in stock_info[:5]:  # 最多展示 5 条
            current = _safe(item.get("current_quantity") or item.get("current_stock"))
            safety = _safe(item.get("safety_stock") or item.get("min_stock"))

            if safety > 0:
                ratio = current / safety
                if ratio < 0.5:
                    status = "critical"
                elif ratio < 1.0:
                    status = "low"
                else:
                    status = "sufficient"
            else:
                status = "sufficient" if current > 0 else "critical"

            result.append({
                "item_name": item.get("material_name", item.get("item_name", "未知")),
                "current_stock": current,
                "safety_stock": safety,
                "status": status,
            })
        return result
