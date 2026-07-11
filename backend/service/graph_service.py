# backend/service/graph_service.py

import os
import time
from typing import AsyncGenerator, Dict, Any

from langchain_core.messages import HumanMessage
from loguru import logger

from backend.core.error_codes import ErrorCodes
from backend.graph.manager.graph_manager import graph_manager
from backend.graph.state import MainGraphState


class GraphService:
    """Graph 执行服务 — 管理 LangGraph 生命周期

    职责：
    - 编译和初始化图
    - 构建初始状态
    - 执行流式图调用
    - 转换图事件为标准格式
    """

    def __init__(self):
        self._manager = graph_manager

    async def execute_stream(
        self,
        user_input: str,
        session_id: str,
        user_id: str,
        tenant_id: str = "default",
        business_context: Dict[str, Any] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """执行图的流式调用，并将原始事件转换为结构化事件

        Args:
            user_input: 用户输入文本
            session_id: 会话 ID
            user_id: 用户 ID
            tenant_id: 租户 ID

        Yields:
            结构化事件字典:
            - {"type": "session", "session_id": "...", "status": "active"}
            - {"type": "intent", "intent": "...", "confidence": 0.9}
            - {"type": "token", "content": "..."}
            - {"type": "node_start", "node": "..."}
            - {"type": "node_end", "node": "..."}
            - {"type": "done", "total_tokens": 0, "elapsed_ms": 0}
            - {"type": "error", "code": "...", "message": "..."}
        """
        start_time = time.time()

        # 1. 发送会话创建事件
        yield {
            "type": "session",
            "session_id": session_id,
            "status": "active",
        }

        # 1.5 发送记忆上下文事件（最近对话记忆）
        recent_memories = (business_context or {}).get("recent_memories", [])
        if recent_memories:
            yield {
                "type": "memory_context",
                "memories": recent_memories,
            }

        try:
            # 2. 流式执行图
            total_tokens = 0
            current_node = ""
            intent_sent = False

            async for event in self._manager.stream(
                user_input=user_input,
                session_id=session_id,
                user_id=user_id,
                tenant_id=tenant_id,
                business_context=business_context or {},
            ):
                event_type = event.get("event", "")

                # 节点开始事件
                if event_type == "on_chain_start":
                    node_name = event.get("name", "")
                    if node_name and node_name != "LangGraph":
                        current_node = node_name
                        yield {
                            "type": "node_start",
                            "node": node_name,
                        }

                # 节点结束事件
                elif event_type == "on_chain_end":
                    output = event.get("data", {}).get("output", {})
                    node_name = event.get("name", "")

                    # 从 intent_router 节点提取意图
                    if node_name == "intent_router" and not intent_sent:
                        intent_val = ""
                        confidence_val = 0.0
                        if isinstance(output, dict):
                            intent_val = output.get("intent", "")
                            confidence_val = output.get("intent_confidence", 0.0)
                        yield {
                            "type": "intent",
                            "intent": intent_val,
                            "confidence": confidence_val,
                        }
                        intent_sent = True

                    # 从 Sub Graph 输出提取 stream_output 并逐字符流式输出
                    sub_graph_names = {"requirement_graph", "supplier_graph", "three_way_match_graph"}
                    if node_name in sub_graph_names and isinstance(output, dict):
                        text = output.get("stream_output", "")
                        if text:
                            for char in text:
                                yield {
                                    "type": "token",
                                    "content": char,
                                }
                                total_tokens += 1

                        # 提取结构化数据（前端交互用）
                        structured = output.get("structured_data")
                        if structured:
                            yield {
                                "type": "structured_data",
                                "data": structured,
                            }

                        # 检查是否有 PDF 报告生成
                        report_path = output.get("report_file_path", "")
                        if report_path:
                            yield {
                                "type": "report_file",
                                "file_path": report_path,
                                "file_name": os.path.basename(report_path),
                            }

                    # 从 stream_output 节点提取（未知意图友好提示等，仅在尚未流式输出时）
                    if node_name == "stream_output" and isinstance(output, dict) and total_tokens == 0:
                        text = output.get("stream_output", "")
                        if text:
                            for char in text:
                                yield {
                                    "type": "token",
                                    "content": char,
                                }
                                total_tokens += 1

                    if node_name and node_name != "LangGraph":
                        yield {
                            "type": "node_end",
                            "node": node_name,
                        }

                # LLM token 流式事件
                elif event_type == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk", {})
                    if hasattr(chunk, "content") and chunk.content:
                        content = chunk.content
                        if isinstance(content, str) and content:
                            yield {
                                "type": "token",
                                "content": content,
                            }
                            total_tokens += 1

            # 3. 发送完成事件
            elapsed_ms = int((time.time() - start_time) * 1000)
            yield {
                "type": "done",
                "total_tokens": total_tokens,
                "elapsed_ms": elapsed_ms,
            }

        except Exception as e:
            logger.opt(exception=True).error(
                f"Graph 流式执行失败: type={type(e).__name__}, msg={e!r}"
            )
            elapsed_ms = int((time.time() - start_time) * 1000)
            yield {
                "type": "error",
                "code": "GRAPH_EXECUTION_ERROR",
                "message": str(e),
            }
            yield {
                "type": "done",
                "total_tokens": total_tokens,
                "elapsed_ms": elapsed_ms,
            }

    def build_state(
        self,
        user_input: str,
        session_id: str,
        user_id: str,
        tenant_id: str = "default",
        recent_memories: list = None,
    ) -> MainGraphState:
        """构建初始图状态（用于非流式调用）"""

        return {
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
            "memory_context": recent_memories or [],
            "error_code": "",
            "error_message": "",
            "business_context": {},
            "mcp_results": [],
            "retry_count": 0,
            "max_retries": 3,
            "current_node": "",
            "node_results": {},
        }


# 全局单例
graph_service = GraphService()
