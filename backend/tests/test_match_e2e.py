# backend/tests/test_match_e2e.py
"""
三单匹配端到端测试

测试完整的匹配流程：文件上传 → VLM解析 → 四维比对 → PDF报告生成
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


async def test_match_service():
    """测试 MatchService 完整流程"""
    from backend.core.database import AsyncSessionLocal
    from backend.service.match_service import match_service

    # 测试数据目录
    fixtures_dir = os.path.join(os.path.dirname(__file__), "fixtures", "match")

    print("=" * 60)
    print("三单匹配端到端测试")
    print("=" * 60)

    # 选择测试场景
    scenarios = [
        {
            "name": "场景1：完全匹配（华强电子服务器）",
            "contract": "scenario1_contract.html",
            "po": "scenario1_po.html",
            "invoice": "scenario1_invoice.html",
        },
        {
            "name": "场景2：价格偏差（清华同方打印机）",
            "contract": "scenario2_contract.html",
            "po": "scenario2_po.html",
            "invoice": "scenario2_invoice.html",
        },
        {
            "name": "场景3：超量下单（华强电子服务器）",
            "contract": "scenario3_contract.html",
            "po": "scenario3_po.html",
            "invoice": "scenario3_invoice.html",
        },
    ]

    for scenario in scenarios:
        print(f"\n{'─' * 60}")
        print(f"测试: {scenario['name']}")
        print(f"{'─' * 60}")

        # 读取测试文件
        files = {}
        for doc_type, filename in [
            ("contract", scenario["contract"]),
            ("purchase_order", scenario["po"]),
            ("invoice", scenario["invoice"]),
        ]:
            filepath = os.path.join(fixtures_dir, filename)
            if not os.path.exists(filepath):
                print(f"  [SKIP] 文件不存在: {filepath}")
                continue

            with open(filepath, "rb") as f:
                content = f.read()
            files[doc_type] = (content, filename)
            print(f"  [OK] 加载文件: {filename} ({len(content)} bytes)")

        if len(files) < 3:
            print("  [SKIP] 文件不完整，跳过此场景")
            continue

        # 执行匹配
        async with AsyncSessionLocal() as db:
            try:
                result = await match_service.execute_batch(
                    db=db,
                    files=files,
                    user_id=1,  # 测试用户
                )

                print(f"\n  匹配结果:")
                print(f"    批次号: {result['batch_no']}")
                print(f"    状态: {result['status']}")
                print(f"    匹配等级: {result['match_level']}")
                print(f"    严重程度: {result['severity']}")
                print(f"    综合得分: {result['overall_score']:.2%}")
                print(f"    差异数量: {result['discrepancy_count']}")
                print(f"    报告URL: {result.get('report_url', 'N/A')}")

                # 提交事务
                await db.commit()
                print(f"\n  [OK] 测试通过")

            except Exception as e:
                await db.rollback()
                print(f"\n  [FAIL] 测试失败: {e}")
                import traceback
                traceback.print_exc()

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


async def test_match_compare_only():
    """仅测试比对引擎（不涉及文件解析和数据库）"""
    from backend.service.match_service import match_service

    print("\n" + "=" * 60)
    print("比对引擎单元测试")
    print("=" * 60)

    # 测试用例1：完全匹配
    print("\n[测试1] 完全匹配")
    contract = {
        "contract_no": "HT-001",
        "contract_start_date": "2026-01-01",
        "contract_end_date": "2026-12-31",
        "items": [
            {"item_name": "服务器", "unit_price": 45000, "quantity": 50},
        ],
    }
    po = {
        "order_no": "PO-001",
        "order_date": "2026-06-01",
        "total_amount": 450000,
        "total_quantity": 10,
        "items": [
            {"item_name": "服务器", "unit_price": 45000, "quantity": 10},
        ],
    }
    invoice = {
        "invoice_no": "INV-001",
        "invoice_date": "2026-06-20",
        "total_amount": 450000,
        "total_quantity": 10,
        "items": [
            {"item_name": "服务器", "unit_price": 45000, "quantity": 10},
        ],
    }

    result, discs, actions = match_service._compare(contract, po, invoice)
    print(f"  得分: {result['overall_score']:.2%}")
    print(f"  等级: {result['match_level']}")
    print(f"  差异: {len(discs)}项")
    assert result["overall_score"] >= 0.95, f"预期完全匹配，实际得分 {result['overall_score']}"
    print("  [PASS]")

    # 测试用例2：价格偏差
    print("\n[测试2] 价格偏差（发票单价高10%）")
    invoice_high_price = {
        "invoice_no": "INV-002",
        "invoice_date": "2026-06-20",
        "total_amount": 495000,
        "total_quantity": 10,
        "items": [
            {"item_name": "服务器", "unit_price": 49500, "quantity": 10},  # 高10%
        ],
    }

    result, discs, actions = match_service._compare(contract, po, invoice_high_price)
    print(f"  得分: {result['overall_score']:.2%}")
    print(f"  等级: {result['match_level']}")
    print(f"  差异: {len(discs)}项")
    for d in discs:
        print(f"    - {d['dimension']}: {d.get('detail', '')}")
    assert result["overall_score"] < 0.95, "预期有差异"
    print("  [PASS]")

    # 测试用例3：超量下单
    print("\n[测试3] 超量下单（60台，超过50台上限）")
    po_overqty = {
        "order_no": "PO-003",
        "order_date": "2026-06-01",
        "total_amount": 2700000,
        "total_quantity": 60,
        "items": [
            {"item_name": "服务器", "unit_price": 45000, "quantity": 60},  # 超量
        ],
    }
    invoice_overqty = {
        "invoice_no": "INV-003",
        "invoice_date": "2026-06-20",
        "total_amount": 2700000,
        "total_quantity": 60,
        "items": [
            {"item_name": "服务器", "unit_price": 45000, "quantity": 60},
        ],
    }

    result, discs, actions = match_service._compare(contract, po_overqty, invoice_overqty)
    print(f"  得分: {result['overall_score']:.2%}")
    print(f"  等级: {result['match_level']}")
    print(f"  差异: {len(discs)}项")
    for d in discs:
        print(f"    - {d['dimension']}: {d.get('detail', '')}")
    assert len(discs) > 0, "预期有差异"
    print("  [PASS]")

    print("\n" + "=" * 60)
    print("单元测试完成")
    print("=" * 60)


async def main():
    """运行所有测试"""
    # 先运行单元测试
    await test_match_compare_only()

    # 再运行端到端测试（需要VLM服务可用）
    print("\n是否运行端到端测试？（需要VLM服务可用）")
    print("输入 y 运行，其他键跳过: ", end="")

    # 在非交互模式下跳过
    try:
        choice = input().strip().lower()
        if choice == "y":
            await test_match_service()
        else:
            print("跳过端到端测试")
    except EOFError:
        print("非交互模式，跳过端到端测试")


if __name__ == "__main__":
    asyncio.run(main())
