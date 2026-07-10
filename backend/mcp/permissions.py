# backend/mcp/permissions.py

from enum import Enum


class MCPPermissions(str, Enum):
    """MCP Tool 权限枚举"""
    PURCHASE_READ = "purchase:read"
    PURCHASE_WRITE = "purchase:write"
    CONTRACT_READ = "contract:read"
    CONTRACT_WRITE = "contract:write"
    INVOICE_READ = "invoice:read"
    INVOICE_WRITE = "invoice:write"
    SUPPLIER_READ = "supplier:read"
    SUPPLIER_WRITE = "supplier:write"
    INVENTORY_READ = "inventory:read"
    INVENTORY_WRITE = "inventory:write"
    BUDGET_READ = "budget:read"
    BUDGET_WRITE = "budget:write"
