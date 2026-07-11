# backend/graph/sub/supplier/nodes/result_format.py

from typing import Dict, Any

from backend.graph.sub.base_node import BaseNode


class ResultFormatNode(BaseNode):
    """结果格式化"""

    name = "result_format"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        output = state.get("formatted_output", state.get("stream_output", "供应商评估完成。"))
        return {
            "stream_output": output,
            "formatted_output": output,
            "current_node": "result_format",
        }
