# backend/graph/sub/three_way_match/nodes/file_parse.py

import os
from typing import Dict, Any

from loguru import logger

from backend.ai.qwenvl_client import qwenvl_client
from backend.graph.sub.base_node import BaseNode


class FileParseNode(BaseNode):
    """文件解析节点：调用 Qwen-VL 提取上传文件的结构化字段"""

    name = "file_parse"

    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        result: Dict[str, Any] = {}

        file_tasks = [
            ("po_file_path", "purchase_order", "po_parsed"),
            ("receipt_file_path", "receipt", "receipt_parsed"),
            ("invoice_file_path", "invoice", "invoice_parsed"),
        ]

        for path_key, doc_type, output_key in file_tasks:
            file_path = state.get(path_key, "")
            if not file_path or not os.path.exists(file_path):
                continue

            try:
                logger.info(f"Qwen-VL 解析: {doc_type} ← {file_path}")
                parsed = await qwenvl_client.parse_document(file_path, doc_type)
                result[output_key] = parsed
                logger.info(f"Qwen-VL 提取完成: {doc_type}, 字段数={len(parsed)}")
            except Exception as e:
                logger.error(f"Qwen-VL 解析失败 ({doc_type}): {e}")
                result[output_key] = {"error": str(e)}

        return {
            **result,
            "current_node": "file_parse",
            "stream_output": f"文件解析完成，已提取 {len(result)} 份文档的结构化字段。",
        }
