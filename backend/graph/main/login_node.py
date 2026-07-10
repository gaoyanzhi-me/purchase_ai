# backend/graph/main/login_node.py

from loguru import logger

from backend.graph.state import MainGraphState


async def login_check_node(state: MainGraphState) -> dict:
    """登录验证节点"""
    user_id = state.get("user_id", "")
    if not user_id:
        logger.warning("登录验证失败: user_id 为空")
        return {
            "error_code": "1001",
            "error_message": "未登录或 Token 已过期",
        }

    logger.debug(f"登录验证通过: user_id={user_id}")
    return {"last_node": "login_check"}
