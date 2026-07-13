# backend/utils/time.py
"""时间工具类 - 统一时间处理"""

from datetime import datetime, timezone, timedelta

# 东八区（北京时间）
CST = timezone(timedelta(hours=8))


def now() -> datetime:
    """获取当前北京时间（不带时区信息，直接存入数据库）"""
    return datetime.now(CST).replace(tzinfo=None)


def utc_now() -> datetime:
    """获取当前 UTC 时间（不带时区信息）"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def timestamp() -> float:
    """获取当前时间戳（Unix timestamp，秒）"""
    return now().timestamp()


def to_cst(dt: datetime) -> datetime:
    """将 datetime 转换为北京时间

    注意：如果 dt 没有时区信息，默认假设它已经是北京时间
    """
    if dt.tzinfo is None:
        # 已经是北京时间，直接返回
        return dt
    return dt.astimezone(CST).replace(tzinfo=None)


def format_datetime(dt: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """格式化时间为字符串

    注意：如果 dt 没有时区信息，默认假设它已经是北京时间
    """
    if dt.tzinfo is None:
        # 已经是北京时间，直接格式化
        return dt.strftime(fmt)
    return dt.astimezone(CST).strftime(fmt)


def format_datetime_utc(dt: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """将 UTC 时间格式化为北京时间字符串"""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(CST).strftime(fmt)
