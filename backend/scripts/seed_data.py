# backend/scripts/seed_data.py
"""
预置账号数据种子脚本

用法：
    cd backend
    python -m scripts.seed_data          # 默认：admin / admin123
    python -m scripts.seed_data --help   # 查看所有参数

设计原则：
- 幂等：重复执行不会重复插入（INSERT ... ON DUPLICATE 或先查后插）
- 安全：密码使用 bcrypt 哈希存储
- 可配置：通过命令行参数覆盖默认值

默认预置账号：
    用户名: admin
    密码:   admin123
    邮箱:   admin@purchase.local
"""

import argparse
import asyncio
import os
import sys

# 确保项目根目录在 Python Path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from backend.core.database import AsyncSessionLocal
from backend.core.security import hash_password
from backend.model.user import User


async def seed_user(
    username: str = "admin",
    password: str = "admin123",
    email: str = "admin@purchase.local",
    phone: str = "",
) -> bool:
    """
    幂等写入预置用户

    Returns:
        True:  新创建
        False: 已存在（幂等跳过）
    """
    async with AsyncSessionLocal() as session:
        session: AsyncSession

        # 1. 检查是否已存在
        stmt = select(User).where(User.username == username)
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            logger.info(f"预置用户已存在，跳过: username={username}, id={existing.id}")
            return False

        # 2. 创建用户
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password(password),
            phone=phone or None,
            is_active=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        logger.info(f"预置用户创建成功: username={username}, id={user.id}")
        return True


async def main():
    parser = argparse.ArgumentParser(description="预置账号数据种子脚本（幂等）")
    parser.add_argument("--username", default="admin", help="用户名（默认: admin）")
    parser.add_argument("--password", default="admin123", help="密码（默认: admin123）")
    parser.add_argument("--email", default="admin@purchase.local", help="邮箱")
    parser.add_argument("--phone", default="", help="手机号")
    args = parser.parse_args()

    logger.info("=" * 50)
    logger.info("预置账号种子脚本启动")
    logger.info(f"  用户名: {args.username}")
    logger.info(f"  邮箱:   {args.email}")
    logger.info("=" * 50)

    try:
        created = await seed_user(
            username=args.username,
            password=args.password,
            email=args.email,
            phone=args.phone,
        )
        if created:
            logger.info("✅ 预置账号创建完成")
        else:
            logger.info("✅ 预置账号已存在（幂等跳过）")
    except Exception as e:
        logger.error(f"❌ 预置账号创建失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    from backend.core.log_config import setup_logging
    setup_logging()
    asyncio.run(main())
