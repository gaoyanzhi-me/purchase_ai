# backend/tests/test_graph.py

import pytest


@pytest.mark.asyncio
async def test_main_graph_creation():
    """测试 Main Graph 创建"""
    from backend.graph.manager.graph_manager import GraphManager

    manager = GraphManager()
    assert manager.main_graph is not None
    assert hasattr(manager, "main_graph")
