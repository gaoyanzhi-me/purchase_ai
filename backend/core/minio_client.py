# backend/core/minio_client.py

import io
from typing import Optional

from loguru import logger
from minio import Minio
from minio.error import S3Error

from backend.settings import settings


class MinioClient:
    """MinIO 对象存储客户端（单例）

    支持：
    - 文件上传（PutObject）
    - 文件下载（GetObject）
    - 文件删除（RemoveObject）
    - 自动创建 Bucket
    """

    _instance: Optional["MinioClient"] = None

    def __new__(cls) -> "MinioClient":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._client: Optional[Minio] = None
        return cls._instance

    @property
    def client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                endpoint=settings.minio_endpoint,
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                secure=settings.minio_secure,
            )
            self._ensure_bucket()
        return self._client

    def _ensure_bucket(self) -> None:
        """确保 Bucket 存在，不存在则创建"""
        bucket = settings.minio_bucket_name
        try:
            if not self._client.bucket_exists(bucket):
                self._client.make_bucket(bucket)
                logger.info(f"MinIO Bucket 已创建: {bucket}")
            else:
                logger.debug(f"MinIO Bucket 已存在: {bucket}")
        except S3Error as e:
            logger.error(f"MinIO Bucket 操作失败: {e}")
            raise

    def upload(
        self,
        object_name: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """上传文件到 MinIO

        Args:
            object_name: 对象名（存储路径，如 2026/07/10/abc123.pdf）
            data: 文件二进制数据
            content_type: MIME 类型

        Returns:
            对象存储路径
        """
        try:
            self.client.put_object(
                bucket_name=settings.minio_bucket_name,
                object_name=object_name,
                data=io.BytesIO(data),
                length=len(data),
                content_type=content_type,
            )
            logger.info(f"MinIO 上传成功: {object_name} ({len(data)} bytes)")
            return object_name
        except S3Error as e:
            logger.error(f"MinIO 上传失败: {object_name}, {e}")
            raise

    def download(self, object_name: str) -> bytes:
        """从 MinIO 下载文件

        Args:
            object_name: 对象名

        Returns:
            文件二进制数据
        """
        try:
            response = self.client.get_object(
                bucket_name=settings.minio_bucket_name,
                object_name=object_name,
            )
            data = response.read()
            response.close()
            response.release_conn()
            logger.debug(f"MinIO 下载成功: {object_name} ({len(data)} bytes)")
            return data
        except S3Error as e:
            logger.error(f"MinIO 下载失败: {object_name}, {e}")
            raise

    def delete(self, object_name: str) -> None:
        """从 MinIO 删除文件"""
        try:
            self.client.remove_object(
                bucket_name=settings.minio_bucket_name,
                object_name=object_name,
            )
            logger.info(f"MinIO 删除成功: {object_name}")
        except S3Error as e:
            logger.error(f"MinIO 删除失败: {object_name}, {e}")
            raise

    def list_objects(self, prefix: str) -> list:
        """列出指定前缀的所有对象

        Args:
            prefix: 对象前缀（文件夹路径）

        Returns:
            对象名列表
        """
        try:
            objects = self.client.list_objects(
                bucket_name=settings.minio_bucket_name,
                prefix=prefix,
                recursive=True,
            )
            return [obj.object_name for obj in objects if obj.object_name]
        except S3Error as e:
            logger.error(f"MinIO 列出对象失败: {prefix}, {e}")
            return []

    def delete_folder(self, prefix: str) -> int:
        """删除指定前缀的所有对象（相当于删除文件夹）

        Args:
            prefix: 对象前缀（文件夹路径）

        Returns:
            删除的对象数量
        """
        objects = self.list_objects(prefix)
        count = 0
        for obj_name in objects:
            try:
                self.delete(obj_name)
                count += 1
            except Exception as e:
                logger.warning(f"删除对象失败: {obj_name}, {e}")
        return count

    def get_url(self, object_name: str) -> str:
        """获取文件访问 URL"""
        return (
            f"{'https' if settings.minio_secure else 'http'}://"
            f"{settings.minio_endpoint}/{settings.minio_bucket_name}/{object_name}"
        )


# 全局单例
minio_client = MinioClient()
