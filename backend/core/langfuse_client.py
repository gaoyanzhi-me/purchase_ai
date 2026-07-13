# backend/core/langfuse_client.py
"""
Langfuse 客户端初始化

提供：
- Langfuse 实例（单例）
- CallbackHandler（用于 LangChain/LangGraph 集成）
- 模型定价注册

使用方式：
    from backend.core.langfuse_client import get_langfuse_handler, langfuse_client

    # 注入 LangChain callback
    handler = get_langfuse_handler()
    if handler:
        response = await llm.ainvoke(messages, config={"callbacks": [handler]})

    # 使用 @observe 装饰器
    from langfuse.decorators import observe

    @observe(as_type="generation")
    def my_vlm_call(...):
        ...
"""

from loguru import logger

from backend.settings import settings


def _create_langfuse():
    """创建 Langfuse 实例（延迟导入，避免未启用时加载依赖）"""
    if not settings.langfuse_enabled:
        return None

    if not settings.langfuse_public_key or not settings.langfuse_secret_key:
        logger.warning("Langfuse 已启用但未配置 public_key/secret_key，跳过初始化")
        return None

    try:
        from langfuse import Langfuse

        client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
            tracing_enabled=settings.langfuse_tracing_enabled,
            debug=settings.langfuse_debug,
        )

        # 注册自定义模型定价
        _register_model_pricing(client)

        logger.info(f"Langfuse 初始化成功: host={settings.langfuse_host}")
        return client

    except Exception as e:
        logger.warning(f"Langfuse 初始化失败（降级运行，不影响业务）: {e}")
        return None


def _register_model_pricing(client):
    """注册项目使用的模型定价

    MiMo 平台定价（人民币）：
    - mimo-v2.5-pro: 输入 ¥3/百万tokens（缓存命中 ¥0.025），输出 ¥6/百万tokens
    - mimo-v2.5:     输入 ¥1/百万tokens（缓存命中 ¥0.02），输出 ¥2/百万tokens

    Langfuse 使用 input_price/output_price 字段，按缓存未命中价格计算。
    """
    try:
        # mimo-v2.5-pro — 文本对话/意图识别
        client.create_model_definition(
            model_name="mimo-v2.5-pro",
            match_pattern=r"(?i)mimo[-_]?v2\.5[-_]?pro",
            input_price=3.0,       # 元/百万 tokens（缓存未命中）
            output_price=6.0,      # 元/百万 tokens
            tokenizer="openai",    # 使用 OpenAI tokenizer 估算
        )

        # mimo-v2.5 — 视觉模型
        client.create_model_definition(
            model_name="mimo-v2.5",
            match_pattern=r"(?i)mimo[-_]?v2\.5(?![-_]?pro)",
            input_price=1.0,       # 元/百万 tokens（缓存未命中）
            output_price=2.0,      # 元/百万 tokens
            tokenizer="openai",
        )

        logger.debug("Langfuse 模型定价注册完成: mimo-v2.5-pro, mimo-v2.5")

    except Exception as e:
        # 模型定价注册失败不影响业务
        logger.debug(f"Langfuse 模型定价注册跳过: {e}")


# ── 全局单例 ──────────────────────────────────────────────

_langfuse_client = None
_initialized = False


def get_langfuse():
    """获取 Langfuse 实例（单例）

    Returns:
        Langfuse 实例，未启用时返回 None
    """
    global _langfuse_client, _initialized
    if not _initialized:
        _langfuse_client = _create_langfuse()
        _initialized = True
    return _langfuse_client


def get_langfuse_handler():
    """获取 LangChain CallbackHandler

    Returns:
        CallbackHandler 实例，未启用时返回 None
        可直接注入: config={"callbacks": [handler]}
    """
    client = get_langfuse()
    if client is None:
        return None

    try:
        try:
            from langfuse.langchain import CallbackHandler
        except ImportError:
            from langfuse.callback import CallbackHandler
        return CallbackHandler()
    except Exception as e:
        logger.debug(f"Langfuse CallbackHandler 创建失败: {e}")
        return None


def langfuse_observe(*args, **kwargs):
    """Langfuse @observe 装饰器的安全包装

    未启用时返回一个透传装饰器，不修改原函数行为。

    使用方式：
        @langfuse_observe(as_type="generation")
        def my_function(...):
            ...
    """
    client = get_langfuse()
    if client is None:
        # 未启用，返回透传装饰器
        def noop_decorator(func):
            return func
        return noop_decorator

    try:
        try:
            from langfuse.decorators import observe
        except ImportError:
            from langfuse import observe
        return observe(*args, **kwargs)
    except (ImportError, AttributeError):
        logger.debug("langfuse.observe 不可用，跳过装饰器")
        def noop_decorator(func):
            return func
        return noop_decorator
