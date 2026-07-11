# backend/model/__init__.py
"""ORM 模型包"""

from backend.model.base import Base, TimestampMixin
from backend.model.budget import Budget, BudgetTransaction
from backend.model.contract import Contract
from backend.model.conversation_memory import ConversationMemory
from backend.model.inventory import Stock, StockTransaction
from backend.model.invoice import Invoice
from backend.model.login_log import LoginLog
from backend.model.match_batch import MatchBatch, MatchDocument, MatchDiscrepancy
from backend.model.permission import Permission, RolePermission
from backend.model.purchase_order import PurchaseOrder, PurchaseOrderItem
from backend.model.role import Role, UserRole
from backend.model.session import ChatSession
from backend.model.chat_message import ChatMessage
from backend.model.supplier import (
    Supplier, SupplierQualification, SupplierQuotation,
    SupplierDeliveryRecord, SupplierQualityMetric,
)
from backend.model.system_config import SystemConfig
from backend.model.user import User

__all__ = [
    "Base", "TimestampMixin",
    "User", "Role", "UserRole",
    "Permission", "RolePermission", "SystemConfig",
    "ConversationMemory", "LoginLog",
    "PurchaseOrder", "PurchaseOrderItem",
    "Contract", "Invoice",
    "Supplier", "SupplierQualification", "SupplierQuotation",
    "SupplierDeliveryRecord", "SupplierQualityMetric",
    "Stock", "StockTransaction",
    "Budget", "BudgetTransaction",
    "MatchBatch", "MatchDocument", "MatchDiscrepancy",
    "ChatSession", "ChatMessage",
]
