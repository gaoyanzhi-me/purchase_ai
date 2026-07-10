# backend/core/log_config.py

import sys

from loguru import logger

from backend.settings import settings


def setup_logging():
    """配置全局日志"""
    logger.remove()

    # 控制台输出
    logger.add(
        sys.stdout,
        level=settings.app_log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
               "<level>{message}</level>",
        colorize=True,
    )

    # 文件输出（按天轮转）
    logger.add(
        "logs/purchase_platform_{time:YYYY-MM-DD}.log",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        rotation="00:00",
        retention="30 days",
        compression="zip",
        encoding="utf-8",
    )
