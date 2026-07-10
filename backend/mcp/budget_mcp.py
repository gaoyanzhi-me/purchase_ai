# backend/mcp/budget_mcp.py

from typing import Dict, Any

from loguru import logger

from backend.mcp.base import BaseMCPTool, register_mcp_tool
from backend.repository.budget_repo import BudgetRepo


@register_mcp_tool
class QueryBudgetTool(BaseMCPTool):
    """查询预算"""
    server_name = "budget"
    tool_name = "query_budget"
    description = "查询预算详情"
    timeout = 15
    cache_ttl = 120

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "department": {"type": "string", "description": "部门"},
            "year": {"type": "integer", "description": "年度"},
        },
        "required": [],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        logger.info(f"Budget MCP: 查询预算 {params}")

        department = params.get("department", "")
        year = params.get("year", 2026)

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "department": department or "默认部门",
                "year": year,
                "total_budget": 1000000.00,
                "used_amount": 350000.00,
                "remaining": 650000.00,
            }

        if not department:
            return {"error": "缺少 department 参数", "department": ""}

        repo = BudgetRepo(db)
        budget = await repo.get_by_department_year(department, year)
        if not budget:
            return {
                "department": department,
                "year": year,
                "total_budget": 0.0,
                "used_amount": 0.0,
                "remaining": 0.0,
                "message": "未找到该部门的预算记录",
            }

        return {
            "department": budget.department,
            "year": budget.budget_year,
            "total_budget": float(budget.budget_total),
            "used_amount": float(budget.budget_used),
            "remaining": float(budget.budget_available),
            "budget_category": budget.budget_category,
            "status": budget.status,
            "approver": budget.approver,
            "remark": budget.remark,
        }


@register_mcp_tool
class ValidateBudgetTool(BaseMCPTool):
    """校验预算"""
    server_name = "budget"
    tool_name = "validate_budget"
    description = "校验预算是否充足"
    timeout = 15
    cache_ttl = 30

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "department": {"type": "string", "description": "部门"},
            "amount": {"type": "number", "description": "申请金额"},
        },
        "required": ["department", "amount"],
    }

    async def execute(self, params: Dict[str, Any], db=None) -> Dict[str, Any]:
        amount = float(params["amount"])
        department = params["department"]
        logger.info(f"Budget MCP: 校验预算 department={department} amount={amount}")

        if db is None:
            logger.warning(f"{self.full_name}: DB session not provided, using mock data")
            return {
                "department": department,
                "amount": amount,
                "sufficient": True,
                "remaining_after": 650000.00 - amount,
            }

        repo = BudgetRepo(db)
        result = await repo.check_available(department, amount)
        return result
