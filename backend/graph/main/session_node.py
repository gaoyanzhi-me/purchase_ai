# backend/graph/main/session_node.py

from loguru import logger

from backend.graph.state import MainGraphState


async def session_check_node(state: MainGraphState) -> dict:
    """Session 校验节点"""
    session_id = state.get("session_id", "")
    if not session_id:
        logger.warning("Session 校验失败: session_id 为空")
        return {
            "error_code": "4002",
            "error_message": "无效的会话 ID",
        }

    logger.debug(f"Session 校验通过: session_id={session_id}")
    return {"last_node": "session_check"}
