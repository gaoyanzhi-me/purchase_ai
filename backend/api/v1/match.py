# backend/api/v1/match.py

import json
from fastapi import APIRouter, UploadFile, File, Depends, Form
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user, get_db
from backend.service.match_service import match_service

router = APIRouter(prefix="/match", tags=["三单匹配"])


@router.post("/upload")
async def match_upload(
    po_file: UploadFile = File(..., description="采购订单文件（pdf/jpg/png）"),
    receipt_file: UploadFile = File(..., description="入库单文件（pdf/jpg/png）"),
    invoice_file: UploadFile = File(..., description="发票文件（pdf/jpg/png）"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """三单匹配 — 上传三份文件并执行匹配

    接受三份非结构化文件（采购订单 + 入库单 + 发票），
    Qwen-VL 提取字段 → 四维比对 → DB 持久化 → PDF 报告。

    Returns:
        batch_no, match_level, overall_score, discrepancies, report_url
    """
    # 读取三份文件
    files = {}
    for field, doc_type, file_obj in [
        ("po_file", "purchase_order", po_file),
        ("receipt_file", "receipt", receipt_file),
        ("invoice_file", "invoice", invoice_file),
    ]:
        content = await file_obj.read()
        filename = file_obj.filename or f"{doc_type}.pdf"
        if not content:
            raise ValueError(f"文件不能为空: {filename}")
        files[doc_type] = (content, filename)

    try:
        result = await match_service.execute_batch(
            db=db,
            files=files,
            user_id=int(current_user["user_id"]),
        )

        await db.commit()

        return {
            "code": 0,
            "message": "匹配完成",
            "data": {
                "batch_no": result["batch_no"],
                "status": result["status"],
                "match_level": result["match_level"],
                "severity": result["severity"],
                "overall_score": result["overall_score"],
                "discrepancy_count": result["discrepancy_count"],
                "report_url": result["report_url"],
                "suggested_actions": [
                    a for a in [
                        "[严重] 数量不匹配" if result.get("po_fields", {}).get("total_quantity") != result.get("invoice_fields", {}).get("total_quantity") else "",
                        "[严重] 金额不匹配" if result.get("po_fields", {}).get("total_amount") != result.get("invoice_fields", {}).get("total_amount") else "",
                    ] if a
                ],
            },
        }

    except Exception as e:
        await db.rollback()
        logger.error(f"三单匹配失败: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "code": "5001",
                "message": f"匹配处理失败: {str(e)}",
            },
        )


@router.get("/history")
async def match_history(
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取用户的匹配历史列表"""
    from backend.repository.match_batch_repo import MatchBatchRepo

    repo = MatchBatchRepo(db)
    batches = await repo.list_by_user(
        user_id=int(current_user["user_id"]),
        limit=page_size,
        offset=(page - 1) * page_size,
    )

    items = []
    for b in batches:
        items.append({
            "id": b.id,
            "batch_no": b.batch_no,
            "status": b.status.value if b.status else "",
            "match_level": b.match_level,
            "overall_score": b.overall_score,
            "report_url": b.report_file_url,
            "created_at": b.created_at.isoformat() if b.created_at else "",
        })

    return {
        "code": 0,
        "data": {
            "items": items,
            "total": len(items),
            "page": page,
            "page_size": page_size,
        },
    }


@router.get("/detail/{batch_no}")
async def match_detail(
    batch_no: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取某批次的完整匹配详情（含三份文档字段 + 差异明细）"""
    from backend.repository.match_batch_repo import (
        MatchBatchRepo, MatchDocumentRepo, MatchDiscrepancyRepo,
    )

    batch_repo = MatchBatchRepo(db)
    batch = await batch_repo.get_by_batch_no(batch_no)

    if not batch:
        return JSONResponse(status_code=404, content={"code": "4004", "message": "批次不存在"})

    if batch.user_id != int(current_user["user_id"]):
        return JSONResponse(status_code=403, content={"code": "4003", "message": "无权访问"})

    # 文档字段
    doc_repo = MatchDocumentRepo(db)
    docs = await doc_repo.list_by_batch(batch.id)
    documents = {}
    for d in docs:
        documents[d.doc_type] = {
            "file_name": d.file_name,
            "doc_no": d.doc_no,
            "doc_date": d.doc_date,
            "supplier_name": d.supplier_name,
            "total_amount": d.total_amount,
            "total_quantity": d.total_quantity,
            "extracted_fields": d.extracted_fields,
        }

    # 差异明细
    disc_repo = MatchDiscrepancyRepo(db)
    discs = await disc_repo.list_by_batch(batch.id)
    discrepancies = []
    for d in discs:
        discrepancies.append({
            "dimension": d.dimension,
            "severity": d.severity,
            "description": d.description,
            "detail": d.detail,
        })

    return {
        "code": 0,
        "data": {
            "batch_no": batch.batch_no,
            "status": batch.status.value if batch.status else "",
            "match_level": batch.match_level,
            "severity": batch.severity,
            "overall_score": batch.overall_score,
            "report_url": batch.report_file_url,
            "documents": documents,
            "discrepancies": discrepancies,
            "created_at": batch.created_at.isoformat() if batch.created_at else "",
        },
    }
