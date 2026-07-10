# backend/repository/budget_repo.py

from decimal import Decimal
from typing import Optional, Dict, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from backend.repository.base import BaseRepository
from backend.model.budget import Budget


class BudgetRepo(BaseRepository[Budget]):
    """预算 Repository"""

    def __init__(self, db: AsyncSession):
        super().__init__(Budget, db)

    async def get_by_department_year(self, department: str, year: int) -> Optional[Budget]:
        """根据部门和年度查询预算"""
        result = await self.db.execute(
            select(Budget).where(
                and_(
                    Budget.department == department,
                    Budget.budget_year == year,
                )
            )
        )
        return result.scalar_one_or_none()

    async def check_available(self, department: str, amount: float) -> Dict[str, Any]:
        """检查预算是否充足"""
        # 使用当前年份
        from datetime import datetime
        current_year = datetime.now().year

        budget = await self.get_by_department_year(department, current_year)

        if not budget:
            return {
                "department": department,
                "year": current_year,
                "sufficient": False,
                "message": "未找到该部门的预算记录",
                "amount_requested": amount,
                "total_budget": 0.0,
                "used_amount": 0.0,
                "available_amount": 0.0,
                "remaining_after": 0.0,
            }

        available = float(budget.budget_available)
        sufficient = amount <= available
        remaining_after = available - amount

        return {
            "department": department,
            "year": current_year,
            "sufficient": sufficient,
            "message": "预算充足" if sufficient else "预算不足",
            "amount_requested": amount,
            "total_budget": float(budget.budget_total) if isinstance(budget.budget_total, Decimal) else budget.budget_total,
            "used_amount": float(budget.budget_used) if isinstance(budget.budget_used, Decimal) else budget.budget_used,
            "available_amount": available,
            "remaining_after": max(remaining_after, 0.0),
        }
