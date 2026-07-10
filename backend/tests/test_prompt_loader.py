# backend/tests/test_prompt_loader.py

import os
import tempfile

import pytest


class TestPromptLoader:
    """Prompt 模板加载器测试"""

    def test_load_templates(self):
        """测试从 prompt/ 目录加载模板"""
        from backend.prompt.loader import PromptLoader

        # 使用项目实际 prompt 目录
        prompt_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "prompt",
        )
        loader = PromptLoader(prompt_dir=prompt_dir)
        templates = loader.list_templates()
        assert "intent_router" in templates
        assert "requirement_clarify" in templates
        assert "supplier_evaluate" in templates
        assert "three_way_match" in templates

    def test_get_template(self):
        """测试获取原始模板"""
        from backend.prompt.loader import PromptLoader

        prompt_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "prompt",
        )
        loader = PromptLoader(prompt_dir=prompt_dir)
        template = loader.get("intent_router")
        assert len(template) > 0
        assert "采购智能平台" in template

    def test_render_template(self):
        """测试模板渲染"""
        from backend.prompt.loader import PromptLoader

        prompt_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "prompt",
        )
        loader = PromptLoader(prompt_dir=prompt_dir)

        # requirement_clarify 模板使用 {variable} 格式
        result = loader.render(
            "requirement_clarify",
            user_input="采购10台服务器",
            purchase_history="无历史记录",
            inventory="库存不足",
            budget="预算充足",
        )
        assert "采购10台服务器" in result
        assert "无历史记录" in result

    def test_template_not_found(self):
        """测试不存在的模板"""
        from backend.prompt.loader import PromptLoader

        prompt_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "prompt",
        )
        loader = PromptLoader(prompt_dir=prompt_dir)
        result = loader.get("nonexistent")
        assert result == ""

    def test_render_template_not_found(self):
        """测试渲染不存在的模板"""
        from backend.prompt.loader import PromptLoader

        prompt_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "prompt",
        )
        loader = PromptLoader(prompt_dir=prompt_dir)
        result = loader.render("nonexistent", var="test")
        assert result == ""

    def test_empty_prompt_dir(self):
        """测试空目录加载"""
        from backend.prompt.loader import PromptLoader

        with tempfile.TemporaryDirectory() as tmpdir:
            loader = PromptLoader(prompt_dir=tmpdir)
            assert loader.list_templates() == []
