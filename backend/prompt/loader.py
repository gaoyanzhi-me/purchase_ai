# backend/prompt/loader.py

import os
from typing import Dict, Optional

from loguru import logger


class PromptLoader:
    """Prompt 模板加载器

    从 prompt/ 目录加载 .txt 模板文件，使用 Python str.format() 做变量替换。
    模板文件使用 {variable} 语法。
    """

    def __init__(self, prompt_dir: Optional[str] = None):
        if prompt_dir is None:
            # 默认路径：backend/prompt/
            prompt_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)))
        self._prompt_dir = prompt_dir
        self._cache: Dict[str, str] = {}
        self._load_all()

    def _load_all(self) -> None:
        """加载 prompt/ 目录下所有 .txt 文件"""
        if not os.path.isdir(self._prompt_dir):
            logger.warning(f"Prompt 目录不存在: {self._prompt_dir}")
            return

        for filename in os.listdir(self._prompt_dir):
            if filename.endswith(".txt"):
                name = filename[:-4]  # 去掉 .txt
                filepath = os.path.join(self._prompt_dir, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        content = f.read()
                    self._cache[name] = content
                    logger.debug(f"Prompt 模板加载: {name} ({len(content)} 字符)")
                except Exception as e:
                    logger.error(f"Prompt 模板加载失败: {filepath}, {e}")

    def get(self, name: str) -> str:
        """获取原始模板（未渲染）

        Args:
            name: 模板名称（不含 .txt 后缀）

        Returns:
            原始模板字符串
        """
        template = self._cache.get(name)
        if template is None:
            logger.warning(f"Prompt 模板不存在: {name}")
            return ""
        return template

    def render(self, name: str, **kwargs) -> str:
        """渲染 Prompt 模板

        Args:
            name: 模板名称（不含 .txt 后缀）
            **kwargs: 模板变量

        Returns:
            渲染后的字符串
        """
        template = self._cache.get(name)
        if template is None:
            logger.warning(f"Prompt 模板不存在: {name}")
            return ""
        try:
            return template.format(**kwargs)
        except KeyError as e:
            logger.warning(f"Prompt 渲染缺少变量: {name}, 缺少 {e}")
            return template
        except Exception as e:
            logger.error(f"Prompt 渲染失败: {name}, {e}")
            return ""

    def list_templates(self) -> list:
        """列出所有已加载的模板名称"""
        return list(self._cache.keys())


# 全局单例
prompt_loader = PromptLoader()
