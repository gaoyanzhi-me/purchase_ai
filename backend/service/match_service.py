# backend/service/match_service.py

import os
from typing import Dict, Any, List, Optional
from datetime import datetime

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.ai.vlm_client import vlm_client
from backend.core.minio_client import minio_client
from backend.model.match_batch import MatchBatch, MatchDocument, MatchDiscrepancy, MatchStatus
from backend.repository.match_batch_repo import (
    MatchBatchRepo, MatchDocumentRepo, MatchDiscrepancyRepo,
)
from backend.utils.pdf_generator import pdf_generator


class MatchService:
    """三单匹配编排服务（合同-订单-发票模式）

    流程：
    1. 上传三份文件到 MinIO（按批次 ID 分文件夹）
    2. 创建批次记录 → DB
    3. 视觉模型依次解析三份文件 → 存 DB
    4. 四维比对引擎 → 存 DB
    5. 生成 PDF 报告 → MinIO → 存 DB
    6. 返回批次结果
    """

    # 三单类型：合同、采购订单、发票
    DOC_TYPES = ["contract", "purchase_order", "invoice"]
    DOC_LABELS = {
        "contract": "合同",
        "purchase_order": "采购订单",
        "invoice": "发票",
    }

    # 匹配维度权重
    MATCH_WEIGHTS = {
        "price": 0.35,      # 价格匹配：PO/发票单价 vs 合同单价
        "quantity": 0.25,    # 数量匹配：PO数量 vs 发票数量，是否在合同范围内
        "items": 0.25,       # 物料匹配：PO/发票物料是否在合同清单内
        "dates": 0.15,       # 日期匹配：PO/发票日期是否在合同期内
    }

    async def execute_batch(
        self,
        db: AsyncSession,
        files: Dict[str, tuple],  # {"contract": (bytes, filename), ...}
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

            # 3. 视觉模型解析三份文件
            docs_parsed: Dict[str, Dict[str, Any]] = {}

            for doc_type in self.DOC_TYPES:
                file_path = getattr(batch, f"{doc_type}_file_path", None)
                if not file_path:
                    logger.warning(f"批次 {batch_no} 缺少文件: {doc_type}")
                    continue

                try:
                    logger.info(f"VLM 解析: {doc_type} ← {file_path}")
                    fields = await vlm_client.parse_document(file_path, doc_type)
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
                    logger.error(f"VLM 解析失败 ({doc_type}): {e}")
                    docs_parsed[doc_type] = {"error": str(e)}

            await db.flush()

            # 4. 四维比对引擎（合同-订单-发票模式）
            await batch_repo.update_status(batch.id, MatchStatus.COMPARING.value)

            contract = docs_parsed.get("contract", {})
            po = docs_parsed.get("purchase_order", {})
            invoice = docs_parsed.get("invoice", {})

            match_result, discrepancies, suggested_actions = self._compare(
                contract, po, invoice,
            )

            # 保存差异记录
            for d in discrepancies:
                disc = MatchDiscrepancy(
                    batch_id=batch.id,
                    dimension=d.get("dimension", ""),
                    severity=d.get("severity", "warning"),
                    description=str(d.get("detail", "") or d),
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
                po_info=contract,      # 合同信息
                receipt_info=po,       # 订单信息
                invoice_info=invoice,  # 发票信息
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
                "contract_fields": contract,
                "po_fields": po,
                "invoice_fields": invoice,
            }

        except Exception as e:
            logger.error(f"批次 {batch_no} 处理失败: {e}")
            batch.status = MatchStatus.FAILED
            batch.error_message = str(e)
            await db.flush()
            raise

    # ── 比对引擎（合同-订单-发票模式）────────────────────────

    def _compare(
        self,
        contract: Dict[str, Any],
        po: Dict[str, Any],
        invoice: Dict[str, Any],
    ) -> tuple:
        """四维比对引擎（合同-订单-发票模式）

        匹配维度：
        1. 价格匹配：PO/发票单价 vs 合同单价
        2. 数量匹配：PO数量 vs 发票数量，是否在合同范围内
        3. 物料匹配：PO/发票物料是否在合同清单内
        4. 日期匹配：PO/发票日期是否在合同期内
        """
        discrepancies: List[Dict[str, Any]] = []
        dim_results: Dict[str, Any] = {}

        # ── 维度1：价格匹配 ──
        # 检查PO单价和发票单价是否超过合同约定价格
        price_issues = self._check_price_compliance(contract, po, invoice)
        if not price_issues:
            dim_results["price"] = {"status": "ok", "score": 1.0}
        else:
            max_deviation = max(p.get("deviation", 0) for p in price_issues)
            if max_deviation <= 0.05:  # 偏差5%以内
                dim_results["price"] = {"status": "warning", "score": 0.6}
            else:
                dim_results["price"] = {"status": "critical", "score": 0.0}
            discrepancies.append({
                "dimension": "价格",
                "severity": dim_results["price"]["status"],
                "issues": price_issues,
                "detail": f"存在{len(price_issues)}项价格超出合同约定",
            })

        # ── 维度2：数量匹配 ──
        # 检查PO数量和发票数量是否一致，是否在合同范围内
        contract_qty_map = self._get_item_qty_map(contract.get("items", []))
        po_qty = self._safe_float(po, "total_quantity", "quantity")
        inv_qty = self._safe_float(invoice, "total_quantity", "quantity")

        # PO数量 vs 发票数量
        qty_diff = self._ratio_diff(po_qty, inv_qty)

        # 检查是否超过合同上限
        po_items = po.get("items", [])
        qty_exceeded = []
        for item in po_items:
            item_name = item.get("item_name") or item.get("name", "")
            item_qty = float(item.get("quantity", 0) or 0)
            contract_limit = contract_qty_map.get(item_name, 0)
            if contract_limit > 0 and item_qty > contract_limit:
                qty_exceeded.append({
                    "item": item_name,
                    "po_qty": item_qty,
                    "contract_limit": contract_limit,
                    "excess": item_qty - contract_limit,
                })

        if qty_diff <= 0.05 and not qty_exceeded:
            dim_results["quantity"] = {"status": "ok", "score": 1.0}
        elif qty_diff <= 0.10 or qty_exceeded:
            dim_results["quantity"] = {"status": "warning", "score": 0.6}
            if qty_diff > 0.05:
                discrepancies.append({
                    "dimension": "数量",
                    "severity": "warning",
                    "po_qty": po_qty,
                    "invoice_qty": inv_qty,
                    "detail": f"PO与发票数量差异{qty_diff:.1%}",
                })
            if qty_exceeded:
                discrepancies.append({
                    "dimension": "数量",
                    "severity": "warning",
                    "exceeded_items": qty_exceeded,
                    "detail": f"存在{len(qty_exceeded)}项超过合同数量上限",
                })
        else:
            dim_results["quantity"] = {"status": "critical", "score": 0.0}
            discrepancies.append({
                "dimension": "数量",
                "severity": "critical",
                "po_qty": po_qty,
                "invoice_qty": inv_qty,
                "detail": f"PO与发票数量差异{qty_diff:.1%}，超过10%阈值",
            })

        # ── 维度3：物料匹配 ──
        # 检查PO和发票的物料是否都在合同清单内
        contract_items = self._extract_item_codes(contract.get("items", []))
        po_items_set = self._extract_item_codes(po.get("items", []))
        inv_items_set = self._extract_item_codes(invoice.get("items", []))

        if contract_items:
            po_extra = po_items_set - contract_items
            inv_extra = inv_items_set - contract_items

            if not po_extra and not inv_extra:
                dim_results["items"] = {"status": "ok", "score": 1.0}
            else:
                dim_results["items"] = {"status": "critical", "score": 0.0}
                if po_extra:
                    discrepancies.append({
                        "dimension": "物料",
                        "severity": "critical",
                        "extra_items": list(po_extra),
                        "detail": f"订单包含{len(po_extra)}项合同外物料",
                    })
                if inv_extra:
                    discrepancies.append({
                        "dimension": "物料",
                        "severity": "critical",
                        "extra_items": list(inv_extra),
                        "detail": f"发票包含{len(inv_extra)}项合同外物料",
                    })
        else:
            dim_results["items"] = {"status": "ok", "score": 1.0}

        # ── 维度4：日期匹配 ──
        # 检查PO日期和发票日期是否在合同期内
        contract_start = self._safe_str(contract, "contract_start_date", "start_date")
        contract_end = self._safe_str(contract, "contract_end_date", "end_date")
        po_dt = self._safe_str(po, "order_date", "date")
        inv_dt = self._safe_str(invoice, "invoice_date", "date")

        date_issues = []
        if contract_start and contract_end:
            if po_dt and po_dt < contract_start:
                date_issues.append("订单日期早于合同开始日期")
            if po_dt and po_dt > contract_end:
                date_issues.append("订单日期晚于合同结束日期")
            if inv_dt and inv_dt < contract_start:
                date_issues.append("发票日期早于合同开始日期")
            if inv_dt and inv_dt > contract_end:
                date_issues.append("发票日期晚于合同结束日期")

        if po_dt and inv_dt and inv_dt < po_dt:
            date_issues.append("发票日期早于订单日期")

        if not date_issues:
            dim_results["dates"] = {"status": "ok", "score": 1.0}
        else:
            dim_results["dates"] = {"status": "warning", "score": 0.5}
            discrepancies.append({
                "dimension": "日期",
                "severity": "warning",
                "contract_start": contract_start,
                "contract_end": contract_end,
                "po_date": po_dt,
                "invoice_date": inv_dt,
                "issues": date_issues,
                "detail": "；".join(date_issues),
            })

        # ── 计算总分 ──
        overall = sum(dim_results[d]["score"] * w for d, w in self.MATCH_WEIGHTS.items())
        if overall >= 0.95:
            match_level, severity = "完全匹配", "OK"
        elif overall >= 0.70:
            match_level, severity = "轻微差异", "Warning"
        elif overall >= 0.40:
            match_level, severity = "显著差异", "Critical"
        else:
            match_level, severity = "严重差异", "Critical"

        # ── 生成建议 ──
        actions = []
        for d in discrepancies:
            if d.get("severity") == "critical":
                actions.append(f"[严重] {d['dimension']}不合规，需人工审核")
            elif d.get("severity") == "warning":
                actions.append(f"[警告] {d['dimension']}偏差超阈值，建议复核")
        if not actions:
            actions.append("三单数据一致，可正常流转")

        return (
            {"overall_score": round(overall, 4), "match_level": match_level, "severity": severity, "dimensions": dim_results},
            discrepancies,
            actions,
        )

    # ── 工具方法 ─────────────────────────────────────────────

    def _check_price_compliance(
        self,
        contract: Dict[str, Any],
        po: Dict[str, Any],
        invoice: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """检查价格合规性：PO/发票单价是否超过合同约定"""
        issues = []
        contract_price_map = self._get_item_price_map(contract.get("items", []))

        if not contract_price_map:
            return issues

        # 检查PO单价
        for item in po.get("items", []):
            item_name = item.get("item_name") or item.get("name", "")
            po_price = float(item.get("unit_price", 0) or 0)
            contract_price = contract_price_map.get(item_name, 0)

            if contract_price > 0 and po_price > contract_price:
                deviation = (po_price - contract_price) / contract_price
                issues.append({
                    "item": item_name,
                    "po_price": po_price,
                    "contract_price": contract_price,
                    "deviation": deviation,
                    "source": "采购订单",
                })

        # 检查发票单价
        for item in invoice.get("items", []):
            item_name = item.get("item_name") or item.get("name", "")
            inv_price = float(item.get("unit_price", 0) or 0)
            contract_price = contract_price_map.get(item_name, 0)

            if contract_price > 0 and inv_price > contract_price:
                deviation = (inv_price - contract_price) / contract_price
                issues.append({
                    "item": item_name,
                    "invoice_price": inv_price,
                    "contract_price": contract_price,
                    "deviation": deviation,
                    "source": "发票",
                })

        return issues

    @staticmethod
    def _get_item_price_map(items: list) -> Dict[str, float]:
        """获取物料单价映射 {item_name: unit_price}"""
        price_map = {}
        for item in items:
            name = item.get("item_name") or item.get("name", "")
            price = float(item.get("unit_price") or item.get("contract_price", 0) or 0)
            if name and price > 0:
                price_map[name] = price
        return price_map

    @staticmethod
    def _get_item_qty_map(items: list) -> Dict[str, float]:
        """获取物料数量映射 {item_name: quantity}"""
        qty_map = {}
        for item in items:
            name = item.get("item_name") or item.get("name", "")
            qty = float(item.get("quantity") or item.get("contract_qty", 0) or 0)
            if name and qty > 0:
                qty_map[name] = qty
        return qty_map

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
        return os.path.splitext(filename)[1].lower() or ".pdf"

    @staticmethod
    def _get_content_type(ext: str) -> str:
        return {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".pdf": "application/pdf",
        }.get(ext, "application/octet-stream")

    @staticmethod
    def _get_no_field(doc_type: str) -> str:
        return {
            "contract": "contract_no",
            "purchase_order": "order_no",
            "invoice": "invoice_no",
        }.get(doc_type, "")

    @staticmethod
    def _get_date_field(doc_type: str) -> str:
        return {
            "contract": "contract_start_date",
            "purchase_order": "order_date",
            "invoice": "invoice_date",
        }.get(doc_type, "")


# 全局单例
match_service = MatchService()
