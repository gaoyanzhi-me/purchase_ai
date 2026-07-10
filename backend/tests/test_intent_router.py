# backend/tests/test_intent_router.py

import pytest


class TestIntentRouter:
    """意图路由测试"""

    def test_fallback_intent_match_requirement(self):
        """关键词兜底 — 采购需求"""
        from backend.graph.main.intent_router_node import _fallback_intent_match

        intent, confidence = _fallback_intent_match("我想分析一下采购需求")
        assert intent == "requirement"
        assert confidence > 0

    def test_fallback_intent_match_supplier(self):
        """关键词兜底 — 供应商"""
        from backend.graph.main.intent_router_node import _fallback_intent_match

        intent, confidence = _fallback_intent_match("评估供应商A的资质")
        assert intent == "supplier"
        assert confidence > 0

    def test_fallback_intent_match_threeway(self):
        """关键词兜底 — 三单匹配"""
        from backend.graph.main.intent_router_node import _fallback_intent_match

        intent, confidence = _fallback_intent_match("比对采购订单和发票")
        assert intent == "three_way_match"
        assert confidence > 0

    def test_fallback_intent_match_contract(self):
        """关键词兜底 — 合同（归入 three_way_match）"""
        from backend.graph.main.intent_router_node import _fallback_intent_match

        intent, confidence = _fallback_intent_match("查看合同信息")
        assert intent == "three_way_match"

    def test_fallback_intent_match_unknown(self):
        """关键词兜底 — 未知"""
        from backend.graph.main.intent_router_node import _fallback_intent_match

        intent, confidence = _fallback_intent_match("你好")
        assert intent == "unknown"
        assert confidence == 0.0

    def test_valid_intents(self):
        """测试有效意图集合"""
        from backend.graph.main.intent_router_node import VALID_INTENTS

        assert "requirement" in VALID_INTENTS
        assert "supplier" in VALID_INTENTS
        assert "three_way_match" in VALID_INTENTS
        assert "unknown" in VALID_INTENTS
        assert len(VALID_INTENTS) == 4

    def test_route_intent_requirement(self):
        """测试路由 — 需求"""
        from backend.graph.main.intent_router_node import route_intent

        state = {"intent": "requirement", "error_code": ""}
        result = route_intent(state)
        assert result == "requirement"

    def test_route_intent_error(self):
        """测试路由 — 错误状态"""
        from backend.graph.main.intent_router_node import route_intent

        state = {"intent": "requirement", "error_code": "GRAPH_ERROR"}
        result = route_intent(state)
        assert result == "__error__"

    def test_route_intent_invalid(self):
        """测试路由 — 无效意图"""
        from backend.graph.main.intent_router_node import route_intent

        state = {"intent": "invalid_intent", "error_code": ""}
        result = route_intent(state)
        assert result == "unknown"

    @pytest.mark.asyncio
    async def test_intent_router_node_with_llm(self, mocker):
        """测试 LLM 意图路由节点"""
        from backend.graph.main.intent_router_node import intent_router_node
        from langchain_core.messages import HumanMessage

        # Mock LLM — get_llm_client 在函数内 import，需要 mock 源模块
        mock_client = mocker.AsyncMock()
        mock_client.classify_intent.return_value = {
            "intent": "requirement",
            "confidence": 0.95,
        }
        mocker.patch(
            "backend.ai.llm_client.get_llm_client",
            return_value=mock_client,
        )

        state = {
            "messages": [HumanMessage(content="采购10台服务器")],
            "session_id": "test",
            "user_id": "1",
            "tenant_id": "default",
        }

        result = await intent_router_node(state)
        assert result["intent"] == "requirement"
        assert result["intent_confidence"] == 0.95
        assert result["last_node"] == "intent_router"

    @pytest.mark.asyncio
    async def test_intent_router_node_fallback_on_llm_error(self, mocker):
        """测试 LLM 失败时回退关键词"""
        from backend.graph.main.intent_router_node import intent_router_node
        from langchain_core.messages import HumanMessage

        mock_client = mocker.AsyncMock()
        mock_client.classify_intent.side_effect = Exception("LLM error")
        mocker.patch(
            "backend.ai.llm_client.get_llm_client",
            return_value=mock_client,
        )

        state = {
            "messages": [HumanMessage(content="帮我评估供应商")],
            "session_id": "test",
            "user_id": "1",
            "tenant_id": "default",
        }

        result = await intent_router_node(state)
        assert result["intent"] == "supplier"  # 回退关键词匹配
