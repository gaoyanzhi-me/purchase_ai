# backend/graph/main/stream_node.py

from langchain_core.messages import HumanMessage
from loguru import logger

from backend.graph.state import MainGraphState


FALLBACK_SYSTEM_PROMPT = """你是一个采购智能AI助手。你的职责是帮助用户进行：
1. 需求分析 - 帮助用户梳理采购需求
2. 供应商评估 - 评估和比较供应商
3. 三单匹配 - 比对采购订单、入库单和发票

当用户的输入不属于以上三类时，你需要：
1. 礼貌地回应用户
2. 简要介绍你能做什么
3. 引导用户提出与采购相关的需求

回复要简洁友好，不超过100字。"""


async def stream_output_node(state: MainGraphState) -> dict:
    """流式输出节点 - 未知意图时调用 LLM 生成兜底回复"""
    output = state.get("stream_output", "")

    # 处理未知意图：调用 LLM 生成友好回复
    if state.get("intent") == "unknown" and not output:
        messages = state.get("messages", [])
        user_input = ""
        if messages:
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    user_input = msg.content
                    break

        try:
            from backend.ai.llm_client import get_llm_client
            llm = get_llm_client()

            # 调用 LLM 生成兜底回复
            llm_messages = [
                {"role": "system", "content": FALLBACK_SYSTEM_PROMPT},
                {"role": "user", "content": user_input},
            ]
            output = await llm.chat(llm_messages)
            logger.info(f"LLM 兜底回复生成成功: {output[:50]}...")
        except Exception as e:
            logger.error(f"LLM 兜底回复生成失败: {e}，使用静态回复")
            output = (
                "您好！我是采购智能AI助手，可以帮您进行：\n"
                "- **需求分析**：梳理采购需求\n"
                "- **供应商评估**：评估和比较供应商\n"
                "- **三单匹配**：比对订单、入库单和发票\n\n"
                "请告诉我您需要什么帮助？"
            )

    if not output:
        output = "处理完成，没有生成输出内容。"
        logger.debug("流式输出为空，使用默认输出")

    logger.debug(f"流式输出完成: length={len(output)}")
    return {"stream_output": output, "last_node": "stream_output"}
