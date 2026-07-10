# backend/tests/test_graph_service.py

import pytest


class TestGraphService:
    """GraphService 测试"""

    def test_build_state(self):
        """测试构建初始状态"""
        from backend.service.graph_service import graph_service

        state = graph_service.build_state(
            user_input="测试消息",
            session_id="test_session",
            user_id="1",
            tenant_id="default",
        )

        assert state["session_id"] == "test_session"
        assert state["user_id"] == "1"
        assert state["tenant_id"] == "default"
        assert len(state["messages"]) == 1
        assert state["messages"][0].content == "测试消息"
        assert state["intent"] == ""
        assert state["error_code"] == ""

    def test_build_state_defaults(self):
        """测试构建状态默认值"""
        from backend.service.graph_service import graph_service

        state = graph_service.build_state(
            user_input="你好",
            session_id="s1",
            user_id="2",
        )

        assert state["tenant_id"] == "default"
        assert state["retry_count"] == 0
        assert state["max_retries"] == 3
        assert state["mcp_results"] == []
        assert state["business_context"] == {}


class TestChatService:
    """ChatService 测试"""

    def test_create_session_id(self):
        """测试创建会话 ID"""
        from backend.service.chat_service import chat_service

        sid1 = chat_service.create_session_id()
        sid2 = chat_service.create_session_id()

        assert sid1.startswith("sess_")
        assert len(sid1) == 21  # sess_ + 16 hex chars
        assert sid1 != sid2

    def test_extract_keywords(self):
        """测试关键词提取"""
        from backend.service.chat_service import chat_service

        keywords = chat_service._extract_keywords("我需要采购一批办公用品，请评估供应商")
        assert "采购" in keywords
        assert "供应商" in keywords
        assert "评估" in keywords

    def test_extract_keywords_empty(self):
        """测试空关键词提取"""
        from backend.service.chat_service import chat_service

        keywords = chat_service._extract_keywords("你好")
        assert keywords == []

    @pytest.mark.asyncio
    async def test_stream_chat_empty_message(self):
        """测试空消息校验"""
        from backend.service.chat_service import chat_service
        from backend.core.exceptions import ValidationException

        with pytest.raises(ValidationException):
            async for _ in chat_service.stream_chat(
                message="  ",
                user_id="1",
            ):
                pass

    @pytest.mark.asyncio
    async def test_stream_chat_too_long(self):
        """测试超长消息校验"""
        from backend.service.chat_service import chat_service
        from backend.core.exceptions import ValidationException

        long_msg = "a" * 10001
        with pytest.raises(ValidationException):
            async for _ in chat_service.stream_chat(
                message=long_msg,
                user_id="1",
            ):
                pass

    @pytest.mark.asyncio
    async def test_stream_chat_normal_flow(self, mocker):
        """测试正常对话流程"""
        from backend.service.chat_service import chat_service
        from backend.service.graph_service import graph_service

        async def mock_execute(user_input, session_id, user_id, tenant_id="default", business_context=None):
            yield {"type": "session", "session_id": session_id, "status": "active"}
            yield {"type": "intent", "intent": "requirement", "confidence": 0.9}
            yield {"type": "token", "content": "您的需求"}
            yield {"type": "done", "total_tokens": 4, "elapsed_ms": 100}

        mocker.patch.object(graph_service, "execute_stream", side_effect=mock_execute)
        mocker.patch.object(chat_service, "_save_memory", new_callable=mocker.AsyncMock)

        events = []
        async for event in chat_service.stream_chat(
            message="采购10台服务器",
            user_id="1",
        ):
            events.append(event)

        assert len(events) >= 4
        assert events[0]["type"] == "session"
        assert events[1]["type"] == "intent"
        assert events[1]["intent"] == "requirement"
        assert events[3]["type"] == "done"
