# backend/graph/main/checkpoint_node.py

from loguru import logger

from backend.graph.state import MainGraphState


async def checkpoint_save_node(state: MainGraphState) -> dict:
    """Checkpoint 保存节点"""
    checkpoint_id = state.get("checkpoint_id", "")
    last_node = state.get("last_node", "")

    logger.debug(f"Checkpoint 保存: checkpoint_id={checkpoint_id}, last_node={last_node}")
    return {"last_node": "checkpoint_save"}
