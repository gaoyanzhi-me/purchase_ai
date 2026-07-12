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

    # 单次会话最大匹配次数
    MAX_MATCHES_PER_SESSION = 5

    async def execute_batch(
        self,
        db: AsyncSession,
        files: Dict[str, tuple],  # {"contract": (bytes, filename), ...}
        user_id: int,
        session_id: str = None,
    ) -> Dict[str, Any]:
        """执行完整的匹配批次流程

        Args:
            db: 数据库会话
            files: {doc_type: (file_bytes, original_filename)} 三份文件
            user_id: 用户 ID
            session_id: 关联的会话ID

        Returns:
            {"batch_no": "...", "status": "completed", "match_level": "...", ...}

        Raises:
            ValueError: 当会话匹配次数超过限制时
        """
        batch_repo = MatchBatchRepo(db)
        doc_repo = MatchDocumentRepo(db)
        disc_repo = MatchDiscrepancyRepo(db)

        # 0. 检查会话匹配次数限制
        if session_id:
            existing_batches = await batch_repo.list_by_session_id(session_id)
            if len(existing_batches) >= self.MAX_MATCHES_PER_SESSION:
                raise ValueError(f"单次会话最多进行{self.MAX_MATCHES_PER_SESSION}次匹配，当前已达上限")

        # 1. 创建批次记录
        batch = MatchBatch(user_id=user_id, session_id=session_id, status=MatchStatus.PENDING)
        batch = await batch_repo.create(batch)
        await db.flush()
        batch_no = batch.batch_no
        logger.info(f"创建匹配批次: {batch_no}, session: {session_id}")

        try:
            # 2. 上传文件到 MinIO（match_sessions/session_id/batch_no/）
            await batch_repo.update_status(batch.id, MatchStatus.PARSING.value)

            # 存储路径：match_sessions/{session_id}/{batch_no}/
            session_folder = session_id or "anonymous"

            # 2.1 先识别并验证文件类型
            files = await self._identify_and_validate_files(files)

            for doc_type in self.DOC_TYPES:
                if doc_type in files:
                    file_bytes, filename = files[doc_type]
                    # 使用 session_id/batch_no/原文件名 作为 MinIO 对象名
                    object_path = f"match_sessions/{session_folder}/{batch_no}/{filename}"

                    minio_client.upload(object_path, file_bytes, self._get_content_type(self._get_ext(filename)))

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
                        total_amount=self._parse_amount(fields.get("total_amount")),
                        total_quantity=self._safe_float(fields, "total_quantity", "quantity"),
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

            # 5. 生成详细报告内容
            detailed_report = self._generate_detailed_report(
                match_result, discrepancies, suggested_actions,
                contract, po, invoice
            )

            # 6. 生成 PDF/HTML 报告 → MinIO
            report_path = pdf_generator.generate(
                match_result=match_result,
                discrepancies=discrepancies,
                suggested_actions=suggested_actions,
                po_info=contract,      # 合同信息
                receipt_info=po,       # 订单信息
                invoice_info=invoice,  # 发票信息
            )

            # 上传报告到 MinIO（match_sessions/session_id/batch_no/report.html）
            report_ext = os.path.splitext(report_path)[1]
            report_object = f"match_sessions/{session_folder}/{batch_no}/report{report_ext}"
            with open(report_path, "rb") as f:
                content_type = "application/pdf" if report_ext == ".pdf" else "text/html"
                minio_client.upload(report_object, f.read(), content_type)

            # 上传完成后删除本地临时文件
            try:
                os.remove(report_path)
            except OSError:
                pass

            batch.report_file_path = report_object
            batch.report_file_url = minio_client.get_url(report_object)
            batch.report_content = detailed_report
            batch.status = MatchStatus.COMPLETED

            await db.flush()

            logger.info(f"批次 {batch_no} 匹配完成: {batch.match_level} ({float(batch.overall_score or 0):.1%})")

            return {
                "batch_no": batch_no,
                "status": "completed",
                "match_level": batch.match_level,
                "severity": batch.severity,
                "overall_score": batch.overall_score,
                "discrepancy_count": len(discrepancies),
                "report_url": batch.report_file_url,
                "detailed_report": detailed_report,
                "contract_fields": contract,
                "po_fields": po,
                "invoice_fields": invoice,
            }

        except Exception as e:
            import traceback
            logger.error(f"批次 {batch_no} 处理失败: {e}\n{traceback.format_exc()}")
            batch.status = MatchStatus.FAILED
            batch.error_message = str(e)
            await db.flush()
            raise

    async def delete_session_data(
        self,
        db: AsyncSession,
        session_id: str,
    ) -> int:
        """删除匹配会话的所有数据（数据库记录 + MinIO 文件）

        Args:
            db: 数据库会话
            session_id: 会话ID

        Returns:
            删除的批次数
        """
        batch_repo = MatchBatchRepo(db)

        # 查询该 session 下的所有批次
        batches = await batch_repo.list_by_session_id(session_id)

        if not batches:
            logger.info(f"session {session_id} 无匹配记录")
            return 0

        # 删除 MinIO 文件夹（match_sessions/{session_id}/）
        folder_path = f"match_sessions/{session_id}/"
        try:
            deleted_count = minio_client.delete_folder(folder_path)
            logger.info(f"已删除 MinIO 文件夹: {folder_path} ({deleted_count} 个文件)")
        except Exception as e:
            logger.warning(f"删除 MinIO 文件夹失败: {e}")

        # 删除数据库记录（级联删除会自动处理 match_document 和 match_discrepancy）
        count = 0
        for batch in batches:
            await batch_repo.delete(batch.id)
            count += 1

        await db.flush()
        logger.info(f"已删除 session {session_id} 的 {count} 条匹配记录")
        return count

    # ── 文件类型识别与验证 ─────────────────────────────────

    async def _identify_and_validate_files(
        self,
        files: Dict[str, tuple],  # {"contract": (bytes, filename), ...}
    ) -> Dict[str, tuple]:
        """识别并验证三份文件的类型

        逻辑：
        1. 对每份文件调用 VLM 识别文档类型
        2. 如果三份文件都能识别为 contract/purchase_order/invoice（只是顺序不对）→ 自动重映射
        3. 如果有文件不属于三单范围（unknown）或存在重复类型 → 抛出 ValueError

        Args:
            files: 原始 files dict，key 为用户上传时的槽位名

        Returns:
            重映射后的 files dict，key 为正确的 doc_type

        Raises:
            ValueError: 文件类型验证失败时
        """
        # 按用户上传槽位顺序记录文件信息
        slot_names = {"contract": "合同", "purchase_order": "采购订单", "invoice": "发票"}
        slot_order = ["contract", "purchase_order", "invoice"]

        # 收集要识别的文件（保持顺序）
        files_to_identify = []
        for slot in slot_order:
            if slot in files:
                file_bytes, filename = files[slot]
                files_to_identify.append((slot, filename, file_bytes))

        if len(files_to_identify) != 3:
            raise ValueError("必须上传三份文件")

        # 将文件写入临时文件供 VLM 识别
        import tempfile
        temp_files = []
        for slot, filename, file_bytes in files_to_identify:
            ext = self._get_ext(filename)
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=ext)
            os.close(tmp_fd)
            with open(tmp_path, "wb") as f:
                f.write(file_bytes)
            temp_files.append((slot, filename, file_bytes, tmp_path))

        try:
            # 并发识别三份文件的类型
            import asyncio
            identify_tasks = []
            for slot, filename, file_bytes, tmp_path in temp_files:
                identify_tasks.append(vlm_client.identify_document_type(tmp_path))

            identify_results = await asyncio.gather(*identify_tasks, return_exceptions=True)

            # 解析识别结果
            identified = []  # [(slot, filename, file_bytes, identified_type, confidence, reason)]
            for i, (slot, filename, file_bytes, tmp_path) in enumerate(temp_files):
                result = identify_results[i]
                if isinstance(result, Exception):
                    logger.warning(f"[类型识别] 文件 {filename} 识别异常: {result}")
                    identified.append((slot, filename, file_bytes, "unknown", 0, str(result)))
                else:
                    identified.append((
                        slot, filename, file_bytes,
                        result["doc_type"], result["confidence"], result["reason"],
                    ))

            # 检查识别结果
            found_types = set()
            type_mapping = {}  # doc_type -> (slot, filename, file_bytes)
            errors = []

            for slot, filename, file_bytes, doc_type, confidence, reason in identified:
                slot_label = slot_names.get(slot, slot)
                logger.info(
                    f"[类型识别] 槽位[{slot_label}] 文件:{filename} → "
                    f"识别为:{doc_type} (置信度:{confidence:.0%}) 依据:{reason}"
                )

                if doc_type == "unknown":
                    type_label_map = {
                        "contract": "合同", "purchase_order": "采购订单", "invoice": "发票",
                    }
                    errors.append(
                        f"您上传的「{slot_label}」文件（{filename}）"
                        f"不属于合同/采购订单/发票，识别结果为未知类型"
                        f"（{reason}）"
                    )
                elif doc_type in found_types:
                    errors.append(
                        f"您上传的「{slot_label}」文件（{filename}）"
                        f"识别为{slot_names.get(doc_type, doc_type)}，"
                        f"但该类型已有其他文件匹配"
                    )
                else:
                    found_types.add(doc_type)
                    type_mapping[doc_type] = (slot, filename, file_bytes)

            # 如果有错误，抛出
            if errors:
                error_detail = "文件类型验证失败：\n" + "\n".join(f"• {e}" for e in errors)
                raise ValueError(error_detail)

            # 检查是否三种类型都齐全
            required_types = {"contract", "purchase_order", "invoice"}
            missing_types = required_types - found_types
            if missing_types:
                missing_labels = [slot_names.get(t, t) for t in missing_types]
                raise ValueError(f"缺少以下类型的文件：{', '.join(missing_labels)}")

            # 检查是否需要重映射
            remapped = {}
            need_remap = False
            for doc_type in slot_order:
                orig_slot, filename, file_bytes = type_mapping[doc_type]
                remapped[doc_type] = (file_bytes, filename)
                if orig_slot != doc_type:
                    need_remap = True

            if need_remap:
                remap_details = []
                for doc_type in slot_order:
                    orig_slot, filename, _ = type_mapping[doc_type]
                    if orig_slot != doc_type:
                        remap_details.append(
                            f"{filename}: {slot_names[orig_slot]} → {slot_names[doc_type]}"
                        )
                logger.info(f"[类型识别] 文件自动重映射: {'; '.join(remap_details)}")

            return remapped

        finally:
            # 清理临时文件
            for _, _, _, tmp_path in temp_files:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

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
            item_qty = self._parse_amount(item.get("quantity"))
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

    def _generate_detailed_report(
        self,
        match_result: Dict[str, Any],
        discrepancies: List[Dict[str, Any]],
        suggested_actions: List[str],
        contract: Dict[str, Any],
        po: Dict[str, Any],
        invoice: Dict[str, Any],
    ) -> str:
        """生成详细的匹配报告（Markdown格式）"""
        overall_score = match_result.get("overall_score", 0)
        match_level = match_result.get("match_level", "未知")
        severity = match_result.get("severity", "OK")
        dimensions = match_result.get("dimensions", {})

        # 状态图标
        status_icon = {"ok": "[OK]", "warning": "[!]", "critical": "[X]"}.get(severity.upper(), "[?]")

        lines = []
        lines.append("# 三单匹配报告")
        lines.append("")
        lines.append(f"## 匹配结果：{status_icon} {match_level}")
        overall_score = self._parse_amount(overall_score)
        lines.append(f"- **综合得分**：{overall_score:.1%}")
        lines.append(f"- **差异等级**：{severity}")
        lines.append(f"- **差异数量**：{len(discrepancies)}项")
        lines.append("")

        # 三方数据概览
        lines.append("## 三方数据概览")
        lines.append("")
        lines.append("| 单据类型 | 编号 | 日期 | 供应商 | 总金额 |")
        lines.append("|---------|------|------|--------|--------|")

        contract_no = contract.get("contract_no", "-")
        contract_date = contract.get("contract_start_date", "-")
        contract_supplier = contract.get("supplier_name", "-")
        contract_amount = self._parse_amount(contract.get("total_amount"))
        lines.append(f"| 合同 | {contract_no} | {contract_date} | {contract_supplier} | ¥{contract_amount:,.2f} |")

        po_no = po.get("order_no", "-")
        po_date = po.get("order_date", "-")
        po_supplier = po.get("supplier_name", "-")
        po_amount = self._parse_amount(po.get("total_amount"))
        lines.append(f"| 采购订单 | {po_no} | {po_date} | {po_supplier} | ¥{po_amount:,.2f} |")

        inv_no = invoice.get("invoice_no", "-")
        inv_date = invoice.get("invoice_date", "-")
        inv_supplier = invoice.get("seller_name") or invoice.get("supplier_name", "-")
        inv_amount = self._parse_amount(invoice.get("total_amount"))
        lines.append(f"| 发票 | {inv_no} | {inv_date} | {inv_supplier} | ¥{inv_amount:,.2f} |")
        lines.append("")

        # 各维度评分详情
        lines.append("## 各维度匹配详情")
        lines.append("")

        dim_names = {"price": "价格匹配", "quantity": "数量匹配", "items": "物料匹配", "dates": "日期匹配"}
        dim_weights = {"price": 0.35, "quantity": 0.25, "items": 0.25, "dates": 0.15}

        for dim_key, dim_name in dim_names.items():
            dim_data = dimensions.get(dim_key, {})
            score = dim_data.get("score", 0)
            status = dim_data.get("status", "unknown")
            weight = dim_weights.get(dim_key, 0)

            icon = {"ok": "[OK]", "warning": "[!]", "critical": "[X]"}.get(status, "[?]")
            lines.append(f"### {icon} {dim_name}（权重{weight:.0%}）")
            lines.append(f"- **得分**：{score:.0%}")
            lines.append(f"- **状态**：{status}")

            # 详细说明
            if status == "ok":
                lines.append(f"- **结论**：{dim_name}正常，三方数据一致")
            elif status == "warning":
                lines.append(f"- **结论**：{dim_name}存在偏差，建议复核")
            else:
                lines.append(f"- **结论**：{dim_name}不合规，需人工审核")

            lines.append("")

        # 差异明细
        if discrepancies:
            lines.append("## 差异明细")
            lines.append("")

            for i, d in enumerate(discrepancies, 1):
                dimension = d.get("dimension", "")
                severity = d.get("severity", "")
                detail = d.get("detail", "")

                icon = {"critical": "[X]", "warning": "[!]"}.get(severity, "[i]")
                lines.append(f"### {icon} 差异{i}：{dimension}")
                lines.append(f"- **严重程度**：{severity}")
                lines.append(f"- **问题描述**：{detail}")

                # 显示具体差异数据
                if "issues" in d:
                    lines.append("- **具体问题**：")
                    for issue in d["issues"]:
                        if isinstance(issue, dict):
                            item = issue.get("item", "")
                            source = issue.get("source", "")
                            if "deviation" in issue:
                                deviation = self._parse_amount(issue.get("deviation"))
                                lines.append(f"  - {item}（{source}）：偏差 {deviation:.1%}")
                            elif "po_qty" in issue:
                                lines.append(f"  - {item}：PO数量 {issue['po_qty']}，合同上限 {issue.get('contract_limit', '-')}")

                if "exceeded_items" in d:
                    lines.append("- **超量物料**：")
                    for item in d["exceeded_items"]:
                        lines.append(f"  - {item.get('item', '')}：订单 {item.get('po_qty', 0)}，上限 {item.get('contract_limit', 0)}")

                if "extra_items" in d:
                    lines.append("- **合同外物料**：")
                    for item in d["extra_items"]:
                        lines.append(f"  - {item}")

                lines.append("")
        else:
            lines.append("## 差异明细")
            lines.append("")
            lines.append("[OK] 无差异，三方数据完全一致")
            lines.append("")

        # 建议操作
        if suggested_actions:
            lines.append("## 建议操作")
            lines.append("")
            for action in suggested_actions:
                lines.append(f"- {action}")
            lines.append("")

        # 匹配正确的部分
        lines.append("## 匹配正确的维度")
        lines.append("")
        ok_dims = [dim_names.get(k, k) for k, v in dimensions.items() if v.get("status") == "ok"]
        if ok_dims:
            for dim in ok_dims:
                lines.append(f"- [OK] {dim}")
        else:
            lines.append("- 无")
        lines.append("")

        return "\n".join(lines)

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
            po_price = self._parse_amount(item.get("unit_price"))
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
            inv_price = self._parse_amount(item.get("unit_price"))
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
            price = MatchService._parse_amount(item.get("unit_price") or item.get("contract_price"))
            if name and price > 0:
                price_map[name] = price
        return price_map

    @staticmethod
    def _get_item_qty_map(items: list) -> Dict[str, float]:
        """获取物料数量映射 {item_name: quantity}"""
        qty_map = {}
        for item in items:
            name = item.get("item_name") or item.get("name", "")
            qty = MatchService._parse_amount(item.get("quantity") or item.get("contract_qty"))
            if name and qty > 0:
                qty_map[name] = qty
        return qty_map

    @staticmethod
    def _safe_float(data: Dict[str, Any], *keys: str) -> float:
        for key in keys:
            val = data.get(key)
            if val is not None:
                try:
                    # 处理带逗号、货币符号的字符串，如 "1,234.56" "¥1234.56"
                    if isinstance(val, str):
                        val = val.replace(",", "").replace("¥", "").replace("$", "").replace("￥", "").strip()
                        if not val:
                            continue
                    return float(val)
                except (ValueError, TypeError):
                    continue
        return 0.0

    @staticmethod
    def _parse_amount(val) -> float:
        """安全解析金额值，处理带逗号/货币符号的字符串"""
        if val is None:
            return 0.0
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            val = val.replace(",", "").replace("¥", "").replace("$", "").replace("￥", "").strip()
            try:
                return float(val) if val else 0.0
            except (ValueError, TypeError):
                return 0.0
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
