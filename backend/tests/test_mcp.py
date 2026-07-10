# backend/tests/test_mcp.py

import pytest


@pytest.mark.asyncio
async def test_mcp_gateway():
    """测试 MCP Gateway"""
    from backend.mcp.gateway import MCPGateway, MCPToolCall

    gateway = MCPGateway()

    # 检查已注册的 Tool
    tools = gateway.list_tools()
    assert len(tools) > 0

    # 检查 ERP Tool
    tool_names = [t["name"] for t in tools]
    assert "erp.get_purchase_order" in tool_names
    assert "erp.get_contract" in tool_names
    assert "srm.query_supplier" in tool_names
    assert "srm.query_quotations" in tool_names
    assert "srm.query_delivery_records" in tool_names
    assert "srm.query_quality_metrics" in tool_names
    assert "inventory.query_stock" in tool_names
    assert "budget.query_budget" in tool_names
    assert "supplier.evaluate_supplier" in tool_names
    assert "supplier.query_qualifications" in tool_names
    assert "supplier.query_after_service" in tool_names
