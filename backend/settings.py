# backend/settings.py

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """全局配置（读取 .env 文件）"""

    # Application
    app_name: str = "Purchase AI Agent Platform"
    app_version: str = "0.1.0"
    app_debug: bool = False
    app_log_level: str = "INFO"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # CORS
    allowed_origins: List[str] = []

    # OpenAI / DeepSeek
    openai_api_key: str = ""
    openai_api_base: str = "https://api.siliconflow.cn/v1"
    llm_default_model: str = "deepseek-chat"

    # MySQL
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "purchase_platform"

    # Redis
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0

    # JWT
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 120
    jwt_refresh_token_expire_days: int = 7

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

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


settings = Settings()
