# backend/ai/vlm_client.py

import base64
import json
import os
import re
import tempfile
import time
from typing import Dict, Any, Optional

from loguru import logger
from openai import OpenAI

from backend.core.langfuse_client import langfuse_observe
from backend.core.log_config import get_structlog
from backend.core.metrics import vlm_requests_total, vlm_request_duration_seconds, vlm_tokens_total
from backend.settings import settings

slog = get_structlog(__name__)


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

    @langfuse_observe(as_type="generation", name="vlm_parse_document")
    async def parse_document(
        self, file_path: str, doc_type: str
    ) -> Dict[str, Any]:
        """解析文档并提取结构化字段

        Args:
            file_path: 文件路径（本地路径或 MinIO 对象路径如 2026/07/10/abc.pdf）
            doc_type: 文档类型（contract / invoice / receipt / purchase_order）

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
            # 检查文件扩展名，HTML文件使用文本解析
            ext = os.path.splitext(file_path)[1].lower()
            if ext in (".html", ".htm"):
                logger.info(f"HTML文件使用文本解析: {file_path}")
                return self._parse_html_file(file_path, doc_type)

            # PDF文件先转为图片
            if ext == ".pdf":
                logger.info(f"PDF文件转图片: {file_path}")
                file_path = self._pdf_to_image(file_path)
                is_temp = True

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
            start = time.time()
            response = self.client.chat.completions.create(
                model=settings.vlm_model,
                messages=messages,
                temperature=0.1,
                max_tokens=2048,
                response_format={"type": "json_object"},
            )
            latency_s = time.time() - start
            latency_ms = latency_s * 1000
            content = response.choices[0].message.content
            result = self._parse_json_response(content)
            total_tokens = response.usage.total_tokens if response.usage else 0
            _model = settings.vlm_model
            logger.info(
                f"VLM 解析完成: {doc_type}, "
                f"提取字段 {len(result)}个, "
                f"tokens={total_tokens}"
            )
            slog.info("vlm_parse",
                model=_model,
                doc_type=doc_type,
                file_size_mb=round(file_size_mb, 2),
                field_count=len(result),
                total_tokens=total_tokens,
                latency_ms=round(latency_ms, 1),
                status="success",
            )
            # Prometheus 指标
            vlm_requests_total.labels(model=_model, doc_type=doc_type, status="success").inc()
            vlm_request_duration_seconds.labels(model=_model, doc_type=doc_type).observe(latency_s)
            if total_tokens:
                vlm_tokens_total.labels(model=_model).inc(total_tokens)
            return result

        except Exception as e:
            latency_s = (time.time() - start) if 'start' in dir() else 0
            latency_ms = latency_s * 1000
            _model = settings.vlm_model
            logger.error(f"VLM 解析失败: {doc_type}, {e}")
            slog.error("vlm_parse",
                model=_model,
                doc_type=doc_type,
                latency_ms=round(latency_ms, 1),
                status="error",
                error=str(e),
            )
            vlm_requests_total.labels(model=_model, doc_type=doc_type, status="error").inc()
            vlm_request_duration_seconds.labels(model=_model, doc_type=doc_type).observe(latency_s)
            raise
        finally:
            # 清理临时文件
            if is_temp and os.path.exists(file_path):
                try:
                    os.unlink(file_path)
                except OSError:
                    pass

    @langfuse_observe(as_type="generation", name="vlm_identify_document_type")
    async def identify_document_type(
        self, file_path: str
    ) -> Dict[str, Any]:
        """识别文档类型（不提取字段，只做分类）

        Args:
            file_path: 文件路径（本地路径或 MinIO 对象路径）

        Returns:
            {"doc_type": "contract|purchase_order|invoice|unknown", "confidence": 0.9, "reason": "..."}
        """
        is_temp = False

        # 如果文件不在本地（是 MinIO 对象路径），先从 MinIO 下载
        if not os.path.exists(file_path):
            from backend.core.minio_client import minio_client

            logger.info(f"[类型识别] 从 MinIO 下载文件: {file_path}")
            raw_data = minio_client.download(file_path)

            ext = os.path.splitext(file_path)[1] or ".pdf"
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=ext)
            os.close(tmp_fd)
            with open(tmp_path, "wb") as f:
                f.write(raw_data)
            file_path = tmp_path
            is_temp = True

        try:
            ext = os.path.splitext(file_path)[1].lower()

            # PDF 文件先转为图片
            if ext == ".pdf":
                file_path = self._pdf_to_image(file_path)
                is_temp = True

            # 将文件转为 base64
            with open(file_path, "rb") as f:
                file_data = f.read()

            base64_image = base64.b64encode(file_data).decode("utf-8")

            # 确定 media_type
            ext = os.path.splitext(file_path)[1].lower()
            if ext in (".jpg", ".jpeg"):
                media_type = "image/jpeg"
            elif ext == ".png":
                media_type = "image/png"
            else:
                media_type = "image/png"

            # 通用识别 prompt
            system_prompt = (
                "你是一个专业的单据类型识别助手。请判断这张图片属于以下哪种单据类型：\n"
                "- contract：合同（采购合同、销售合同、框架协议等）\n"
                "- purchase_order：采购订单（采购单、订购单等）\n"
                "- invoice：发票（增值税发票、普通发票等）\n"
                "- unknown：其他类型（送货单、入库单、报价单、收据等不属于以上三类的文件）\n\n"
                "请严格按 JSON 格式返回：\n"
                '{"doc_type": "contract|purchase_order|invoice|unknown", '
                '"confidence": 0.0到1.0的置信度, '
                '"reason": "判断依据的简要说明"}'
            )

            data_url = f"data:{media_type};base64,{base64_image}"

            messages = [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {
                            "type": "text",
                            "text": "请识别这张图片的单据类型，严格按 JSON 格式返回。",
                        },
                    ],
                },
            ]

            start = time.time()
            response = self.client.chat.completions.create(
                model=settings.vlm_model,
                messages=messages,
                temperature=0.1,
                max_tokens=256,
                response_format={"type": "json_object"},
            )
            latency_ms = (time.time() - start) * 1000

            content = response.choices[0].message.content
            result = self._parse_json_response(content)

            # 规范化返回值
            doc_type = result.get("doc_type", "unknown")
            if doc_type not in ("contract", "purchase_order", "invoice", "unknown"):
                doc_type = "unknown"

            confidence = float(result.get("confidence", 0) or 0)
            reason = result.get("reason", "")

            _model = settings.vlm_model
            latency_s = latency_ms / 1000
            logger.info(
                f"[类型识别] {file_path} → {doc_type} "
                f"(置信度: {confidence:.0%}, 依据: {reason})"
            )
            slog.info("vlm_identify",
                model=_model,
                doc_type=doc_type,
                confidence=round(confidence, 2),
                latency_ms=round(latency_ms, 1),
                status="success",
            )
            vlm_requests_total.labels(model=_model, doc_type=doc_type, status="success").inc()
            vlm_request_duration_seconds.labels(model=_model, doc_type=doc_type).observe(latency_s)

            return {
                "doc_type": doc_type,
                "confidence": confidence,
                "reason": reason,
            }

        except Exception as e:
            latency_s = ((time.time() - start) if 'start' in dir() else 0)
            latency_ms = latency_s * 1000
            _model = settings.vlm_model
            logger.error(f"[类型识别] 识别失败: {e}")
            slog.error("vlm_identify",
                model=_model,
                latency_ms=round(latency_ms, 1),
                status="error",
                error=str(e),
            )
            vlm_requests_total.labels(model=_model, doc_type="identify", status="error").inc()
            vlm_request_duration_seconds.labels(model=_model, doc_type="identify").observe(latency_s)
            return {"doc_type": "unknown", "confidence": 0, "reason": f"识别失败: {str(e)}"}
        finally:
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

    def _pdf_to_image(self, pdf_path: str) -> str:
        """将PDF转换为图片（取第一页）"""
        import pypdfium2 as pdfium

        logger.info(f"PDF转图片: {pdf_path}")

        # 打开PDF
        pdf = pdfium.PdfDocument(pdf_path)

        # 取第一页
        page = pdf[0]

        # 渲染为图片（2倍分辨率）
        bitmap = page.render(scale=2)

        # 转为PIL Image
        pil_image = bitmap.to_pil()

        # 保存为临时PNG文件
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".png")
        os.close(tmp_fd)
        pil_image.save(tmp_path, "PNG")

        # 关闭PDF
        pdf.close()

        logger.info(f"PDF转图片完成: {tmp_path}")
        return tmp_path

    def _parse_html_file(self, file_path: str, doc_type: str) -> Dict[str, Any]:
        """解析HTML格式的测试文件，提取结构化字段"""
        import re
        from html.parser import HTMLParser

        with open(file_path, "r", encoding="utf-8") as f:
            html_content = f.read()

        # 提取文本内容
        text = re.sub(r'<[^>]+>', ' ', html_content)
        text = re.sub(r'\s+', ' ', text).strip()

        result = {}

        if doc_type == "contract":
            # 提取合同编号
            m = re.search(r'合同编号[：:]\s*(HT-[\w-]+)', text)
            if m:
                result["contract_no"] = m.group(1)

            # 提取供应商
            m = re.search(r'乙方（供应商）[：:]\s*([^\s]+)', text)
            if m:
                result["supplier_name"] = m.group(1)

            # 提取采购方
            m = re.search(r'甲方（采购方）[：:]\s*([^\s]+)', text)
            if m:
                result["buyer_name"] = m.group(1)

            # 提取日期
            m = re.search(r'签订日期[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)', text)
            if m:
                date_str = m.group(1)
                result["contract_start_date"] = date_str.replace("年", "-").replace("月", "-").replace("日", "")

            # 提取有效期
            m = re.search(r'合同有效期[：:]\s*(\d{4}\.\d{1,2}\.\d{1,2})\s*至\s*(\d{4}\.\d{1,2}\.\d{1,2})', text)
            if m:
                result["contract_start_date"] = m.group(1).replace(".", "-")
                result["contract_end_date"] = m.group(2).replace(".", "-")

            # 提取物料明细
            items = []
            # 匹配表格行：序号、编码、名称、规格、单位、数量、单价、金额
            item_pattern = r'(\d+)\s+(MAT-[\w-]+)\s+([^\s]+(?:\s+[^\s]+)*)\s+([^\s]+)\s+(\w+)\s+(\d+)\s+¥?([\d,]+\.?\d*)\s+¥?([\d,]+\.?\d*)'
            for m in re.finditer(item_pattern, text):
                items.append({
                    "name": m.group(3).strip(),
                    "spec": m.group(4),
                    "unit": m.group(5),
                    "quantity": int(m.group(6)),
                    "unit_price": float(m.group(7).replace(",", "")),
                })
            result["items"] = items

            # 提取总金额
            m = re.search(r'合同预估总金额[：:]\s*¥?([\d,]+\.?\d*)', text)
            if m:
                result["total_amount"] = float(m.group(1).replace(",", ""))

        elif doc_type == "purchase_order":
            # 提取订单编号
            m = re.search(r'订单编号[：:]\s*(PO-[\w-]+)', text)
            if m:
                result["order_no"] = m.group(1)

            # 提取关联合同
            m = re.search(r'关联合同[：:]\s*(HT-[\w-]+)', text)
            if m:
                result["contract_no"] = m.group(1)

            # 提取供应商
            m = re.search(r'供应商[：:]\s*([^\s]+)', text)
            if m:
                result["supplier_name"] = m.group(1)

            # 提取采购方
            m = re.search(r'采购方[：:]\s*([^\s]+)', text)
            if m:
                result["buyer_name"] = m.group(1)

            # 提取订单日期
            m = re.search(r'订单日期[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)', text)
            if m:
                date_str = m.group(1)
                result["order_date"] = date_str.replace("年", "-").replace("月", "-").replace("日", "")

            # 提取物料明细
            items = []
            item_pattern = r'(\d+)\s+(MAT-[\w-]+)\s+([^\s]+(?:\s+[^\s]+)*)\s+([^\s]+)\s+(\w+)\s+(\d+)\s+¥?([\d,]+\.?\d*)\s+¥?([\d,]+\.?\d*)'
            for m in re.finditer(item_pattern, text):
                items.append({
                    "name": m.group(3).strip(),
                    "spec": m.group(4),
                    "unit": m.group(5),
                    "quantity": int(m.group(6)),
                    "unit_price": float(m.group(7).replace(",", "")),
                })
            result["items"] = items

            # 提取总金额
            m = re.search(r'合计金额[：:]\s*¥?([\d,]+\.?\d*)', text)
            if m:
                result["total_amount"] = float(m.group(1).replace(",", ""))

            # 提取总数量
            if items:
                result["total_quantity"] = sum(item["quantity"] for item in items)

        elif doc_type == "invoice":
            # 提取发票号码
            m = re.search(r'发票号码[：:]\s*(INV-[\w-]+)', text)
            if m:
                result["invoice_no"] = m.group(1)

            # 提取开票日期
            m = re.search(r'开票日期[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)', text)
            if m:
                date_str = m.group(1)
                result["invoice_date"] = date_str.replace("年", "-").replace("月", "-").replace("日", "")

            # 提取销售方
            m = re.search(r'销售方[：:]\s*([^\s]+)', text)
            if m:
                result["seller_name"] = m.group(1)

            # 提取购买方
            m = re.search(r'购买方[：:]\s*([^\s]+)', text)
            if m:
                result["buyer_name"] = m.group(1)

            # 提取物料明细
            items = []
            item_pattern = r'(\d+)\s+(MAT-[\w-]+)\s+([^\s]+(?:\s+[^\s]+)*)\s+([^\s]+)\s+(\w+)\s+(\d+)\s+¥?([\d,]+\.?\d*)\s+¥?([\d,]+\.?\d*)'
            for m in re.finditer(item_pattern, text):
                items.append({
                    "name": m.group(3).strip(),
                    "spec": m.group(4),
                    "unit": m.group(5),
                    "quantity": int(m.group(6)),
                    "unit_price": float(m.group(7).replace(",", "")),
                })
            result["items"] = items

            # 提取金额合计
            m = re.search(r'金额合计[：:]\s*¥?([\d,]+\.?\d*)', text)
            if m:
                result["total_amount"] = float(m.group(1).replace(",", ""))

            # 提取总数量
            if items:
                result["total_quantity"] = sum(item["quantity"] for item in items)

        logger.info(f"HTML解析完成: {doc_type}, 提取字段 {len(result)}个")
        return result


# 全局单例
vlm_client = VLMClient()
