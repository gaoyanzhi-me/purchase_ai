# backend/api/v1/upload.py

import os
import uuid
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, Depends
from loguru import logger

from backend.api.deps import get_current_user
from backend.core.minio_client import minio_client
from backend.dto.chat import FileUploadResponse
from backend.settings import settings

router = APIRouter(prefix="/upload", tags=["文件上传"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_UPLOAD_SIZE = settings.max_upload_size_mb * 1024 * 1024


@router.post("/file", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(..., description="上传文件（jpg/png/pdf）"),
    current_user: dict = Depends(get_current_user),
):
    """上传文件到 MinIO（用于三单匹配等场景）

    支持格式：jpg / jpeg / png / pdf
    最大大小：{max_size}MB（通过配置控制）
    """
    # 1. 校验文件扩展名
    filename = file.filename or "unknown"
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"不支持的文件类型: {ext}，仅支持 {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # 2. 读取文件内容
    content = await file.read()

    # 3. 校验大小
    file_size = len(content)
    if file_size > MAX_UPLOAD_SIZE:
        raise ValueError(
            f"文件过大: {file_size / 1024 / 1024:.1f}MB > {settings.max_upload_size_mb}MB"
        )

    # 4. 上传到 MinIO
    file_id = uuid.uuid4().hex[:16]
    date_prefix = datetime.now().strftime("%Y/%m/%d")
    object_name = f"{date_prefix}/{file_id}{ext}"

    # 推断 MIME 类型
    content_type_map = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png", ".pdf": "application/pdf",
    }
    content_type = content_type_map.get(ext, "application/octet-stream")

    minio_client.upload(
        object_name=object_name,
        data=content,
        content_type=content_type,
    )

    # MinIO 对象路径即为外部访问路径
    file_path = object_name

    logger.info(
        f"文件上传成功: {filename} → MinIO:{object_name} "
        f"({file_size / 1024:.1f}KB), user={current_user['user_id']}"
    )

    # 5. 推断文档类型
    doc_type = _infer_doc_type(filename)

    return FileUploadResponse(
        file_id=file_id,
        file_name=filename,
        file_size=file_size,
        file_path=file_path,
        file_url=minio_client.get_url(object_name),
        doc_type=doc_type,
    )


def _infer_doc_type(filename: str) -> str:
    """根据文件名推断文档类型"""
    name_lower = filename.lower()
    if any(kw in name_lower for kw in ["发票", "invoice", "inv"]):
        return "invoice"
    if any(kw in name_lower for kw in ["入库", "收货", "receipt", "rec", "仓"]):
        return "receipt"
    if any(kw in name_lower for kw in ["订单", "采购", "order", "po", "purchase"]):
        return "purchase_order"
    return "unknown"
