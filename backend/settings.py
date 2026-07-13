# backend/settings.py

from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings

# 项目根目录（backend/ 的上级目录）
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """全局配置（读取 .env 文件）"""

    # Application
    app_name: str = "采购AI辅助平台"
    app_version: str = "0.1.0"
    app_debug: bool = False
    app_log_level: str = "INFO"
    app_host: str = "0.0.0.0"
    app_port: int = 13801

    # CORS
    allowed_origins: List[str] = []

    # OpenAI / DeepSeek (LLM)
    openai_api_key: str = ""
    openai_api_base: str = "https://api.siliconflow.cn/v1"
    llm_default_model: str = "deepseek-chat"

    # 视觉模型（三单匹配文件解析）
    vlm_api_key: str = ""
    vlm_base_url: str = "https://api.siliconflow.cn/v1"
    vlm_model: str = "Qwen/Qwen2-VL-72B-Instruct"

    # 文件上传
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 20

    # MinIO
    minio_endpoint: str = "127.0.0.1:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket_name: str = "purchase-files"
    minio_secure: bool = False

    # MySQL
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "purchase_ai"

    # Redis
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0

    # JWT
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 3

    # MCP
    mcp_gateway_enabled: bool = True
    mcp_default_max_retries: int = 3
    mcp_default_timeout: int = 30
    mcp_cache_enabled: bool = True
    mcp_cache_default_ttl: int = 60
    mcp_circuit_breaker_enabled: bool = True
    mcp_circuit_failure_threshold: int = 5
    mcp_circuit_recovery_timeout: float = 60.0
    mcp_rate_limit_enabled: bool = True
    mcp_rate_limit_per_user: int = 100

    # 幂等配置
    idempotent_enabled: bool = True
    idempotent_ttl: int = 300  # 幂等缓存 TTL（秒），默认 5 分钟

    # Langfuse（LLM 可观测性）
    langfuse_enabled: bool = False
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"
    langfuse_tracing_enabled: bool = True
    langfuse_debug: bool = False

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


settings = Settings()
