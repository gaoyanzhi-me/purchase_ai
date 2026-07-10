# backend/dto/chat.py

from typing import List, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """对话请求"""
    message: str = Field(..., min_length=1, max_length=10000, description="用户消息")
    session_id: str = Field(default="", description="会话 ID，为空则新建会话")
    file_ids: List[str] = Field(
        default_factory=list,
        description="已上传文件的 ID 列表（用于三单匹配等场景）",
    )
    intent: str = Field(default="", description="指定意图（可选，为空则自动识别）")


class FileUploadResponse(BaseModel):
    """文件上传响应"""
    file_id: str = Field(description="文件唯一 ID")
    file_name: str = Field(description="原始文件名")
    file_size: int = Field(description="文件大小（字节）")
    file_path: str = Field(description="MinIO 对象存储路径")
    file_url: str = Field(default="", description="MinIO 文件访问 URL")
    doc_type: str = Field(default="unknown", description="识别的文档类型")


class FileParseResponse(BaseModel):
    """文件解析响应"""
    file_id: str = Field(description="文件 ID")
    doc_type: str = Field(description="文档类型")
    extracted_fields: dict = Field(default_factory=dict, description="提取的字段")
    confidence: float = Field(default=0.0, description="提取置信度")


class ChatHistoryRequest(BaseModel):
    """对话历史请求"""
    session_id: str = Field(..., description="会话 ID")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数")


class SSEEvent(BaseModel):
    """SSE 事件"""
    event: str = Field(description="事件类型")
    data: dict = Field(description="事件数据")
