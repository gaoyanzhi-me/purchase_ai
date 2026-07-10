# backend/graph/main/memory_node.py

from loguru import logger

from backend.graph.state import MainGraphState


async def memory_manager_node(state: MainGraphState) -> dict:
    """记忆管理节点"""
    logger.debug(f"记忆管理执行: session_id={state.get('session_id')}")
    return {"last_node": "memory_manager"}
