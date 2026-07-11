# backend/graph/sub/requirement/nodes/reasoning.py

import json
from typing import Dict, Any, List

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from loguru import logger

from backend.graph.sub.base_node import BaseNode
from backend.prompt.loader import prompt_loader


class ReasoningNode(BaseNode):
    """LLM 推理：分析需求完整性、识别异常、生成澄清问题

    设计文档 §4.2 — 调用 LLM 分析需求，输出结构化 JSON。
    """

    name = "reasoning"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        try:
            user_input = state.get("user_requirement", "")
            purchase_history = state.get("purchase_history", [])
            stock_info = state.get("stock_info", [])
            budget_info = state.get("budget_info", {})

            logger.info(f"需求澄清: LLM 推理 user_input='{user_input[:50]}'")

            # 从 prompt/ 目录加载模板（设计文档 §7.1 / AI Coding Rules: 禁止硬编码 Prompt）
            prompt_template = prompt_loader.get("requirement_reasoning")
            if not prompt_template:
                logger.error("requirement_reasoning 模板不存在，回退到简化分析")
                return self._fallback_reasoning(state)

            # 组装 Prompt
            prompt = prompt_template.format(
                user_requirement=user_input or "（用户未提供需求描述）",
                purchase_history=json.dumps(purchase_history, ensure_ascii=False, indent=2) if purchase_history else "无历史采购记录",
                stock_info=json.dumps(stock_info, ensure_ascii=False, indent=2) if stock_info else "无库存信息",
                budget_info=json.dumps(budget_info, ensure_ascii=False, indent=2) if budget_info else "无预算信息",
            )

            # 调用 LLM（设计文档 §4.2）— 使用 self.config 获取配置
            llm = ChatOpenAI(
                model=self.config.llm_default_model,
                api_key=self.config.openai_api_key,
                base_url=self.config.openai_api_base,
                temperature=0.3,
                max_tokens=4096,
                streaming=False,
            )

            response = await llm.ainvoke([
                SystemMessage(content="你是采购需求澄清专家，严格按 JSON 格式输出分析结果。"),
                HumanMessage(content=prompt),
            ])

            # 解析 JSON 结果
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            analysis = json.loads(content)

            # 提取澄清问题（设计文档 §4.2 输出格式）
            clarification_questions = analysis.get("clarification_questions", [])

            logger.info(
                f"需求分析完成: completeness={analysis.get('completeness_score')}, "
                f"anomalies={len(analysis.get('anomalies', []))}, "
                f"questions={len(clarification_questions)}"
            )

            return {
                "requirement_analysis": analysis,
                "clarification_questions": clarification_questions,
                "stream_output": analysis.get("summary", "需求分析完成"),
                "current_node": "reasoning",
            }

        except json.JSONDecodeError as e:
            logger.error(f"LLM 返回 JSON 解析失败: {e}")
            return self._fallback_reasoning(state)

        except Exception as e:
            logger.error(f"reasoning 节点异常: {e}")
            return self._fallback_reasoning(state)

    def _fallback_reasoning(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """降级策略（设计文档 §9）: LLM 不可用时，返回固定模板 + 通用澄清问题"""
        logger.warning("LLM 不可用，使用降级分析")

        user_input = state.get("user_requirement", "")
        purchase_history = state.get("purchase_history", [])
        stock_info = state.get("stock_info", [])
        budget_info = state.get("budget_info", {})

        identified_fields: List[str] = []
        missing_fields: List[str] = []
        ambiguous_fields: List[str] = []

        if user_input:
            identified_fields.append("需求描述")
        else:
            missing_fields.append("需求描述")

        if purchase_history:
            identified_fields.append("历史采购参考")
        if not stock_info:
            missing_fields.append("库存信息")
        if not budget_info:
            missing_fields.append("预算信息")

        total_fields = max(len(identified_fields) + len(missing_fields), 1)
        completeness_score = round(len(identified_fields) / total_fields, 2)

        clarification_questions: List[Dict[str, Any]] = [
            {
                "id": "Q001", "field": "item_detail",
                "question": "请明确采购物品的具体名称、规格和型号",
                "priority": "high", "expected_answer_format": "物品名称 + 规格型号",
            },
            {
                "id": "Q002", "field": "quantity",
                "question": "您期望的采购数量是多少？",
                "priority": "high", "expected_answer_format": "数字 + 单位",
            },
            {
                "id": "Q003", "field": "budget",
                "question": "是否有指定的预算限制？",
                "priority": "medium", "expected_answer_format": "金额范围",
            },
            {
                "id": "Q004", "field": "delivery_date",
                "question": "期望的交货时间是什么时候？",
                "priority": "medium", "expected_answer_format": "日期 或 时间范围",
            },
        ]

        budget_available = budget_info.get("remaining", 0) if budget_info else 0
        budget_assessment = {
            "estimated_total": 0, "budget_available": budget_available,
            "is_sufficient": True, "gap": 0,
            "suggestion": "数据查询不可用，分析仅供参考" if not budget_info else "",
        }

        analysis = {
            "category": "采购需求",
            "is_clear": completeness_score >= 0.7,
            "completeness_score": completeness_score,
            "fields": {"found": identified_fields, "missing": missing_fields, "ambiguous": ambiguous_fields},
            "anomalies": [],
            "budget_assessment": budget_assessment,
            "stock_relevance": {"current_stock": len(stock_info), "sufficient_for_new_order": False},
            "summary": "数据查询不可用，分析仅供参考。" + (
                "需求基本清晰" if completeness_score >= 0.7 else "需要补充更多信息"
            ),
        }

        return {
            "requirement_analysis": analysis,
            "clarification_questions": clarification_questions,
            "stream_output": analysis["summary"],
            "current_node": "reasoning",
        }
