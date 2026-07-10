"""Alembic 迁移环境配置

使用异步 MySQL 引擎，从 settings.py 读取数据库 URL。
自动发现所有 ORM 模型的 metadata 以支持 autogenerate。
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context

# 确保项目根目录在路径中
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.model.base import Base
from backend.settings import settings

# 导入所有模型（确保 metadata 完整）
import backend.model.user  # noqa: F401
import backend.model.login_log  # noqa: F401
import backend.model.conversation_memory  # noqa: F401
import backend.model.purchase_order  # noqa: F401
import backend.model.contract  # noqa: F401
import backend.model.invoice  # noqa: F401
import backend.model.supplier  # noqa: F401
import backend.model.inventory  # noqa: F401
import backend.model.budget  # noqa: F401
import backend.model.match_batch  # noqa: F401
import backend.model.session  # noqa: F401

# Alembic Config
config = context.config

# 设置日志
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 💡 autogenerate 需要的 target_metadata
target_metadata = Base.metadata

# 从 settings 构造数据库 URL
DATABASE_URL = (
    f"mysql+aiomysql://{settings.mysql_user}:{settings.mysql_password}"
    f"@{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}"
    f"?charset=utf8mb4"
)
# 同步模式：使用 pymysql 驱动（Alembic 迁移需要同步连接）
SYNC_DATABASE_URL = (
    f"mysql+pymysql://{settings.mysql_user}:{settings.mysql_password}"
    f"@{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}"
    f"?charset=utf8mb4"
)


def run_migrations_offline() -> None:
    """离线模式（生成 SQL 脚本，不连接数据库）"""
    context.configure(
        url=SYNC_DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    """在线模式：执行迁移"""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,          # 检测字段类型变化
        compare_server_default=True,  # 检测默认值变化
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """在线模式（异步 MySQL 连接）"""
    connectable = create_async_engine(
        DATABASE_URL,
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
