# backend/ai/llm_client.py

from typing import Optional, AsyncGenerator, Dict, Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from loguru import logger

from backend.prompt.loader import prompt_loader
from backend.settings import settings


class LLMClient:
    """LLM 客户端 — 封装 DeepSeek API（硅基流动 OpenAI Compatible）

    支持：
    - 同步/异步 ChatCompletion
    - Streaming（token 级别流式输出）
    - 自动重试
    """

    def __init__(self):
        self._model: Optional[BaseChatModel] = None

    def _get_model(self, temperature: float = 0.3, max_tokens: int = 4096) -> BaseChatModel:
        """获取或创建 ChatOpenAI 实例"""
        if self._model is None:
            self._model = ChatOpenAI(
                model=settings.llm_default_model,
                api_key=settings.openai_api_key,
                base_url=settings.openai_api_base,
                temperature=temperature,
                max_tokens=max_tokens,
                streaming=False,
            )
        return self._model

    def _create_streaming_model(
        self, temperature: float = 0.3, max_tokens: int = 4096
    ) -> BaseChatModel:
        """创建流式 ChatOpenAI 实例（每次新建，避免状态污染）"""
        return ChatOpenAI(
            model=settings.llm_default_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_api_base,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=True,
        )

    async def chat(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """同步对话（返回完整回复）

        Args:
            messages: OpenAI 格式消息列表 [{"role": "...", "content": "..."}]
            temperature: 温度参数
            max_tokens: 最大 token 数

        Returns:
            LLM 回复文本
        """
        try:
            model = self._get_model(temperature=temperature, max_tokens=max_tokens)
            response = await model.ainvoke(messages)
            content = response.content if hasattr(response, "content") else str(response)
            logger.debug(f"LLM 同步调用完成: {len(content)} 字符")
            return content
        except Exception as e:
            logger.error(f"LLM 同步调用失败: {e}")
            raise

    async def chat_stream(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """流式对话（逐 token 返回）

        Args:
            messages: OpenAI 格式消息列表
            temperature: 温度参数
            max_tokens: 最大 token 数

        Yields:
            每个 token 的文本片段
        """
        try:
            model = self._create_streaming_model(
                temperature=temperature, max_tokens=max_tokens
            )
            async for chunk in model.astream(messages):
                content = chunk.content if hasattr(chunk, "content") else ""
                if content:
                    yield content
        except Exception as e:
            logger.error(f"LLM 流式调用失败: {e}")
            raise

    async def classify_intent(self, user_input: str) -> Dict[str, Any]:
        """意图分类（使用 Prompt 模板 + LLM）

        Args:
            user_input: 用户输入文本

        Returns:
            {"intent": "requirement"|"supplier"|"three_way_match"|"unknown",
             "confidence": float}
        """

        system_prompt = prompt_loader.get("intent_router")
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input},
        ]

        try:
            response = await self.chat(messages, temperature=0.1, max_tokens=200)
            # 优先解析 LLM 返回的 JSON
            intent, confidence = self._parse_intent_json(response)
            if intent:
                return {"intent": intent, "confidence": confidence}

            # JSON 解析失败，回退到字符串匹配
            logger.warning(f"LLM 意图 JSON 解析失败，回退字符串匹配: '{response[:100]}'")
            response_lower = response.strip().lower()

            if "three_way_match" in response_lower or "三单" in response_lower or "threeway" in response_lower:
                return {"intent": "three_way_match", "confidence": 0.9}
            elif "requirement" in response_lower or "需求" in response_lower:
                return {"intent": "requirement", "confidence": 0.9}
            elif "supplier" in response_lower or "供应商" in response_lower:
                return {"intent": "supplier", "confidence": 0.9}
            else:
                logger.warning(f"LLM 意图分类无法解析: '{response}'，回退关键词匹配")
                return self._fallback_intent(user_input)

        except Exception as e:
            logger.error(f"LLM 意图分类失败: {e}，回退关键词匹配")
            return self._fallback_intent(user_input)

    @staticmethod
    def _parse_intent_json(response: str) -> tuple[str, float]:
        """解析 LLM 返回的 JSON 意图结果

        期望格式: {"intent": "requirement", "confidence": 0.95, "reason": "..."}
        Returns: (intent, confidence) 或 ("", 0.0) 解析失败
        """
        import json
        text = response.strip()
        # 去除 markdown 代码块
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()

        try:
            data = json.loads(text)
            intent = data.get("intent", "")
            confidence = float(data.get("confidence", 0.8))
            # 校验 intent 值
            valid_intents = {"requirement", "supplier", "three_way_match", "unknown"}
            if intent in valid_intents:
                return intent, confidence
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
        return "", 0.0

    def _fallback_intent(self, user_input: str) -> Dict[str, Any]:
        """关键词兜底意图匹配"""
        text = user_input.lower()

        # 供应商评估 - 优先匹配
        supplier_keywords = [
            "供应商", "评估", "评测", "打分", "考核", "比较供应商",
            "对比供应商", "供应商能力", "供应商排名", "供应商评分",
            "哪家好", "哪个好", "推荐供应商", "选择供应商",
        ]
        if any(kw in text for kw in supplier_keywords):
            return {"intent": "supplier", "confidence": 0.7}

        # 三单匹配
        if any(kw in text for kw in ["三单", "匹配", "对账", "比对", "合同", "订单", "发票", "对单"]):
            return {"intent": "three_way_match", "confidence": 0.7}

        # 需求分析
        if any(kw in text for kw in ["需求", "采购", "需要", "买", "购买", "购置", "要买", "想要"]):
            return {"intent": "requirement", "confidence": 0.7}

        return {"intent": "unknown", "confidence": 0.0}


# 全局单例
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """获取 LLM 客户端单例"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
