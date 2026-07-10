# backend/graph/main/error_handler_node.py

from loguru import logger

from backend.graph.state import MainGraphState


async def error_handler_node(state: MainGraphState) -> dict:
    """统一异常处理节点"""
    error_code = state.get("error_code", "")
    error_message = state.get("error_message", "")

    logger.error(f"Graph 异常处理: code={error_code}, message={error_message}")

    if error_code.startswith("400"):
        state["stream_output"] = "会话已过期，请重新登录。"
    elif error_code.startswith("401"):
        state["stream_output"] = "抱歉，我无法理解您的意图。请尝试更明确的描述。"
    elif error_code.startswith("402"):
        state["stream_output"] = "AI 服务暂时不可用，请稍后重试。"
    elif error_code.startswith("403"):
        state["stream_output"] = f"数据服务暂时不可用: {error_message}"
    else:
        state["stream_output"] = f"处理异常: {error_message}"

    return {"last_node": "error_handler"}
