# backend/graph/sub/base_node.py

"""
流程节点基类

定义统一的节点接口规范，提供通用功能：
- 统一的配置访问（self.config）
- 统一的日志输出
- 执行耗时追踪
- 异常处理
"""

import time
from abc import ABC, abstractmethod
from typing import Any, Dict

from loguru import logger

from backend.core.exceptions import GraphException
from backend.settings import Settings, settings


class BaseNode(ABC):
    """
    流程节点基类

    所有节点类都应继承此基类，实现 process 方法。
    基类提供统一的日志、耗时追踪和错误处理。

    属性:
        name: 节点名称，子类应覆盖
        config: 全局配置对象（self.config.openai_api_key / self.config.llm_default_model 等）

    使用示例:
        class MyNode(BaseNode):
            name = "my_node"

            async def process(self, state: dict) -> dict:
                model = self.config.llm_default_model
                return {**state, "result": "done"}

        # 作为 LangGraph 节点使用
        node = MyNode()
        workflow.add_node("my_node", node)
    """

    name: str = "base_node"  # 节点名称，子类应覆盖

    def __init__(self, config: Settings = None):
        """
        初始化节点

        Args:
            config: 配置对象，默认使用全局 settings 单例
        """
        self.config = config or settings

    async def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        节点执行入口

        LangGraph 调用节点时会调用此方法。
        提供统一的日志输出、耗时追踪和异常处理。

        Args:
            state: 图状态字典

        Returns:
            更新后的状态字典

        Raises:
            GraphException: 节点执行失败时抛出
        """
        start_time = time.time()
        try:
            result = await self.process(state)
            elapsed = time.time() - start_time
            logger.info(f"[{self.name}] 完成 — 耗时 {elapsed:.3f}s")
            return result
        except GraphException:
            raise
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"[{self.name}] 执行失败 — 耗时 {elapsed:.3f}s: {e}")
            raise GraphException(
                error_code=5000,
                message=f"节点 {self.name} 执行失败: {e}",
            ) from e

    @abstractmethod
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        节点核心处理逻辑

        子类必须实现此方法。

        Args:
            state: 图状态字典

        Returns:
            更新后的状态字典
        """
        pass
