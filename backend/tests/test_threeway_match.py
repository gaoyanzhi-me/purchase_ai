# backend/tests/test_threeway_match.py

import os

import pytest


class TestThreeWayMatchGraph:
    """三单匹配 Graph 测试"""

    def test_graph_creation(self):
        """测试 Graph 创建"""
        from backend.graph.sub.three_way_match import three_way_match_graph
        assert three_way_match_graph is not None

    def test_route_start_with_files(self):
        """测试入口路由 — 有文件"""
        from backend.graph.sub.three_way_match.three_way_match_graph import route_start

        state = {"po_file_path": "/tmp/test.pdf"}
        assert route_start(state) == "file_parse"

    def test_route_start_without_files(self):
        """测试入口路由 — 无文件"""
        from backend.graph.sub.three_way_match.three_way_match_graph import route_start

        state = {}
        assert route_start(state) == "data_prepare"

    def test_route_after_file_parse_continue(self):
        """测试文件解析后路由 — 补查"""
        from backend.graph.sub.three_way_match.three_way_match_graph import route_after_file_parse

        state = {"po_id": "PO-001"}
        assert route_after_file_parse(state) == "data_prepare"

    def test_route_after_file_parse_direct_match(self):
        """测试文件解析后路由 — 直接比对"""
        from backend.graph.sub.three_way_match.three_way_match_graph import route_after_file_parse

        state = {}
        assert route_after_file_parse(state) == "match_compare"

    def test_route_after_file_parse_error(self):
        """测试文件解析后路由 — 错误"""
        from backend.graph.sub.three_way_match.three_way_match_graph import route_after_file_parse

        state = {"error_code": "PARSE_ERROR"}
        assert route_after_file_parse(state) == "end"

    def test_ratio_diff_equal(self):
        """测试差异率 — 相等"""
        from backend.graph.sub.three_way_match.nodes.match_compare import _ratio_diff
        assert _ratio_diff(100, 100) == 0.0

    def test_ratio_diff_different(self):
        """测试差异率 — 不同"""
        from backend.graph.sub.three_way_match.nodes.match_compare import _ratio_diff
        diff = _ratio_diff(100, 110)
        assert 0.04 < diff < 0.10  # 约 9.5%

    def test_ratio_diff_zero(self):
        """测试差异率 — 零值"""
        from backend.graph.sub.three_way_match.nodes.match_compare import _ratio_diff
        assert _ratio_diff(0, 0) == 0.0

    def test_safe_float(self):
        """测试安全浮点提取"""
        from backend.graph.sub.three_way_match.nodes.match_compare import _safe_float

        assert _safe_float({"amount": 100.5}, "amount") == 100.5
        assert _safe_float({"amount": "200"}, "amount") == 200.0
        assert _safe_float({}, "amount") == 0.0
        assert _safe_float({"total": 50}, "amount", "total") == 50.0

    def test_safe_str(self):
        """测试安全字符串提取"""
        from backend.graph.sub.three_way_match.nodes.match_compare import _safe_str

        assert _safe_str({"name": "test"}, "name") == "test"
        assert _safe_str({}, "name") == ""
        assert _safe_str({"name": 123}, "name") == "123"

    def test_extract_item_codes(self):
        """测试物料编码提取"""
        from backend.graph.sub.three_way_match.nodes.match_compare import _extract_item_codes

        items = [
            {"material_code": "M001", "name": "物料A"},
            {"name": "物料B"},
        ]
        codes = _extract_item_codes(items)
        assert "M001" in codes
        assert "物料B" in codes
        assert len(codes) == 2

    def test_weights_sum(self):
        """测试权重总和为 100%"""
        from backend.graph.sub.three_way_match.state import MATCH_WEIGHTS
        total = sum(MATCH_WEIGHTS.values())
        assert abs(total - 1.0) < 0.001


class TestPDFGenerator:
    """PDF 报告生成测试"""

    def test_init(self):
        """测试初始化"""
        from backend.utils.pdf_generator import PDFReportGenerator
        gen = PDFReportGenerator()
        assert gen is not None
        assert os.path.exists(gen.upload_dir) if hasattr(gen, 'upload_dir') else True

    def test_build_html_basic(self):
        """测试 HTML 构建"""
        from backend.utils.pdf_generator import PDFReportGenerator

        gen = PDFReportGenerator()
        match_result = {
            "overall_score": 0.95,
            "match_level": "完全匹配",
            "severity": "OK",
            "dimensions": {
                "quantity": {"status": "ok", "score": 1.0},
                "amount": {"status": "ok", "score": 1.0},
                "items": {"status": "ok", "score": 1.0},
                "dates": {"status": "ok", "score": 1.0},
            },
        }

        html = gen._build_html(
            match_result=match_result,
            discrepancies=[],
            suggested_actions=["三方数据一致，可正常流转"],
            po_info={"order_no": "PO-001", "order_date": "2026-07-10", "total_amount": 50000, "total_quantity": 100},
            invoice_info={"invoice_no": "INV-001", "invoice_date": "2026-07-10", "total_amount": 50000, "total_quantity": 100},
        )

        assert "三单匹配差异报告" in html
        assert "完全匹配" in html
        assert "PO-001" in html
        assert "INV-001" in html
        assert "数量比对" in html
        assert "可正常流转" in html

    def test_build_html_with_discrepancies(self):
        """测试带差异的 HTML 构建"""
        from backend.utils.pdf_generator import PDFReportGenerator

        gen = PDFReportGenerator()
        match_result = {
            "overall_score": 0.55,
            "match_level": "显著差异",
            "severity": "Critical",
            "dimensions": {
                "quantity": {"status": "critical", "score": 0.0},
                "amount": {"status": "ok", "score": 1.0},
                "items": {"status": "ok", "score": 1.0},
                "dates": {"status": "ok", "score": 1.0},
            },
        }

        html = gen._build_html(
            match_result=match_result,
            discrepancies=[
                {"dimension": "数量", "severity": "critical", "tolerance": "±50%"},
            ],
            suggested_actions=["[严重] 数量不匹配，需人工审核"],
        )

        assert "显著差异" in html
        assert "Critical" in html
        assert "异常</span>" in html
        assert "需人工审核" in html
