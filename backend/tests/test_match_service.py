# backend/tests/test_match_service.py

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestMatchService:
    """MatchService 测试"""

    def test_singleton(self):
        from backend.service.match_service import match_service, MatchService
        assert isinstance(match_service, MatchService)

    def test_get_ext(self):
        from backend.service.match_service import match_service
        assert match_service._get_ext("发票.pdf") == ".pdf"
        assert match_service._get_ext("image.PNG") == ".png"
        assert match_service._get_ext("nofile") == ".pdf"

    def test_get_no_field(self):
        from backend.service.match_service import match_service
        assert match_service._get_no_field("purchase_order") == "order_no"
        assert match_service._get_no_field("receipt") == "receipt_no"
        assert match_service._get_no_field("invoice") == "invoice_no"

    def test_compare_all_match(self):
        """测试完全匹配场景"""
        from backend.service.match_service import match_service

        po = {
            "order_no": "PO-001", "order_date": "2026-07-01",
            "total_amount": 50000, "total_quantity": 100,
            "items": [{"name": "服务器", "material_code": "SRV-001"}],
            "supplier_name": "供应商A",
        }
        receipt = {
            "receipt_no": "REC-001", "receipt_date": "2026-07-05",
            "total_amount": 50000, "total_quantity": 100,
            "items": [{"name": "服务器", "material_code": "SRV-001"}],
        }
        invoice = {
            "invoice_no": "INV-001", "invoice_date": "2026-07-06",
            "total_amount": 50000, "total_quantity": 100,
            "items": [{"name": "服务器", "material_code": "SRV-001"}],
        }

        match_result, discrepancies, actions = match_service._compare(po, receipt, invoice)

        assert match_result["match_level"] == "完全匹配"
        assert match_result["severity"] == "OK"
        assert match_result["overall_score"] >= 0.95
        assert len(discrepancies) == 0
        assert "可正常流转" in actions[0]

    def test_compare_quantity_mismatch(self):
        """测试数量不匹配"""
        from backend.service.match_service import match_service

        po = {"total_amount": 50000, "total_quantity": 100}
        receipt = {"total_amount": 50000, "total_quantity": 50}
        invoice = {"total_amount": 50000, "total_quantity": 50}

        match_result, discrepancies, actions = match_service._compare(po, receipt, invoice)

        assert match_result["severity"] in ("Warning", "Critical")
        assert any(d["dimension"] == "数量" for d in discrepancies)

    def test_compare_amount_mismatch(self):
        """测试金额不匹配"""
        from backend.service.match_service import match_service

        po = {"total_amount": 100000, "total_quantity": 100}
        receipt = {"total_amount": 100000, "total_quantity": 100}
        invoice = {"total_amount": 80000, "total_quantity": 100}

        match_result, discrepancies, actions = match_service._compare(po, receipt, invoice)

        assert match_result["severity"] in ("Warning", "Critical")
        assert any(d["dimension"] == "金额" for d in discrepancies)

    def test_compare_item_mismatch(self):
        """测试物料不匹配"""
        from backend.service.match_service import match_service

        po = {"total_amount": 50000, "total_quantity": 100, "items": [{"name": "服务器"}]}
        receipt = {"total_amount": 50000, "total_quantity": 100, "items": [{"name": "笔记本"}]}
        invoice = {"total_amount": 50000, "total_quantity": 100, "items": [{"name": "服务器"}]}

        match_result, discrepancies, actions = match_service._compare(po, receipt, invoice)

        assert any(d["dimension"] == "物料" for d in discrepancies)

    def test_compare_date_issue(self):
        """测试日期逻辑问题"""
        from backend.service.match_service import match_service

        po = {"total_amount": 50000, "total_quantity": 100, "order_date": "2026-07-10"}
        receipt = {"total_amount": 50000, "total_quantity": 100, "receipt_date": "2026-07-05"}
        invoice = {"total_amount": 50000, "total_quantity": 100, "invoice_date": "2026-07-01"}

        match_result, discrepancies, actions = match_service._compare(po, receipt, invoice)

        assert any(d["dimension"] == "日期" for d in discrepancies)
