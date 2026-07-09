# 02 Prompt 工程规范

> **文档版本:** v1.0
>
> **所属阶段:** Phase 08 — Development Specification
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 01 全部文档 / Phase 03 全部文档（LangGraph）
>
> **冻结原则:** 本文档定义的 Prompt 目录、模板引擎、变量命名规则为最终版本，所有 Prompt 严格遵循。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁将 Prompt 写死在 Python 代码中。
严禁在 Prompt 模板中使用 Python f-string。
严禁修改 Prompt 目录结构（prompt/）。
严禁修改 Prompt 模板引擎（Jinja2）。
严禁修改 Prompt 文件命名规范。
严禁在 Prompt 中硬编码敏感信息（API Key / Token）。
所有 Prompt 必须经过 format 校验通过才能调用 LLM。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台中 Prompt 的全生命周期管理规范，包括：

- Prompt 目录结构与文件组织
- Prompt 模板引擎规范
- 变量命名与插值规则
- Prompt 版本管理策略
- System / User / Assistant 消息格式规范
- Prompt 测试与校验
- Prompt 质量检查清单

AI 依据本文档可生成所有 Prompt 模板文件和加载代码。

---

## 2. Prompt 目录结构

```text
backend/
├── prompt/
│   ├── __init__.py                        # Prompt 加载器
│   ├── loader.py                          # Jinja2 模板引擎封装
│   │
│   ├── main_graph/                        # Main Graph 的 Prompt
│   │   ├── intent_router_system.j2        # 意图路由 System Prompt
│   │   └── intent_router_user.j2          # 意图路由 User Prompt
│   │
│   ├── requirement_graph/                 # Requirement Sub Graph 的 Prompt
│   │   ├── context_analysis_system.j2     # 上下文分析 System Prompt
│   │   ├── requirement_clarify_system.j2  # 需求澄清 System Prompt
│   │   ├── requirement_clarify_user.j2    # 需求澄清 User Prompt
│   │   ├── result_summary_system.j2       # 结果汇总 System Prompt
│   │   └── result_summary_user.j2         # 结果汇总 User Prompt
│   │
│   ├── supplier_graph/                    # Supplier Sub Graph 的 Prompt
│   │   ├── supplier_search_system.j2      # 供应商搜索 System Prompt
│   │   ├── supplier_evaluate_system.j2    # 供应商评估 System Prompt
│   │   ├── supplier_evaluate_user.j2      # 供应商评估 User Prompt
│   │   ├── supplier_compare_system.j2     # 供应商对比 System Prompt
│   │   └── supplier_compare_user.j2       # 供应商对比 User Prompt
│   │
│   ├── three_way_match_graph/             # ThreeWayMatch Sub Graph 的 Prompt
│   │   ├── document_parse_system.j2       # 文档解析 System Prompt
│   │   ├── field_extract_system.j2        # 字段提取 System Prompt
│   │   ├── field_extract_user.j2          # 字段提取 User Prompt
│   │   ├── match_compare_system.j2        # 匹配比对 System Prompt
│   │   ├── match_compare_user.j2          # 匹配比对 User Prompt
│   │   ├── discrepancy_report_system.j2   # 差异报告 System Prompt
│   │   └── discrepancy_report_user.j2     # 差异报告 User Prompt
│   │
│   └── common/                            # 通用 Prompt 片段
│       ├── persona.j2                     # 角色人设（可被 include 引用）
│       ├── format_instruction.j2          # 输出格式指令
│       └── safety_guard.j2               # 安全护栏
```

---

## 3. Prompt 模板引擎

### 3.1 为什么使用 Jinja2

| 对比项 | Python f-string | Jinja2 |
|--------|----------------|--------|
| 写死在代码中 | 是 | 否 |
| 外部文件管理 | 不支持 | 支持 |
| 条件逻辑 | 受限 | 完整支持（if/for/filter） |
| 模板继承 | 不支持 | 支持（include/extend/macro） |
| 自动转义 | 不支持 | 支持 |
| 版本管理 | 困难 | 文件变更即版本 |

### 3.2 Prompt Loader 实现

```python
# backend/prompt/loader.py

from pathlib import Path
from typing import Any, Dict, Optional
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from loguru import logger


class PromptLoader:
    """Jinja2 Prompt 加载器（单例）"""

    _instance: Optional["PromptLoader"] = None

    def __new__(cls) -> "PromptLoader":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        prompt_dir = Path(__file__).parent
        self.env = Environment(
            loader=FileSystemLoader(str(prompt_dir)),
            undefined=StrictUndefined,   # 未定义变量直接报错
            autoescape=True,             # 自动 HTML 转义
            trim_blocks=True,            # 去除块级标签后的换行
            lstrip_blocks=True,          # 去除块级标签前的空格
        )

        # 注册自定义 Filter
        self.env.filters["to_json"] = lambda x: str(x)
        self.env.filters["format_currency"] = lambda x: f"¥{x:,.2f}"

    def render(
        self,
        template_path: str,
        **variables: Any,
    ) -> str:
        """
        加载并渲染 Prompt 模板。

        Args:
            template_path: 模板相对路径，如 "requirement_graph/requirement_clarify_system.j2"
            **variables: 模板变量

        Returns:
            渲染后的 Prompt 字符串

        Raises:
            TemplateNotFound: 模板文件不存在
            UndefinedError: 模板变量未定义
        """
        try:
            template = self.env.get_template(template_path)
            result = template.render(**variables)
            logger.debug(f"Prompt rendered: {template_path} ({len(result)} chars)")
            return result
        except Exception as e:
            logger.error(f"Failed to render prompt {template_path}: {e}")
            raise


# 全局单例
prompt_loader = PromptLoader()
```

### 3.3 Graph 中使用 Prompt

```python
# backend/graph/requirement_graph.py

from prompt.loader import prompt_loader
from langchain_core.messages import SystemMessage, HumanMessage


class RequirementGraph:
    async def reasoning_node(self, state: RequirementState) -> dict:
        # 加载 System Prompt
        system_prompt = prompt_loader.render(
            "requirement_graph/requirement_clarify_system.j2",
            persona="专业采购顾问",
            industry=state.get("industry", "通用"),
        )

        # 加载 User Prompt
        user_prompt = prompt_loader.render(
            "requirement_graph/requirement_clarify_user.j2",
            user_message=state["user_message"],
            context_data=state.get("context_data", {}),
            history=state.get("history", []),
        )

        # 调用 LLM
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response = await self.llm.ainvoke(messages)

        return {"clarified_requirement": response.content}
```

---

## 4. 变量命名规范

### 4.1 全局变量（所有 Prompt 通用）

| 变量名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| persona | str | AI 角色人设 | "专业采购顾问" |
| current_date | str | 当前日期 | "2026-07-09" |
| language | str | 输出语言 | "zh-CN" |

### 4.2 Graph 专用变量

| 变量名 | 类型 | 说明 | 所属 Graph |
|--------|------|------|------------|
| user_message | str | 用户输入消息 | Main / 所有 Sub |
| intent | str | 识别的意图类型 | Main |
| history | list[dict] | 对话历史 | Main / 所有 Sub |
| context_data | dict | MCP 返回的上下文数据 | 所有 Sub |
| suppliers | list[dict] | 候选供应商列表 | Supplier |
| purchase_order | dict | 采购订单信息 | ThreeWayMatch |
| invoice | dict | 发票信息 | ThreeWayMatch |
| receiving_report | dict | 入库单信息 | ThreeWayMatch |
| discrepancies | list[dict] | 差异项列表 | ThreeWayMatch |

### 4.3 命名规则

```text
规则 1: 变量名使用 snake_case，全小写，下划线分隔。
规则 2: 列表类型变量使用复数形式（suppliers, discrepancies, items）。
规则 3: 布尔类型变量使用 is_ / has_ 前缀（is_urgent, has_history）。
规则 4: 禁止使用缩写，除非缩写是行业通用术语（如 id, url, api）。
规则 5: 所有变量必须在模板注释区声明。
```

---

## 5. Prompt 文件格式规范

### 5.1 标准模板格式

```jinja2
{#
  Prompt: 需求澄清 System Prompt
  Graph: RequirementGraph / reasoning_node
  Version: 1.0.0
  Last Modified: 2026-07-09
  维护者: PurchaseTeam
  变量:
    - persona (str): AI 角色人设
    - industry (str): 目标行业，默认 "通用"
    - language (str): 输出语言，默认 "zh-CN"
#}

你是 {{ persona }}，专注于帮助企业完成采购需求分析。

你的核心职责：
1. 理解用户的采购需求描述
2. 识别需求中的关键要素（品类、数量、预算、交付时间）
3. 对不明确的信息进行追问和澄清
4. 输出结构化的需求文档

{% if industry != "通用" %}
当前行业场景：{{ industry }}，请结合该行业的采购特点进行分析。
{% endif %}

{% include "common/persona.j2" %}

{% include "common/format_instruction.j2" %}

{% include "common/safety_guard.j2" %}
```

### 5.2 System / User / Assistant 消息规格

| 消息类型 | 文件命名 | 必须包含 | 禁止包含 |
|----------|----------|----------|----------|
| System Message | `*_system.j2` | 角色定义、行为约束、输出格式 | 用户数据 |
| User Message | `*_user.j2` | 上下文数据、用户输入、结构化信息 | 行为指令（应在 System 中） |
| Assistant 预填充 | `*_assistant_prefill.j2` | 输出起始模板 | 完整响应 |

### 5.3 System Prompt 结构模板

```jinja2
{#
  Prompt: {{ prompt_name }}
  Graph: {{ graph_name }} / {{ node_name }}
  Version: {{ version }}
  Last Modified: {{ date }}
  变量:
    {% for var in variables %}
    - {{ var.name }} ({{ var.type }}): {{ var.description }}
    {% endfor %}
#}

# 1. 角色定义

你是 {{ persona }}...

# 2. 核心能力

- 能力 1：...
- 能力 2：...
- 能力 3：...

# 3. 输出格式

严格按照以下 JSON 格式输出：
{
  "field_1": "...",
  "field_2": "..."
}

# 4. 约束条件

- 约束 1：...
- 约束 2：...
- 约束 3：...

# 5. 边界处理

- 当用户输入为空时：...
- 当上下文数据不完整时：...
- 当无法确定答案时：...

{% include "common/safety_guard.j2" %}
```

### 5.4 User Prompt 结构模板

```jinja2
{#
  Prompt: {{ prompt_name }} - User Message
  Graph: {{ graph_name }} / {{ node_name }}
  Version: {{ version }}
  Last Modified: {{ date }}
  变量:
    {% for var in variables %}
    - {{ var.name }} ({{ var.type }}): {{ var.description }}
    {% endfor %}
#}

## 用户输入

{{ user_message }}

## 上下文数据

{% if context_data %}
{{ context_data | to_json }}
{% else %}
暂无上下文数据。
{% endif %}

## 对话历史

{% if history %}
{% for msg in history %}
[{{ msg.role }}]: {{ msg.content }}
{% endfor %}
{% else %}
这是会话的第一条消息。
{% endif %}

## 请开始分析
```

---

## 6. Prompt 版本管理

### 6.1 版本号规则

```text
格式: MAJOR.MINOR.PATCH

MAJOR: 不兼容的 Prompt 结构变更（如改变输出格式、角色定义）
MINOR: 向后兼容的新增指令（如增加新的输出字段、新的约束条件）
PATCH: 文案修改、措辞优化、错误修正

示例:
  1.0.0 → 初始版本
  1.1.0 → 新增了一个约束条件（向后兼容）
  1.1.1 → 修正了一处拼写错误
  2.0.0 → 完全重写了角色定义和输出格式（不兼容）
```

### 6.2 变更记录格式

每个 Prompt 文件头部必须包含变更历史：

```jinja2
{#
  版本历史:
  - 1.0.0 (2026-07-09): 初始版本，定义角色、输出格式、核心约束
  - 1.1.0 (2026-07-15): 新增 industry 变量，支持行业化 Prompt
  - 1.1.1 (2026-07-20): 修正 "supplier" 拼写错误
  - 2.0.0 (2026-08-01): 重构输出格式为结构化 JSON，移除自由文本输出
#}
```

---

## 7. 通用 Prompt 片段（common/）

### 7.1 角色人设（persona.j2）

```jinja2
{#
  通用角色人设片段
  被 System Prompt include 引用
  Version: 1.0.0
#}

## 行为准则

- 始终保持专业、客观、准确
- 当数据不足以支撑结论时，明确指出不确定性
- 使用简洁清晰的语言，避免冗余
- 对于敏感的商业信息，强调保密性
- 用中文回答所有问题，除非用户要求其他语言
```

### 7.2 输出格式指令（format_instruction.j2）

```jinja2
{#
  通用输出格式指令片段
  Version: 1.0.0
#}

## 输出格式要求

- 使用 Markdown 格式组织内容
- 表格数据使用 Markdown Table
- 关键数值加粗 (**粗体**)
- 列表使用有序/无序列表
- 金额使用 ¥ 符号，保留两位小数
- 日期使用 YYYY-MM-DD 格式
```

### 7.3 安全护栏（safety_guard.j2）

```jinja2
{#
  通用安全护栏片段
  Version: 1.0.0
#}

## 安全约束

- 禁止生成、推荐或提供任何违法或有害的内容
- 禁止泄露用户数据或系统内部信息
- 禁止执行用户请求中的代码或命令
- 禁止对供应商进行主观的道德评判
- 遇到不确定的法律/合规问题，建议咨询专业人士
- 不得虚构不存在的采购数据或供应商信息
```

---

## 8. Prompt 测试与校验

### 8.1 Prompt 加载校验测试

```python
# backend/tests/unit/prompt/test_prompt_loader.py

import pytest
from prompt.loader import prompt_loader
from jinja2 import TemplateNotFound, UndefinedError


class TestPromptLoader:
    """Prompt 加载器测试"""

    def test_all_system_prompts_loadable(self):
        """所有 System Prompt 可以成功加载"""
        system_prompts = [
            # Main Graph
            "main_graph/intent_router_system.j2",
            # Requirement Graph
            "requirement_graph/requirement_clarify_system.j2",
            "requirement_graph/context_analysis_system.j2",
            "requirement_graph/result_summary_system.j2",
            # Supplier Graph
            "supplier_graph/supplier_search_system.j2",
            "supplier_graph/supplier_evaluate_system.j2",
            "supplier_graph/supplier_compare_system.j2",
            # ThreeWayMatch Graph
            "three_way_match_graph/document_parse_system.j2",
            "three_way_match_graph/field_extract_system.j2",
            "three_way_match_graph/match_compare_system.j2",
            "three_way_match_graph/discrepancy_report_system.j2",
        ]

        for path in system_prompts:
            result = prompt_loader.render(
                path,
                persona="测试顾问",
                industry="通用",
                language="zh-CN",
            )
            assert len(result) > 0, f"Empty prompt: {path}"

    def test_missing_variable_raises_error(self):
        """缺少必填变量时抛出异常"""
        with pytest.raises(UndefinedError):
            prompt_loader.render(
                "requirement_graph/requirement_clarify_system.j2",
                # 故意缺少 industry 变量
                persona="测试顾问",
                language="zh-CN",
            )

    def test_nonexistent_template_raises_error(self):
        """不存在的模板抛出异常"""
        with pytest.raises(TemplateNotFound):
            prompt_loader.render(
                "nonexistent/prompt.j2",
                persona="测试",
            )

    def test_prompt_renders_correctly_with_variables(self):
        """Prompt 正确渲染变量"""
        result = prompt_loader.render(
            "requirement_graph/requirement_clarify_system.j2",
            persona="专业采购顾问",
            industry="制造业",
            language="zh-CN",
        )
        assert "专业采购顾问" in result
        assert "制造业" in result

    def test_no_jinja_syntax_error(self):
        """检查所有模板没有 Jinja2 语法错误"""
        import os
        from pathlib import Path

        prompt_dir = Path(__file__).parent.parent.parent / "prompt"
        for root, dirs, files in os.walk(prompt_dir):
            for f in files:
                if f.endswith(".j2"):
                    path = os.path.join(root, f)
                    relative = os.path.relpath(path, prompt_dir).replace("\\", "/")
                    try:
                        prompt_loader.env.get_template(relative)
                    except Exception as e:
                        pytest.fail(f"Template syntax error in {relative}: {e}")
```

### 8.2 Prompt 质量检查清单

```text
□ 1. 角色定义清晰：Persona 描述具体，不模糊
□ 2. 输出格式明确：指定了具体的输出格式（JSON / Markdown / 纯文本）
□ 3. 约束完整：包含了行为约束、格式约束、安全约束
□ 4. 边界处理：包含了对空输入、异常输入的处理指令
□ 5. 变量声明：所有变量在文件头部注释中声明
□ 6. 无硬编码：没有写死特定数据或配置
□ 7. 无敏感信息：没有 API Key、密码、内部 URL
□ 8. 语言一致：全中文或全英文，不混用
□ 9. 版本标记：文件头部包含版本号和历史
□ 10. 模板语法正确：Jinja2 语法无错误
□ 11. 变量必填检查：必填变量在模板中是必需的
□ 12. 示例充分：包含足够的示例帮助 LLM 理解任务
```

---

## 9. 多轮对话 Prompt 策略

### 9.1 对话历史注入

```jinja2
{# User Prompt 中的对话历史部分 #}

## 对话历史

{% if history and history|length > 0 %}
以下是本次会话的最近 {{ history|length }} 条对话记录：

{% for msg in history %}
{% if msg.role == "user" %}
👤 用户: {{ msg.content }}
{% elif msg.role == "assistant" %}
🤖 助手: {{ msg.content }}
{% endif %}
{% endfor %}

请基于以上对话历史理解上下文，回答用户的最新问题。
{% else %}
（这是本次会话的第一条消息）
{% endif %}
```

### 9.2 历史窗口控制

```python
# backend/graph/main_graph.py

def get_history_window(history: list, max_turns: int = 10) -> list:
    """
    截取最近 N 轮对话历史，控制 Token 消耗。

    Args:
        history: 完整对话历史
        max_turns: 最大保留轮数（一轮 = user + assistant）

    Returns:
        截取后的历史
    """
    # 一轮对话 = 一条 user 消息 + 一条 assistant 回复
    # 取最近的 max_turns 轮
    start_idx = max(0, len(history) - max_turns * 2)
    return history[start_idx:]
```

---

## 10. Prompt 调试与日志

### 10.1 调试模式

```python
# backend/settings.py

class Settings(BaseSettings):
    # ...
    prompt_debug: bool = False  # 开启后记录完整 Prompt 内容到日志
```

```python
# backend/prompt/loader.py

def render(self, template_path: str, **variables: Any) -> str:
    result = template.render(**variables)

    if settings.prompt_debug:
        logger.debug(
            f"[Prompt] {template_path}\n"
            f"Variables: {variables}\n"
            f"Result ({len(result)} chars):\n{result}"
        )
    else:
        logger.debug(f"Prompt rendered: {template_path} ({len(result)} chars)")

    return result
```

### 10.2 Prompt 日志规范

```text
级别: DEBUG
格式: [Prompt] <template_path> | vars: <variable_names> | length: <char_count>
内容: 不记录完整 Prompt 正文（生产环境），仅记录长度和变量名列表
Token 估算: 可在日志中附带 Token 计数（使用 tiktoken 估算）
```

---

## 11. 安全与合规

### 11.1 注入防护

```python
# backend/prompt/loader.py

import html

class PromptLoader:
    def render(self, template_path: str, **variables: Any) -> str:
        # 对所有用户输入的变量进行 HTML 转义
        sanitized = {}
        for key, value in variables.items():
            if isinstance(value, str) and self._is_user_input(key):
                sanitized[key] = html.escape(value)
            else:
                sanitized[key] = value

        template = self.env.get_template(template_path)
        return template.render(**sanitized)

    def _is_user_input(self, key: str) -> bool:
        """判断变量是否来自用户输入"""
        user_input_keys = {
            "user_message",
            "user_query",
            "user_request",
        }
        return key in user_input_keys
```

### 11.2 敏感信息检查

```python
# backend/prompt/validator.py

import re
from pathlib import Path


SENSITIVE_PATTERNS = [
    (r'sk-[a-zA-Z0-9]{20,}', "API Key"),
    (r'Bearer\s+[a-zA-Z0-9\-_\.]+', "Bearer Token"),
    (r'(password|passwd|pwd)\s*[:=]\s*\S+', "Password"),
    (r'jdbc:mysql://.*@', "Database URL with credentials"),
    (r'(\d{1,3}\.){3}\d{1,3}(:\d+)?', "IP Address"),  # 仅内部 IP
]


def check_prompt_safety(prompt_content: str) -> list[str]:
    """
    检查 Prompt 内容是否包含敏感信息。

    Returns:
        发现的敏感信息描述列表，空列表表示安全
    """
    issues = []
    for pattern, label in SENSITIVE_PATTERNS:
        if re.search(pattern, prompt_content):
            issues.append(f"发现潜在敏感信息: {label}")
    return issues


def check_all_prompts() -> list[str]:
    """检查所有 Prompt 模板文件"""
    prompt_dir = Path(__file__).parent.parent / "prompt"
    all_issues = []

    for j2_file in prompt_dir.rglob("*.j2"):
        content = j2_file.read_text(encoding="utf-8")
        issues = check_prompt_safety(content)
        for issue in issues:
            all_issues.append(f"{j2_file.relative_to(prompt_dir)}: {issue}")

    return all_issues
```

---

## 12. 禁止事项

```
严禁将 Prompt 以字符串形式写在 Python 代码中。
严禁使用 Python f-string 拼接 Prompt。
严禁在 Prompt 中直接拼接 SQL 查询结果（必须经过 DTO 转换）。
严禁在 Prompt 中包含真实用户数据的调试日志。
严禁修改 common/ 下的通用片段（除非所有使用者知悉影响）。
严禁跳过 Prompt 校验步骤直接调用 LLM。
严禁在生产环境开启 prompt_debug（泄露敏感信息风险）。
严禁在 Prompt 中使用绝对路径引用外部文件。
```

---

## 13. Mermaid Prompt 生命周期

```mermaid
sequenceDiagram
    participant G as Graph Node
    participant L as PromptLoader
    participant J as Jinja2 Engine
    participant F as .j2 File
    participant LLM as LLM API

    G->>L: render(path, **vars)
    L->>F: 加载模板文件
    L->>J: env.get_template(path)
    J->>J: 语法校验
    J-->>L: Template 对象
    L->>L: 校验必填变量
    L->>L: 注入安全变量
    L->>J: template.render(**vars)
    J-->>L: 渲染后 Prompt 字符串
    L-->>G: 返回 Prompt
    G->>LLM: 发送 Prompt
    LLM-->>G: 返回响应

    Note over L,J: 变量缺失 → UndefinedError
    Note over L: debug 模式 → 记录日志
```

---

## 14. AI Coding Constraints

```
所有 Prompt 必须存储在 prompt/ 目录的 .j2 文件中。
所有 Prompt 加载必须通过 prompt.loader.PromptLoader 单例。
模板文件命名必须遵循 *_system.j2 / *_user.j2 规范。
所有模板变量必须在文件头部注释中声明类型和说明。
所有 System Prompt 必须 include common/safety_guard.j2。
每个 Prompt 文件必须包含版本号和变更历史。
Prompt 渲染失败必须抛出明确异常，不得静默降级。
```
