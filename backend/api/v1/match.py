# backend/api/v1/match.py

from fastapi import APIRouter, UploadFile, File, Form, Depends
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user, get_db
from backend.repository.match_batch_repo import (
    MatchBatchRepo, MatchDocumentRepo, MatchDiscrepancyRepo,
)
from backend.service.match_service import match_service

router = APIRouter(prefix="/match", tags=["三单匹配"])


@router.post("/upload")
async def match_upload(
    contract_file: UploadFile = File(..., description="合同文件（pdf/jpg/png）"),
    po_file: UploadFile = File(..., description="采购订单文件（pdf/jpg/png）"),
    invoice_file: UploadFile = File(..., description="发票文件（pdf/jpg/png）"),
    session_id: str = Form(None, description="会话ID（可选）"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """三单匹配 — 上传三份文件并执行匹配

    接受三份非结构化文件（合同 + 采购订单 + 发票），
    视觉模型提取字段 → 四维比对 → DB 持久化 → PDF 报告。

    Returns:
        batch_no, match_level, overall_score, discrepancies, report_url
    """
    # 读取三份文件
    files = {}
    for field, doc_type, file_obj in [
        ("contract_file", "contract", contract_file),
        ("po_file", "purchase_order", po_file),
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
            session_id=session_id,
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
                "detailed_report": result.get("detailed_report", ""),
                "suggested_actions": result.get("suggested_actions", []),
            },
        }

    except ValueError as e:
        await db.rollback()
        error_msg = str(e)
        # 文件类型验证失败使用不同错误码，便于前端区分展示
        if "文件类型验证失败" in error_msg or "不属于合同" in error_msg or "缺少以下类型的文件" in error_msg:
            logger.warning(f"三单匹配文件类型验证失败: {e}")
            return JSONResponse(
                status_code=400,
                content={
                    "code": "4002",
                    "message": error_msg,
                },
            )
        logger.warning(f"三单匹配业务限制: {e}")
        return JSONResponse(
            status_code=400,
            content={
                "code": "4001",
                "message": error_msg,
            },
        )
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
    session_id: str = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取用户的匹配历史列表"""

    repo = MatchBatchRepo(db)

    if session_id:
        # 按 session_id 获取匹配历史
        batches = await repo.list_by_session_id(session_id)
    else:
        # 获取用户所有匹配历史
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
            "session_id": b.session_id,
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
            "report_content": batch.report_content,
            "documents": documents,
            "discrepancies": discrepancies,
            "created_at": batch.created_at.isoformat() if batch.created_at else "",
        },
    }


@router.delete("/{batch_no}")
async def match_delete(
    batch_no: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """删除单个匹配记录（数据库 + MinIO 文件）"""

    batch_repo = MatchBatchRepo(db)
    batch = await batch_repo.get_by_batch_no(batch_no)

    if not batch:
        return JSONResponse(status_code=404, content={"code": "4004", "message": "批次不存在"})

    if batch.user_id != int(current_user["user_id"]):
        return JSONResponse(status_code=403, content={"code": "4003", "message": "无权访问"})

    try:
        # 删除 MinIO 文件夹（match_sessions/session_id/batch_no/）
        from backend.core.minio_client import minio_client

        # 构建批次文件夹路径
        session_folder = batch.session_id or "anonymous"
        batch_folder = f"match_sessions/{session_folder}/{batch_no}/"

        try:
            deleted_count = minio_client.delete_folder(batch_folder)
            logger.info(f"已删除 MinIO 文件夹: {batch_folder} ({deleted_count} 个文件)")
        except Exception as e:
            logger.warning(f"删除 MinIO 文件夹失败: {batch_folder}, {e}")

        # 删除数据库记录（级联删除 document 和 discrepancy）
        await batch_repo.delete(batch.id)
        await db.commit()

        logger.info(f"已删除匹配记录: {batch_no}")
        return {"code": 0, "message": "删除成功"}

    except Exception as e:
        await db.rollback()
        logger.error(f"删除匹配记录失败: {batch_no}, {e}")
        return JSONResponse(status_code=500, content={"code": "5001", "message": f"删除失败: {str(e)}"})
