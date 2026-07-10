# backend/service/match_service.py

import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.minio_client import minio_client
from backend.ai.qwenvl_client import qwenvl_client
from backend.utils.pdf_generator import pdf_generator
from backend.model.match_batch import MatchBatch, MatchDocument, MatchDiscrepancy, MatchStatus
from backend.repository.match_batch_repo import (
    MatchBatchRepo, MatchDocumentRepo, MatchDiscrepancyRepo,
)


class MatchService:
    """三单匹配编排服务

    流程：
    1. 上传三份文件到 MinIO（按批次 ID 分文件夹）
    2. 创建批次记录 → DB
    3. Qwen-VL 依次解析三份文件 → 存 DB
    4. 四维比对引擎 → 存 DB
    5. 生成 PDF 报告 → MinIO → 存 DB
    6. 返回批次结果
    """

    DOC_TYPES = ["purchase_order", "receipt", "invoice"]
    DOC_LABELS = {"purchase_order": "采购订单", "receipt": "入库单", "invoice": "发票"}
    MATCH_WEIGHTS = {"quantity": 0.30, "amount": 0.30, "items": 0.25, "dates": 0.15}
    DOC_LABELS = {"purchase_order": "采购订单", "receipt": "入库单", "invoice": "发票"}

    async def execute_batch(
        self,
        db: AsyncSession,
        files: Dict[str, tuple],  # {"purchase_order": (bytes, filename), ...}
        user_id: int,
    ) -> Dict[str, Any]:
        """执行完整的匹配批次流程

        Args:
            db: 数据库会话
            files: {doc_type: (file_bytes, original_filename)} 三份文件
            user_id: 用户 ID

        Returns:
            {"batch_no": "...", "status": "completed", "match_level": "...", ...}
        """
        batch_repo = MatchBatchRepo(db)
        doc_repo = MatchDocumentRepo(db)
        disc_repo = MatchDiscrepancyRepo(db)

        # 1. 创建批次记录
        batch = MatchBatch(user_id=user_id, status=MatchStatus.PENDING)
        batch = await batch_repo.create(batch)
        await db.flush()
        batch_no = batch.batch_no
        logger.info(f"创建匹配批次: {batch_no}")

        try:
            # 2. 上传文件到 MinIO（按批次ID 建立文件夹）
            await batch_repo.update_status(batch.id, MatchStatus.PARSING.value)

            for doc_type in self.DOC_TYPES:
                if doc_type in files:
                    file_bytes, filename = files[doc_type]
                    ext = self._get_ext(filename)
                    object_path = f"match_batches/{batch_no}/{doc_type}{ext}"

                    minio_client.upload(object_path, file_bytes, self._get_content_type(ext))

                    # 更新批次记录的文件路径
                    setattr(batch, f"{doc_type}_file_path", object_path)
                    setattr(batch, f"{doc_type}_file_name", filename)
                    logger.info(f"MinIO 上传: {object_path}")

            await db.flush()

            # 3. Qwen-VL 解析三份文件
            docs_parsed: Dict[str, Dict[str, Any]] = {}

            for doc_type in self.DOC_TYPES:
                file_path = getattr(batch, f"{doc_type}_file_path", None)
                if not file_path:
                    logger.warning(f"批次 {batch_no} 缺少文件: {doc_type}")
                    continue

                try:
                    logger.info(f"Qwen-VL 解析: {doc_type} ← {file_path}")
                    fields = await qwenvl_client.parse_document(file_path, doc_type)
                    docs_parsed[doc_type] = fields

                    # 创建文档记录
                    doc = MatchDocument(
                        batch_id=batch.id,
                        doc_type=doc_type,
                        file_name=getattr(batch, f"{doc_type}_file_name"),
                        file_path=file_path,
                        extracted_fields=fields,
                        extraction_confidence=0.9,
                        doc_no=fields.get(self._get_no_field(doc_type), ""),
                        doc_date=fields.get(self._get_date_field(doc_type), ""),
                        supplier_name=fields.get("supplier_name", ""),
                        buyer_name=fields.get("buyer_name", ""),
                        total_amount=float(fields.get("total_amount", 0) or 0),
                        total_quantity=float(
                            fields.get("total_quantity", 0) or 0
                        ),
                        items_json=fields.get("items", []),
                    )
                    await doc_repo.create(doc)
                    logger.info(f"文档记录已保存: {doc_type} ({len(fields)} 字段)")

                except Exception as e:
                    logger.error(f"Qwen-VL 解析失败 ({doc_type}): {e}")
                    docs_parsed[doc_type] = {"error": str(e)}

            await db.flush()

            # 4. 四维比对引擎
            await batch_repo.update_status(batch.id, MatchStatus.COMPARING.value)

            po = docs_parsed.get("purchase_order", {})
            receipt = docs_parsed.get("receipt", {})
            invoice = docs_parsed.get("invoice", {})

            match_result, discrepancies, suggested_actions = self._compare(
                po, receipt, invoice,
            )

            # 保存差异记录
            for d in discrepancies:
                disc = MatchDiscrepancy(
                    batch_id=batch.id,
                    dimension=d.get("dimension", ""),
                    severity=d.get("severity", "warning"),
                    description=str(d.get("tolerance", "") or d),
                    detail=d,
                )
                await disc_repo.create(disc)

            # 更新批次结果
            batch.match_level = match_result["match_level"]
            batch.severity = match_result["severity"]
            batch.overall_score = match_result["overall_score"]

            await db.flush()

            # 5. 生成 PDF 报告 → MinIO
            report_path = pdf_generator.generate(
                match_result=match_result,
                discrepancies=discrepancies,
                suggested_actions=suggested_actions,
                po_info=po,
                receipt_info=receipt,
                invoice_info=invoice,
            )

            # 上传 PDF 到 MinIO
            report_object = f"match_batches/{batch_no}/report.pdf"
            with open(report_path, "rb") as f:
                minio_client.upload(report_object, f.read(), "application/pdf")

            batch.report_file_path = report_object
            batch.report_file_url = minio_client.get_url(report_object)
            batch.status = MatchStatus.COMPLETED

            await db.flush()

            logger.info(f"批次 {batch_no} 匹配完成: {batch.match_level} ({batch.overall_score:.1%})")

            return {
                "batch_no": batch_no,
                "status": "completed",
                "match_level": batch.match_level,
                "severity": batch.severity,
                "overall_score": batch.overall_score,
                "discrepancy_count": len(discrepancies),
                "report_url": batch.report_file_url,
                "po_fields": po,
                "receipt_fields": receipt,
                "invoice_fields": invoice,
            }

        except Exception as e:
            logger.error(f"批次 {batch_no} 处理失败: {e}")
            batch.status = MatchStatus.FAILED
            batch.error_message = str(e)
            await db.flush()
            raise

    # ── 比对引擎 ─────────────────────────────────────────────

    def _compare(
        self,
        po: Dict[str, Any],
        receipt: Dict[str, Any],
        invoice: Dict[str, Any],
    ) -> tuple:
        """四维比对引擎（与 Graph 引擎同逻辑）"""
        discrepancies: List[Dict[str, Any]] = []
        dim_results: Dict[str, Any] = {}

        # 数量
        po_qty = self._safe_float(po, "total_quantity", "quantity")
        rec_qty = self._safe_float(receipt, "total_quantity", "quantity")
        inv_qty = self._safe_float(invoice, "total_quantity", "quantity")
        qty_diff = max(self._ratio_diff(po_qty, rec_qty), self._ratio_diff(rec_qty, inv_qty))
        if qty_diff <= 0.05:
            dim_results["quantity"] = {"status": "ok", "score": 1.0}
        elif qty_diff <= 0.10:
            dim_results["quantity"] = {"status": "warning", "score": 0.7}
            discrepancies.append({
                "dimension": "数量", "severity": "warning",
                "po_qty": po_qty, "receipt_qty": rec_qty, "invoice_qty": inv_qty,
                "tolerance": f"{qty_diff:.1%}",
            })
        else:
            dim_results["quantity"] = {"status": "critical", "score": 0.0}
            discrepancies.append({
                "dimension": "数量", "severity": "critical",
                "po_qty": po_qty, "receipt_qty": rec_qty, "invoice_qty": inv_qty,
                "tolerance": f"{qty_diff:.1%}",
            })

        # 金额
        po_amt = self._safe_float(po, "total_amount")
        rec_amt = self._safe_float(receipt, "total_amount")
        inv_amt = self._safe_float(invoice, "total_amount", "amount")
        amt_diff = max(self._ratio_diff(po_amt, rec_amt), self._ratio_diff(rec_amt, inv_amt))
        if amt_diff <= 0.01 and abs(po_amt - rec_amt) <= 100:
            dim_results["amount"] = {"status": "ok", "score": 1.0}
        elif amt_diff <= 0.05:
            dim_results["amount"] = {"status": "warning", "score": 0.6}
        else:
            dim_results["amount"] = {"status": "critical", "score": 0.0}
        if amt_diff > 0.01:
            discrepancies.append({
                "dimension": "金额", "severity": dim_results["amount"]["status"],
                "po_amount": po_amt, "receipt_amount": rec_amt, "invoice_amount": inv_amt,
                "tolerance": f"{amt_diff:.1%}",
            })

        # 物料
        po_codes = self._extract_item_codes(po.get("items", []))
        rec_codes = self._extract_item_codes(receipt.get("items", []))
        inv_codes = self._extract_item_codes(invoice.get("items", []))
        if po_codes and rec_codes and inv_codes:
            if po_codes == rec_codes == inv_codes:
                dim_results["items"] = {"status": "ok", "score": 1.0}
            else:
                dim_results["items"] = {"status": "critical", "score": 0.0}
                discrepancies.append({
                    "dimension": "物料", "severity": "critical",
                    "missing_in_receipt": list(po_codes - rec_codes),
                    "missing_in_invoice": list(rec_codes - inv_codes),
                })
        else:
            dim_results["items"] = {"status": "ok", "score": 1.0}

        # 日期
        po_dt = self._safe_str(po, "order_date", "date")
        rec_dt = self._safe_str(receipt, "receipt_date", "date")
        inv_dt = self._safe_str(invoice, "invoice_date", "date")
        issues = []
        if po_dt and rec_dt and rec_dt < po_dt:
            issues.append("入库日期早于PO日期")
        if rec_dt and inv_dt and inv_dt < rec_dt:
            issues.append("发票日期早于入库日期")
        if issues:
            dim_results["dates"] = {"status": "warning", "score": 0.5}
            discrepancies.append({
                "dimension": "日期", "severity": "warning",
                "po_date": po_dt, "receipt_date": rec_dt, "invoice_date": inv_dt,
                "issues": issues,
            })
        else:
            dim_results["dates"] = {"status": "ok", "score": 1.0}

        # 总分
        overall = sum(dim_results[d]["score"] * w for d, w in self.MATCH_WEIGHTS.items())
        if overall >= 0.95:
            match_level, severity = "完全匹配", "OK"
        elif overall >= 0.70:
            match_level, severity = "轻微差异", "Warning"
        elif overall >= 0.40:
            match_level, severity = "显著差异", "Critical"
        else:
            match_level, severity = "严重差异", "Critical"

        actions = []
        for d in discrepancies:
            if d.get("severity") == "critical":
                actions.append(f"[严重] {d['dimension']}不匹配，需人工审核")
            elif d.get("severity") == "warning":
                actions.append(f"[警告] {d['dimension']}偏差超阈值，建议复核")
        if not actions:
            actions.append("三方数据一致，可正常流转")

        return (
            {"overall_score": round(overall, 4), "match_level": match_level, "severity": severity, "dimensions": dim_results},
            discrepancies,
            actions,
        )

    # ── 工具方法 ─────────────────────────────────────────────

    @staticmethod
    def _safe_float(data: Dict[str, Any], *keys: str) -> float:
        for key in keys:
            val = data.get(key)
            if val is not None:
                try:
                    return float(val)
                except (ValueError, TypeError):
                    continue
        return 0.0

    @staticmethod
    def _safe_str(data: Dict[str, Any], *keys: str) -> str:
        for key in keys:
            val = data.get(key)
            if val:
                return str(val)
        return ""

    @staticmethod
    def _ratio_diff(a: float, b: float) -> float:
        if a == 0 and b == 0:
            return 0.0
        denominator = (abs(a) + abs(b)) / 2
        if denominator == 0:
            return 0.0
        return abs(a - b) / denominator

    @staticmethod
    def _extract_item_codes(items: list) -> set:
        if not items:
            return set()
        codes = set()
        for item in items:
            code = item.get("material_code") or item.get("item_name") or item.get("name", "")
            if code:
                codes.add(str(code))
        return codes

    @staticmethod
    def _get_ext(filename: str) -> str:
        import os
        return os.path.splitext(filename)[1].lower() or ".pdf"

    @staticmethod
    def _get_content_type(ext: str) -> str:
        return {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".pdf": "application/pdf",
        }.get(ext, "application/octet-stream")

    @staticmethod
    def _get_no_field(doc_type: str) -> str:
        return {"purchase_order": "order_no", "receipt": "receipt_no", "invoice": "invoice_no"}.get(doc_type, "")

    @staticmethod
    def _get_date_field(doc_type: str) -> str:
        return {"purchase_order": "order_date", "receipt": "receipt_date", "invoice": "invoice_date"}.get(doc_type, "")


# 全局单例
match_service = MatchService()
