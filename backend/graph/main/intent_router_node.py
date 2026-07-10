# backend/graph/main/intent_router_node.py

from typing import Literal
from backend.graph.state import MainGraphState
from loguru import logger

VALID_INTENTS = {"requirement", "supplier", "three_way_match", "unknown"}


async def intent_router_node(state: MainGraphState) -> dict:
    """意图路由节点 — LLM + Prompt 模板识别用户意图"""
    user_input = ""
    messages = state.get("messages", [])
    if messages:
        from langchain_core.messages import HumanMessage
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                user_input = msg.content
                break

    logger.info(f"意图识别: user_input='{user_input[:80]}...'")

    # 使用 LLM + Prompt 模板进行意图分类
    try:
        from backend.ai.llm_client import get_llm_client
        llm = get_llm_client()
        result = await llm.classify_intent(user_input)
        intent = result["intent"]
        confidence = result["confidence"]
        logger.info(f"LLM 意图识别结果: intent={intent}, confidence={confidence}")
    except Exception as e:
        logger.error(f"LLM 意图识别异常: {e}，回退关键词匹配")
        intent, confidence = _fallback_intent_match(user_input)

    return {
        "intent": intent,
        "intent_confidence": confidence,
        "last_node": "intent_router",
    }


def _fallback_intent_match(user_input: str) -> tuple[str, float]:
    """关键词兜底意图匹配（LLM 不可用时）"""
    text = user_input.lower()

    if any(kw in text for kw in ["需求", "采购需求", "需要什么", "买什么", "采购什么"]):
        return "requirement", 0.7

    if any(kw in text for kw in ["供应商", "评估供应商", "供应商评分", "供应商排名"]):
        return "supplier", 0.7

    # 「合同」关键词归入 three_way_match：Phase 05 已将 Contract Graph 合并入 ThreeWayMatch
    if any(kw in text for kw in ["三单", "匹配", "对账", "比对", "合同", "订单", "发票", "对单"]):
        return "three_way_match", 0.7

    return "unknown", 0.0


def route_intent(state: MainGraphState) -> Literal["requirement", "supplier", "three_way_match", "unknown", "__error__"]:
    """条件路由"""
    error_code = state.get("error_code", "")
    if error_code:
        logger.warning(f"Graph 存在错误: {error_code}，路由到 error_handler")
        return "__error__"

    intent = state.get("intent", "unknown")
    if intent not in VALID_INTENTS or intent == "unknown":
        logger.info(f"未知意图: {intent}，路由到 stream_output 给出友好提示")
        return "unknown"
    logger.info(f"意图路由: {intent}")
    return intent  # type: ignore[return-value]
