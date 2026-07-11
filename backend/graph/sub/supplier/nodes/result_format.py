# backend/graph/sub/supplier/nodes/result_format.py

from typing import Dict, Any, List

from backend.graph.sub.base_node import BaseNode


def score_to_star(score: float) -> float:
    """将 0-100 分转换为 0-5 星（半星步进）

    转换规则：星星数 = 分数 / 20，四舍五入到最近的 0.5
    示例：100→5.0, 85→4.5, 73→3.5, 60→3.0, 45→2.5
    """
    # 限制分数在 0-100 范围
    score = max(0.0, min(100.0, score))
    star = score / 20.0
    return round(round(star * 2) / 2, 1)


class ResultFormatNode(BaseNode):
    """结果格式化：生成 Markdown 报告 + 结构化数据（前端交互用）"""

    name = "result_format"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        evaluations = state.get("supplier_evaluations", [])

        # ========== Markdown 报告 ==========
        lines: List[str] = ["## 供应商综合评估报告", ""]

        if not evaluations:
            lines.append("未找到符合条件的供应商。")
            output = "\n".join(lines)
            return {
                "stream_output": output,
                "formatted_output": output,
                "current_node": "result_format",
            }

        # 排名总览表
        lines.append("### 评估排名")
        lines.append("")
        lines.append("| 排名 | 供应商 | 总分 | 价格 | 交付 | 质量 | 售后 | 资质 | 合作 | 风险等级 | 建议 |")
        lines.append("|------|--------|------|------|------|------|------|------|------|---------|------|")

        for ev in evaluations:
            dims = {d["name"]: d for d in ev.get("dimensions", [])}
            lines.append(
                f"| {ev.get('rank', '-')} "
                f"| {ev.get('supplier_name', '未知')} "
                f"| {ev.get('total_score', 0):.1f} "
                f"| {dims.get('price_competitiveness', {}).get('score', '-')} "
                f"| {dims.get('delivery_reliability', {}).get('score', '-')} "
                f"| {dims.get('quality_qualification', {}).get('score', '-')} "
                f"| {dims.get('after_service', {}).get('score', '-')} "
                f"| {dims.get('qualifications', {}).get('score', '-')} "
                f"| {dims.get('history_cooperation', {}).get('score', '-')} "
                f"| {ev.get('risk_level', '-')} "
                f"| {ev.get('recommendation', '-')} |"
            )

        lines.append("")

        # 每个供应商详细分析
        for ev in evaluations:
            lines.append(f"### {ev.get('supplier_name', '未知')} — 详细分析")
            lines.append("")
            lines.append(f"- **综合得分**: {ev.get('total_score', 0):.1f} / 100")
            lines.append(f"- **风险等级**: {ev.get('risk_level', '-')}")
            lines.append(f"- **建议**: {ev.get('recommendation', '-')}")
            lines.append("")

            # 六维度明细
            dims = ev.get("dimensions", [])
            if dims:
                lines.append("| 维度 | 权重 | 得分 | 满分 | 说明 |")
                lines.append("|------|------|------|------|------|")
                for d in dims:
                    lines.append(
                        f"| {d.get('label', '')} "
                        f"| {d.get('weight', 0) * 100:.0f}% "
                        f"| {d.get('score', 0):.1f} "
                        f"| {d.get('max_score', 100)} "
                        f"| {d.get('comment', '')} |"
                    )
                lines.append("")

            # 风险项
            risks = ev.get("risks", [])
            if risks:
                lines.append("**风险提示:**")
                for r in risks:
                    level = r.get('level', '')
                    # 兼容旧数据中的英文风险等级
                    level_map = {'low': '低风险', 'medium': '中风险', 'high': '高风险', 'critical': '严重风险', '优质': '优质'}
                    level_cn = level_map.get(level, level)
                    lines.append(f"- [{level_cn}] {r.get('type', '')}: {r.get('description', '')}")
                lines.append("")

        # 综合建议
        top = evaluations[0] if evaluations else None
        if top:
            lines.append("### 综合建议")
            lines.append("")
            lines.append(f"首选推荐: **{top.get('supplier_name', '未知')}**（评分: {top.get('total_score', 0):.1f}）")
            lines.append("")
            lines.append("> 评估基于价格竞争力、交付可靠性、质量合格率、售后服务、企业资质、历史合作六个维度加权计算。")

        output = "\n".join(lines)

        # ========== 结构化数据（前端消费） ==========
        rankings: List[Dict[str, Any]] = []
        structured_evaluations: List[Dict[str, Any]] = []

        for ev in evaluations:
            dims = ev.get("dimensions", [])
            dim_map = {d["name"]: d for d in dims}
            total_score = round(ev.get("total_score", 0), 1)

            rankings.append({
                "supplier_id": ev.get("supplier_id", ""),
                "supplier_name": ev.get("supplier_name", ""),
                "total_score": total_score,
                "total_star": score_to_star(total_score),
                "rank": ev.get("rank", 0),
                "price_score": round(dim_map.get("price_competitiveness", {}).get("score", 0), 1),
                "price_star": score_to_star(dim_map.get("price_competitiveness", {}).get("score", 0)),
                "delivery_score": round(dim_map.get("delivery_reliability", {}).get("score", 0), 1),
                "delivery_star": score_to_star(dim_map.get("delivery_reliability", {}).get("score", 0)),
                "quality_score": round(dim_map.get("quality_qualification", {}).get("score", 0), 1),
                "quality_star": score_to_star(dim_map.get("quality_qualification", {}).get("score", 0)),
            })

            structured_evaluations.append({
                "supplier_id": ev.get("supplier_id", ""),
                "supplier_name": ev.get("supplier_name", ""),
                "total_score": total_score,
                "total_star": score_to_star(total_score),
                "rank": ev.get("rank", 0),
                "risk_level": ev.get("risk_level", ""),
                "dimensions": [
                    {
                        "name": d.get("name", ""),
                        "label": d.get("label", ""),
                        "score": round(d.get("score", 0), 1),
                        "star_rating": score_to_star(d.get("score", 0)),
                        "max_score": d.get("max_score", 100),
                        "weight": d.get("weight", 0),
                        "comment": d.get("comment", ""),
                    }
                    for d in dims
                ],
                "risks": [
                    {
                        "type": r.get("type", ""),
                        "description": r.get("description", ""),
                        "level": r.get("level", "中风险"),
                        "impact": r.get("impact", ""),
                    }
                    for r in ev.get("risks", [])
                ],
                "recommendation": ev.get("recommendation", ""),
            })

        structured_data = {
            "rankings": rankings,
            "evaluations": structured_evaluations,
            "summary": f"共评估 {len(evaluations)} 家供应商，首选推荐 {evaluations[0].get('supplier_name', '未知')}（评分 {evaluations[0].get('total_score', 0):.1f}）" if evaluations else "未找到符合条件的供应商",
        }

        return {
            "stream_output": output,
            "formatted_output": output,
            "structured_data": structured_data,
            "current_node": "result_format",
        }
