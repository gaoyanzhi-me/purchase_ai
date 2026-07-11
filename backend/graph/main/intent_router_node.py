# backend/graph/main/intent_router_node.py

from typing import Literal

from langchain_core.messages import HumanMessage
from loguru import logger

from backend.graph.state import MainGraphState

VALID_INTENTS = {"requirement", "supplier", "three_way_match", "unknown"}


async def intent_router_node(state: MainGraphState) -> dict:
    """意图路由节点 — 三级识别：前端直通 → 文件信号 → LLM + 关键词兜底"""
    user_input = ""
    messages = state.get("messages", [])
    if messages:
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                user_input = msg.content
                break

    business_ctx = state.get("business_context", {})
    logger.info(f"意图识别: user_input='{user_input[:80]}...'")

    # ── 第1级：前端显式指定（菜单直通） ──────────────────────
    explicit_intent = business_ctx.get("intent", "")
    if explicit_intent and explicit_intent in VALID_INTENTS and explicit_intent != "unknown":
        logger.info(f"前端显式意图: {explicit_intent}，跳过 LLM 识别")
        return {
            "intent": explicit_intent,
            "intent_confidence": 1.0,
            "last_node": "intent_router",
        }

    # ── 第2级：文件信号（上传了三单相关文件） ─────────────────
    file_intent, file_confidence = _detect_intent_from_files(business_ctx)
    if file_intent:
        logger.info(f"文件信号意图: {file_intent}, confidence={file_confidence}")
        return {
            "intent": file_intent,
            "intent_confidence": file_confidence,
            "last_node": "intent_router",
        }

    # ── 第3级：LLM 文本分析 + 关键词兜底 ─────────────────────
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


def _detect_intent_from_files(business_ctx: dict) -> tuple[str, float]:
    """根据上传文件类型推断意图

    三单匹配需要：采购订单(PO) + 入库单(Receipt) + 发票(Invoice)
    命中 ≥2 个文件类型 → 高置信度 three_way_match
    命中 1 个           → 低置信度 three_way_match（需结合文本）
    """
    has_po = business_ctx.get("has_po", False)
    has_receipt = business_ctx.get("has_receipt", False)
    has_invoice = business_ctx.get("has_invoice", False)

    hit_count = sum([has_po, has_receipt, has_invoice])

    if hit_count >= 2:
        return "three_way_match", 0.9
    if hit_count == 1:
        return "three_way_match", 0.6

    return "", 0.0


def _fallback_intent_match(user_input: str) -> tuple[str, float]:
    """关键词兜底意图匹配（LLM 不可用时）"""
    text = user_input.lower()

    # 供应商评估 - 优先匹配（因为"评估"可能同时出现在需求分析中）
    supplier_keywords = [
        "供应商", "评估", "评测", "打分", "考核", "比较供应商",
        "对比供应商", "供应商能力", "供应商排名", "供应商评分",
        "哪家好", "哪个好", "推荐供应商", "选择供应商",
    ]
    if any(kw in text for kw in supplier_keywords):
        return "supplier", 0.7

    # 三单匹配
    if any(kw in text for kw in ["三单", "匹配", "对账", "比对", "合同", "订单", "发票", "对单"]):
        return "three_way_match", 0.7

    # 需求分析
    if any(kw in text for kw in ["需求", "采购", "需要", "买", "购买", "购置", "要买", "想要"]):
        return "requirement", 0.7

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
