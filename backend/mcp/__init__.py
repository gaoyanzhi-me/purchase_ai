# backend/mcp/__init__.py

from backend.mcp.erp_mcp import (  # noqa: F401
    GetPurchaseOrderTool,
    QueryPurchaseHistoryTool,
    GetContractTool,
    GetInvoiceTool,
    GetOrderStatisticsTool,
)
from backend.mcp.srm_mcp import (  # noqa: F401
    QuerySupplierTool,
    QuerySupplierDetailTool,
    GetSupplierListTool,
    QueryQuotationsTool,
    QueryDeliveryRecordsTool,
    QueryQualityMetricsTool,
)
from backend.mcp.inventory_mcp import (  # noqa: F401
    QueryStockTool,
    GetStockAlertTool,
    QueryStockHistoryTool,
)
from backend.mcp.budget_mcp import (  # noqa: F401
    QueryBudgetTool,
    ValidateBudgetTool,
)
from backend.mcp.supplier_mcp import (  # noqa: F401
    EvaluateSupplierTool,
    RankSuppliersTool,
    QueryQualificationsTool,
    QueryAfterServiceTool,
)
