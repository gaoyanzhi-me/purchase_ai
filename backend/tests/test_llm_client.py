# backend/tests/test_llm_client.py

import pytest
from unittest.mock import AsyncMock, patch, MagicMock


class TestLLMClient:
    """LLM 客户端测试"""

    def test_singleton(self):
        """测试单例模式"""
        from backend.ai.llm_client import get_llm_client
        client1 = get_llm_client()
        client2 = get_llm_client()
        assert client1 is client2

    def test_fallback_intent_requirement(self):
        """测试兜底意图匹配 — 采购需求"""
        from backend.ai.llm_client import get_llm_client
        client = get_llm_client()
        result = client._fallback_intent("我想了解采购需求")
        assert result["intent"] == "requirement"
        assert result["confidence"] > 0

    def test_fallback_intent_supplier(self):
        """测试兜底意图匹配 — 供应商评估"""
        from backend.ai.llm_client import get_llm_client
        client = get_llm_client()
        result = client._fallback_intent("帮我评估一下供应商A")
        assert result["intent"] == "supplier"
        assert result["confidence"] > 0

    def test_fallback_intent_threeway(self):
        """测试兜底意图匹配 — 三单匹配"""
        from backend.ai.llm_client import get_llm_client
        client = get_llm_client()
        result = client._fallback_intent("帮我比对一下发票和订单")
        assert result["intent"] == "three_way_match"
        assert result["confidence"] > 0

    def test_fallback_intent_unknown(self):
        """测试兜底意图匹配 — 未知意图"""
        from backend.ai.llm_client import get_llm_client
        client = get_llm_client()
        result = client._fallback_intent("今天天气怎么样")
        assert result["intent"] == "unknown"
        assert result["confidence"] == 0.0

    @pytest.mark.asyncio
    async def test_classify_intent_with_llm(self, mocker):
        """测试 LLM 意图分类（Mock LLM）"""
        from backend.ai.llm_client import get_llm_client

        client = get_llm_client()
        # Mock chat 方法
        mocker.patch.object(client, "chat", new_callable=AsyncMock)
        client.chat.return_value = '{"intent": "requirement", "confidence": 0.95}'

        result = await client.classify_intent("我需要采购一批服务器")
        assert result["intent"] == "requirement"
        assert result["confidence"] > 0.8

    @pytest.mark.asyncio
    async def test_classify_intent_fallback_on_error(self, mocker):
        """测试 LLM 失败时回退关键词匹配"""
        from backend.ai.llm_client import get_llm_client

        client = get_llm_client()
        mocker.patch.object(client, "chat", new_callable=AsyncMock)
        client.chat.side_effect = Exception("API error")

        result = await client.classify_intent("帮我评估供应商")
        assert result["intent"] == "supplier"

    @pytest.mark.asyncio
    async def test_chat_basic(self, mocker):
        """测试基本对话"""
        from backend.ai.llm_client import get_llm_client

        client = get_llm_client()
        # Mock _get_model 返回的模型
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.content = "你好，有什么可以帮助你的？"
        mock_model.ainvoke = AsyncMock(return_value=mock_response)

        mocker.patch.object(client, "_get_model", return_value=mock_model)

        messages = [{"role": "user", "content": "你好"}]
        result = await client.chat(messages)
        assert result == "你好，有什么可以帮助你的？"
