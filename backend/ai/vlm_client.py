# backend/ai/vlm_client.py

import base64
import json
import os
import re
import tempfile
from typing import Dict, Any, Optional

from loguru import logger
from openai import OpenAI

from backend.settings import settings


class VLMClient:
    """视觉多模态客户端 — 文件字段提取

    通过 OpenAI Compatible API 调用视觉语言模型（VLM），
    从合同、采购订单、发票的图片/PDF 中提取结构化字段。

    支持本地文件路径和 MinIO 对象路径（自动下载到临时文件）。
    """

    DOC_TYPES = {
        "contract": "合同",
        "invoice": "发票",
        "receipt": "入库单",
        "purchase_order": "采购订单",
    }

    def __init__(self):
        self._client: Optional[OpenAI] = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(
                api_key=settings.vlm_api_key,
                base_url=settings.vlm_base_url,
            )
        return self._client

    async def parse_document(
        self, file_path: str, doc_type: str
    ) -> Dict[str, Any]:
        """解析文档并提取结构化字段

        Args:
            file_path: 文件路径（本地路径或 MinIO 对象路径如 2026/07/10/abc.pdf）
            doc_type: 文档类型（invoice / receipt / purchase_order）

        Returns:
            结构化字段字典
        """
        doc_type_cn = self.DOC_TYPES.get(doc_type, "文档")
        is_temp = False

        # 如果文件不在本地（是 MinIO 对象路径），先从 MinIO 下载
        if not os.path.exists(file_path):
            from backend.core.minio_client import minio_client

            logger.info(f"从 MinIO 下载文件: {file_path}")
            raw_data = minio_client.download(file_path)

            ext = os.path.splitext(file_path)[1] or ".pdf"
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=ext)
            os.close(tmp_fd)
            with open(tmp_path, "wb") as f:
                f.write(raw_data)
            file_path = tmp_path
            is_temp = True

        try:
            # 1. 将文件转为 base64
            with open(file_path, "rb") as f:
                file_data = f.read()

            file_size_mb = len(file_data) / (1024 * 1024)
            logger.info(
                f"VLM 解析{doc_type_cn}: {file_path} ({file_size_mb:.2f}MB)"
            )

            if file_size_mb > settings.max_upload_size_mb:
                raise ValueError(
                    f"文件过大: {file_size_mb:.1f}MB > {settings.max_upload_size_mb}MB"
                )

            base64_image = base64.b64encode(file_data).decode("utf-8")

            # 2. 根据文件类型确定 media_type
            ext = os.path.splitext(file_path)[1].lower()
            if ext in (".jpg", ".jpeg"):
                media_type = "image/jpeg"
            elif ext == ".png":
                media_type = "image/png"
            elif ext == ".pdf":
                media_type = "application/pdf"
            else:
                media_type = "image/png"

            # 3. 构建请求
            system_prompt = self._get_extraction_prompt(doc_type)
            data_url = f"data:{media_type};base64,{base64_image}"

            messages = [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {
                            "type": "text",
                            "text": f"请从这份{doc_type_cn}中提取所有关键字段，严格按 JSON 格式返回。",
                        },
                    ],
                },
            ]

            # 4. 调用视觉模型
            response = self.client.chat.completions.create(
                model=settings.vlm_model,
                messages=messages,
                temperature=0.1,
                max_tokens=2048,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            result = self._parse_json_response(content)
            logger.info(
                f"VLM 解析完成: {doc_type}, "
                f"提取字段 {len(result)}个, "
                f"tokens={response.usage.total_tokens}"
            )
            return result

        except Exception as e:
            logger.error(f"VLM 解析失败: {doc_type}, {e}")
            raise
        finally:
            # 清理临时文件
            if is_temp and os.path.exists(file_path):
                try:
                    os.unlink(file_path)
                except OSError:
                    pass

    def _get_extraction_prompt(self, doc_type: str) -> str:
        """获取文档提取的 System Prompt"""
        prompts = {
            "contract": (
                "你是一个专业的合同信息提取助手。请从合同图片中提取以下字段，"
                "返回 JSON 格式：\n"
                "- contract_no: 合同编号\n"
                "- contract_start_date: 合同开始日期（YYYY-MM-DD）\n"
                "- contract_end_date: 合同结束日期（YYYY-MM-DD）\n"
                "- supplier_name: 供应商名称（乙方）\n"
                "- buyer_name: 采购方名称（甲方）\n"
                "- items: 物料明细列表，每项含 {name: 名称, spec: 规格, "
                "unit: 单位, unit_price: 合同单价, quantity: 合同数量上限}\n"
                "- total_amount: 合同预估总金额\n"
                "- payment_terms: 付款方式\n"
                "如果某个字段无法识别，请填 null 或空字符串。"
            ),
            "invoice": (
                "你是一个专业的发票信息提取助手。请从发票图片中提取以下字段，"
                "返回 JSON 格式：\n"
                "- invoice_no: 发票号码\n"
                "- invoice_date: 开票日期（YYYY-MM-DD）\n"
                "- seller_name: 销售方名称\n"
                "- buyer_name: 购买方名称\n"
                "- items: 物料明细列表，每项含 {name: 名称, spec: 规格, "
                "quantity: 数量, unit_price: 单价, amount: 金额, "
                "tax_rate: 税率}\n"
                "- total_amount: 价税合计\n"
                "- tax_amount: 税额\n"
                "- amount_excluding_tax: 不含税金额\n"
                "如果某个字段无法识别，请填 null 或空字符串。"
            ),
            "receipt": (
                "你是一个专业的入库单信息提取助手。请从入库单图片中提取以下字段，"
                "返回 JSON 格式：\n"
                "- receipt_no: 入库单号\n"
                "- receipt_date: 入库日期（YYYY-MM-DD）\n"
                "- warehouse: 仓库名称\n"
                "- related_po_no: 关联采购订单号\n"
                "- supplier_name: 供应商名称\n"
                "- items: 物料明细列表，每项含 {name: 名称, spec: 规格, "
                "quantity: 数量, unit: 单位}\n"
                "- total_quantity: 总数量\n"
                "- inspector: 验收人\n"
                "如果某个字段无法识别，请填 null 或空字符串。"
            ),
            "purchase_order": (
                "你是一个专业的采购订单信息提取助手。请从采购订单图片中提取以下字段，"
                "返回 JSON 格式：\n"
                "- order_no: 订单编号\n"
                "- order_date: 订单日期（YYYY-MM-DD）\n"
                "- supplier_name: 供应商名称\n"
                "- buyer_name: 采购方名称\n"
                "- items: 物料明细列表，每项含 {name: 名称, spec: 规格, "
                "quantity: 数量, unit_price: 单价, amount: 金额}\n"
                "- total_amount: 总金额\n"
                "- delivery_date: 预计交付日期（YYYY-MM-DD）\n"
                "如果某个字段无法识别，请填 null 或空字符串。"
            ),
        }
        return prompts.get(doc_type, prompts["invoice"])

    def _parse_json_response(self, content: Optional[str]) -> Dict[str, Any]:
        """解析 VLM 返回的 JSON"""
        if not content:
            return {}
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{[\s\S]*\}", content)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
            logger.warning(f"无法解析 VLM 响应: {content[:200]}...")
            return {"raw_response": content}


# 全局单例
vlm_client = VLMClient()
