# backend/core/log_config.py

import os
import sys
import warnings
from datetime import datetime

import structlog
from loguru import logger

from backend.settings import settings

# 抑制第三方库的 SyntaxWarning（jieba 正则写法问题，不影响功能）
warnings.filterwarnings("ignore", category=SyntaxWarning, module="jieba")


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

    # 初始化 structlog 结构化日志
    setup_structured_logging()


# structlog 日志文件路径（供外部引用）
_structured_log_path: str = ""


def get_structured_log_path() -> str:
    """获取当前结构化日志文件路径"""
    return _structured_log_path


def setup_structured_logging():
    """配置 structlog 结构化 JSON 日志

    输出到独立的 JSON 日志文件（logs/structured_*.log），与现有文本日志分离。
    structlog 负责结构化业务事件日志，Loguru 保留现有文本日志不变。
    """
    global _structured_log_path

    os.makedirs("logs", exist_ok=True)
    _structured_log_path = f"logs/structured_{datetime.now().strftime('%Y-%m-%d')}.log"

    # 自定义文件 writer：将 structlog 输出写入独立 JSON 日志文件
    class RotatingFileWriter:
        """简单的按天轮转文件写入器

        structlog 的 PrintLoggerFactory 内部使用 print(msg, file=writer)，
        因此需要实现 write() 和 flush() 方法（文件协议）。
        """

        def __init__(self, path_template: str):
            self._path_template = path_template
            self._current_date = ""
            self._file = None

        def _get_path(self) -> str:
            today = datetime.now().strftime("%Y-%m-%d")
            return self._path_template.replace("{date}", today)

        def _ensure_file(self):
            path = self._get_path()
            today = datetime.now().strftime("%Y-%m-%d")
            if self._current_date != today or self._file is None:
                if self._file:
                    self._file.close()
                self._file = open(path, "a", encoding="utf-8")
                self._current_date = today
                global _structured_log_path
                _structured_log_path = path

        def write(self, msg: str):
            if not msg or msg == "\n":
                return
            self._ensure_file()
            self._file.write(msg + "\n")
            self._file.flush()

        def flush(self):
            if self._file:
                self._file.flush()

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(
            file=RotatingFileWriter("logs/structured_{date}.log")
        ),
        cache_logger_on_first_use=True,
    )


def get_structlog(name: str = "") -> structlog.BoundLogger:
    """获取 structlog logger 实例

    Args:
        name: logger 名称（通常传 __name__）

    Returns:
        structlog.BoundLogger 实例
    """
    return structlog.get_logger(name)
