# backend/graph/sub/supplier/nodes/reasoning.py

from typing import Dict, Any, List

from loguru import logger

from backend.graph.sub.base_node import BaseNode
from backend.graph.sub.supplier.state import EVALUATION_WEIGHTS


class ReasoningNode(BaseNode):
    """供应商评估推理：六维度加权评分 + 风险识别"""

    name = "reasoning"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        try:
            supplier_list = state.get("supplier_list", [])
            quotation_data = state.get("quotation_data", [])
            delivery_records = state.get("delivery_records", [])
            quality_metrics = state.get("quality_metrics", [])
            qualification_data = state.get("qualification_data", [])
            after_service_records = state.get("after_service_records", [])

            evaluations: List[Dict[str, Any]] = []

            for supplier in supplier_list:
                supplier_id = supplier.get("supplier_id", "unknown")
                supplier_name = supplier.get("supplier_name", supplier.get("name", "未知供应商"))

                scores: Dict[str, float] = {}

                # 1. 价格竞争力 (25%) - 价格越低分数越高，使用反向评分
                quote_entries = [q for q in quotation_data if q.get("supplier_id") == supplier_id]
                if quote_entries:
                    avg_price = quote_entries[0].get("avg_price_competitiveness", 0.0)
                    logger.info(f"供应商 {supplier_name} 平均价格: {avg_price}")
                    # 价格评分：基准100分，每20元扣1分，最低0分
                    scores["price_competitiveness"] = max(0.0, min(100.0, 100.0 - avg_price / 20.0))
                    logger.info(f"供应商 {supplier_name} 价格竞争力评分: {scores['price_competitiveness']}")
                else:
                    scores["price_competitiveness"] = 70.0

                # 2. 交付可靠性 (20%)
                delivery_entries = [d for d in delivery_records if d.get("supplier_id") == supplier_id]
                scores["delivery_reliability"] = max(0.0, min(100.0, delivery_entries[0].get("on_time_rate", 80.0) if delivery_entries else 80.0))

                # 3. 质量合格率 (20%)
                quality_entries = [q for q in quality_metrics if q.get("supplier_id") == supplier_id]
                scores["quality_qualification"] = max(0.0, min(100.0, quality_entries[0].get("qualification_rate", 85.0) if quality_entries else 85.0))

                # 4. 售后服务 (15%)
                after_svc_entries = [a for a in after_service_records if a.get("supplier_id") == supplier_id]
                scores["after_service"] = max(0.0, min(100.0, after_svc_entries[0].get("satisfaction_rate", 80.0) if after_svc_entries else 80.0))

                # 5. 企业资质 (10%)
                qual_entries = [q for q in qualification_data if q.get("supplier_id") == supplier_id]
                if qual_entries:
                    certs = len(qual_entries[0].get("certifications", []))
                    scores["qualifications"] = min(100.0, certs * 20.0 + 60.0)
                else:
                    scores["qualifications"] = 60.0

                # 6. 历史合作 (10%)
                scores["history_cooperation"] = 75.0

                # 加权总分（限制在 0-100 范围）
                overall_score = min(100.0, max(0.0, sum(
                    scores.get(dim, 0) * weight
                    for dim, weight in EVALUATION_WEIGHTS.items()
                )))

                # 风险等级
                if overall_score >= 85:
                    risk_level, recommendation = "低风险", "建议优先合作"
                elif overall_score >= 70:
                    risk_level, recommendation = "中风险", "建议关注并定期评估"
                elif overall_score >= 60:
                    risk_level, recommendation = "较高风险", "建议限制合作规模"
                else:
                    risk_level, recommendation = "高风险", "不建议继续合作"

                dimension_names = {
                    "price_competitiveness": "价格竞争力",
                    "delivery_reliability": "交付可靠性",
                    "quality_qualification": "质量合格率",
                    "after_service": "售后服务",
                    "qualifications": "企业资质",
                    "history_cooperation": "历史合作",
                }

                evaluations.append({
                    "supplier_id": supplier_id,
                    "supplier_name": supplier_name,
                    "total_score": round(overall_score, 1),
                    "risk_level": risk_level,
                    "recommendation": recommendation,
                    "dimensions": [
                        {
                            "name": key, "label": dimension_names.get(key, key),
                            "score": round(scores[key], 1), "max_score": 100,
                            "weight": weight, "comment": "",
                        }
                        for key, weight in EVALUATION_WEIGHTS.items()
                    ],
                    "risks": [
                        {
                            "type": "综合评估",
                            "description": f"供应商 {supplier_name} 综合得分 {overall_score:.1f}",
                            "level": "低风险" if overall_score >= 85 else ("中风险" if overall_score >= 70 else "高风险"),
                            "impact": recommendation,
                        }
                    ],
                })

            # 按总分排序
            evaluations.sort(key=lambda x: x["total_score"], reverse=True)
            for i, ev in enumerate(evaluations):
                ev["rank"] = i + 1

            # 生成流式输出
            output_parts: List[str] = ["## 供应商综合评估", ""]
            for ev in evaluations:
                output_parts.append(f"### {ev['rank']}. {ev['supplier_name']}")
                output_parts.append(f"- **综合得分**: {ev['total_score']:.1f} / 100")
                output_parts.append(f"- **风险等级**: {ev['risk_level']}")
                output_parts.append(f"- **建议**: {ev['recommendation']}")
                output_parts.append("")
                output_parts.append("| 维度 | 权重 | 得分 |")
                output_parts.append("|------|------|------|")
                for dim in ev["dimensions"]:
                    output_parts.append(f"| {dim['label']} | {dim['weight']*100:.0f}% | {dim['score']:.0f} |")
                output_parts.append("")

            output = "\n".join(output_parts)

            return {
                "supplier_evaluations": evaluations,
                "formatted_output": output,
                "stream_output": output,
                "current_node": "reasoning",
            }
        except Exception as e:
            logger.error(f"供应商评估推理失败: {e}")
            return {
                "error_code": "GRAPH_REASONING_ERROR",
                "error_message": str(e),
                "stream_output": f"供应商评估失败: {str(e)}",
                "current_node": "reasoning",
            }
