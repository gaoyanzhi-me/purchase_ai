# backend/graph/main/stream_node.py

from langchain_core.messages import HumanMessage
from loguru import logger

from backend.graph.state import MainGraphState


async def stream_output_node(state: MainGraphState) -> dict:
    """流式输出节点"""
    output = state.get("stream_output", "")

    # 处理未知意图：给出友好提示
    if state.get("intent") == "unknown" and not output:
        messages = state.get("messages", [])
        user_input = ""
        if messages:
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    user_input = msg.content
                    break
        output = (
            f"您好！我已收到您的消息，但暂时无法识别具体意图。\n\n"
            f"您可以使用以下功能：\n"
            f"- **采购需求澄清**：描述您需要采购的物品\n"
            f"- **供应商评估**：评估或比较供应商\n"
            f"- **三单匹配**：比对采购订单、入库单和发票\n\n"
            f"请输入更明确的需求。"
        )
        logger.info(f"未知意图友好提示: {user_input[:50]}")

    if not output:
        output = "处理完成，没有生成输出内容。"
        logger.debug("流式输出为空，使用默认输出")

    logger.debug(f"流式输出完成: length={len(output)}")
    return {"stream_output": output, "last_node": "stream_output"}
