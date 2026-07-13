# backend/graph/manager/graph_manager.py

import time
from typing import AsyncGenerator, Dict, Any

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END
from loguru import logger

from backend.core.log_config import get_structlog
from backend.core.metrics import graph_requests_total, graph_duration_seconds
from backend.graph.checkpoint.checkpoint_config import create_redis_saver
from backend.graph.state import MainGraphState

slog = get_structlog(__name__)


class GraphManager:
    """LangGraph 多图管理器

    负责 Main Graph 构建、编译和流式调用。
    Sub Graph 通过 add_node 方式注册为子图。

    注意：必须在应用启动后调用 initialize() 初始化，不能在模块加载时初始化，
    否则 AsyncRedisSaver 会绑定到错误的事件循环。
    """

    def __init__(self):
        self.main_graph: StateGraph | None = None

    async def initialize(self):
        """异步初始化，在 FastAPI lifespan 中调用"""
        if self.main_graph is None:
            self.main_graph = self._build_main_graph()
            # 确保 AsyncRedisSaver.setup() 在正确的事件循环中执行
            try:
                saver = self.main_graph.checkpointer
                if hasattr(saver, 'setup'):
                    await saver.setup()
                    logger.info("AsyncRedisSaver.setup() 执行完成")
            except Exception as e:
                logger.warning(f"AsyncRedisSaver.setup() 执行失败（非致命）: {e}")
            logger.info("GraphManager 初始化完成")

    def _build_main_graph(self) -> StateGraph:
        """构建 Main Graph"""
        from backend.graph.main.session_node import session_check_node
        from backend.graph.main.login_node import login_check_node
        from backend.graph.main.intent_router_node import (
            intent_router_node,
            route_intent,
        )
        from backend.graph.main.stream_node import stream_output_node
        from backend.graph.main.checkpoint_node import checkpoint_save_node
        from backend.graph.main.memory_node import memory_manager_node
        from backend.graph.main.error_handler_node import error_handler_node
        from backend.graph.sub.requirement import requirement_graph
        from backend.graph.sub.supplier import supplier_graph
        from backend.graph.sub.three_way_match import three_way_match_graph

        workflow = StateGraph(MainGraphState)

        # Main Graph 核心节点
        workflow.add_node("session_check", session_check_node)
        workflow.add_node("login_check", login_check_node)
        workflow.add_node("intent_router", intent_router_node)
        workflow.add_node("stream_output", stream_output_node)
        workflow.add_node("checkpoint_save", checkpoint_save_node)
        workflow.add_node("memory_manager", memory_manager_node)

        # 错误处理节点（仅用于异常处理，不作为路由目标）
        workflow.add_node("error_handler", error_handler_node)

        # Sub Graph 节点
        workflow.add_node("requirement_graph", requirement_graph)
        workflow.add_node("supplier_graph", supplier_graph)
        workflow.add_node("three_way_match_graph", three_way_match_graph)

        # 定义边
        workflow.add_edge(START, "session_check")
        workflow.add_edge("session_check", "login_check")
        workflow.add_edge("login_check", "intent_router")

        # 条件路由：已知意图 → Sub Graph，未知意图 → stream_output（友好提示）
        workflow.add_conditional_edges(
            "intent_router",
            route_intent,
            {
                "requirement": "requirement_graph",
                "supplier": "supplier_graph",
                "three_way_match": "three_way_match_graph",
                "unknown": "stream_output",
                "__error__": "error_handler",
            },
        )

        # Sub Graph 完成后 → 流式输出 → Checkpoint → Memory → 结束
        workflow.add_edge("requirement_graph", "stream_output")
        workflow.add_edge("supplier_graph", "stream_output")
        workflow.add_edge("three_way_match_graph", "stream_output")
        workflow.add_edge("stream_output", "checkpoint_save")
        workflow.add_edge("checkpoint_save", "memory_manager")
        workflow.add_edge("memory_manager", END)

        # 错误处理节点 → 结束
        workflow.add_edge("error_handler", END)

        saver = create_redis_saver(ttl=3600)
        compiled_graph = workflow.compile(checkpointer=saver)

        logger.info("Main Graph 编译完成")
        return compiled_graph

    async def stream(
        self,
        user_input: str,
        session_id: str,
        user_id: str,
        tenant_id: str = "default",
        business_context: Dict[str, Any] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式调用 Main Graph

        Args:
            user_input: 用户输入文本
            session_id: 会话 ID
            user_id: 用户 ID
            tenant_id: 租户 ID
            business_context: 业务上下文（文件路径、指定意图等）

        Yields:
            LangGraph streaming events (v2 format)
        """
        if self.main_graph is None:
            raise RuntimeError("GraphManager 未初始化，请在应用启动后调用 initialize()")

        if business_context is None:
            business_context = {}

        start = time.time()
        intent = business_context.get("intent", "")
        slog.info("graph_stream_start",
            session_id=session_id,
            user_id=str(user_id),
            tenant_id=tenant_id,
            intent=intent or "auto",
            input_chars=len(user_input),
        )

        initial_state: MainGraphState = {
            "session_id": session_id,
            "user_id": str(user_id),
            "tenant_id": str(tenant_id),
            "messages": [HumanMessage(content=user_input)],
            "intent": "",
            "intent_confidence": 0.0,
            "stream_buffer": [],
            "stream_output": "",
            "checkpoint_ref": "",
            "last_node": "",
            "memory_context": business_context.get("recent_memories", []),
            "error_code": "",
            "error_message": "",
            "business_context": business_context,
            "mcp_results": [],
            "retry_count": 0,
            "max_retries": 3,
            "current_node": "",
            "node_results": {},
        }

        config = {
            "configurable": {
                "thread_id": session_id,
                "checkpoint_ns": f"tenant_{tenant_id}",
            }
        }

        event_count = 0
        async for event in self.main_graph.astream_events(
            initial_state,
            config=config,
            version="v2",
        ):
            event_count += 1
            yield event

        latency_s = time.time() - start
        latency_ms = latency_s * 1000
        slog.info("graph_stream_end",
            session_id=session_id,
            user_id=str(user_id),
            tenant_id=tenant_id,
            intent=intent or "auto",
            event_count=event_count,
            latency_ms=round(latency_ms, 1),
        )
        # Prometheus 指标
        graph_requests_total.labels(status="success").inc()
        graph_duration_seconds.observe(latency_s)


# 全局单例
graph_manager = GraphManager()
