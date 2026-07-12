# backend/scripts/generate_match_test_data.py
"""
三单匹配测试数据生成器（合同-订单-发票模式）

生成三份PDF测试文件：
1. 合同 (Contract) - 框架协议
2. 采购订单 (Purchase Order) - 基于合同的订单
3. 发票 (Invoice) - 供应商开具的发票

用法：
    cd backend
    python -m scripts.generate_match_test_data

生成的文件位于：backend/tests/fixtures/match/
"""

import os
import sys
from datetime import date, timedelta
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def calc_subtotal(qty: int, price: Decimal) -> Decimal:
    return price * qty


def calc_total(items: list, qty_key: str, price_key: str) -> Decimal:
    return sum(calc_subtotal(item[qty_key], item[price_key]) for item in items)


# ============================================================
#  HTML 生成函数（参数化）
# ============================================================

def generate_contract_html(supplier, buyer, contract_no, start_date, end_date, items) -> str:
    """生成合同 HTML"""
    total = sum(item["contract_price"] * item["contract_qty"] for item in items)

    items_html = ""
    for item in items:
        subtotal = item["contract_price"] * item["contract_qty"]
        items_html += f"""
        <tr>
            <td>{item['item_no']}</td>
            <td>{item['item_code']}</td>
            <td>{item['item_name']}</td>
            <td>{item['spec']}</td>
            <td>{item['unit']}</td>
            <td style="text-align:right">{item['contract_qty']}</td>
            <td style="text-align:right">¥{item['contract_price']:,.2f}</td>
            <td style="text-align:right">¥{subtotal:,.2f}</td>
        </tr>"""

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: SimSun, serif; font-size: 12px; margin: 20px; }}
            h1 {{ text-align: center; font-size: 20px; margin-bottom: 10px; }}
            h2 {{ text-align: center; font-size: 14px; color: #666; margin-bottom: 20px; }}
            .header {{ display: flex; justify-content: space-between; margin-bottom: 15px; }}
            .header-info {{ line-height: 1.8; }}
            table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
            th, td {{ border: 1px solid #000; padding: 8px; font-size: 11px; }}
            th {{ background-color: #f0f0f0; font-weight: bold; }}
            .summary {{ margin-top: 20px; text-align: right; line-height: 2; }}
            .clause {{ margin: 15px 0; padding: 10px; background-color: #f9f9f9; border-left: 3px solid #333; }}
            .footer {{ margin-top: 40px; display: flex; justify-content: space-between; }}
            .stamp {{ border: 1px dashed #999; padding: 30px; text-align: center; width: 150px; }}
        </style>
    </head>
    <body>
        <h1>采购框架合同</h1>
        <h2>FRAMEWORK PURCHASE AGREEMENT</h2>

        <div class="header">
            <div class="header-info">
                <p><strong>合同编号：</strong>{contract_no}</p>
                <p><strong>甲方（采购方）：</strong>{buyer}</p>
                <p><strong>乙方（供应商）：</strong>{supplier}</p>
            </div>
            <div class="header-info">
                <p><strong>签订日期：</strong>{start_date.strftime('%Y年%m月%d日')}</p>
                <p><strong>合同有效期：</strong>{start_date.strftime('%Y.%m.%d')} 至 {end_date.strftime('%Y.%m.%d')}</p>
                <p><strong>付款方式：</strong>月结30天</p>
            </div>
        </div>

        <div class="clause">
            <p><strong>第一条 价格条款</strong></p>
            <p>本合同为框架协议，约定物料单价如附件所示。实际采购以订单为准，但单价不得超过合同约定价格。</p>
        </div>

        <div class="clause">
            <p><strong>第二条 数量条款</strong></p>
            <p>合同总量为预估数量，实际采购以订单为准。单次订单数量不得超过合同约定上限。</p>
        </div>

        <div class="clause">
            <p><strong>第三条 交付条款</strong></p>
            <p>供应商应在订单约定日期内交付货物，发票应在交付后15日内开具。</p>
        </div>

        <h3 style="margin-top: 20px;">合同物料清单及价格表</h3>

        <table>
            <thead>
                <tr>
                    <th>序号</th>
                    <th>物料编码</th>
                    <th>物料名称</th>
                    <th>规格型号</th>
                    <th>单位</th>
                    <th>合同数量上限</th>
                    <th>合同单价</th>
                    <th>预估金额</th>
                </tr>
            </thead>
            <tbody>
                {items_html}
            </tbody>
        </table>

        <div class="summary">
            <p><strong>合同预估总金额：</strong>¥{total:,.2f}</p>
            <p><strong>含税金额（13%）：</strong>¥{total * Decimal("1.13"):,.2f}</p>
        </div>

        <div class="footer">
            <div class="stamp">
                <p>甲方盖章</p>
                <p>{buyer}</p>
                <br>
            </div>
            <div class="stamp">
                <p>乙方盖章</p>
                <p>{supplier}</p>
                <br>
            </div>
        </div>
    </body>
    </html>
    """


def generate_po_html(supplier, buyer, contract_no, po_no, po_date, items) -> str:
    """生成采购订单 HTML"""
    total = calc_total(items, "po_qty", "po_price")
    tax = total * Decimal("0.13")

    items_html = ""
    for item in items:
        subtotal = calc_subtotal(item["po_qty"], item["po_price"])
        items_html += f"""
        <tr>
            <td>{item['item_no']}</td>
            <td>{item['item_code']}</td>
            <td>{item['item_name']}</td>
            <td>{item['spec']}</td>
            <td>{item['unit']}</td>
            <td style="text-align:right">{item['po_qty']}</td>
            <td style="text-align:right">¥{item['po_price']:,.2f}</td>
            <td style="text-align:right">¥{subtotal:,.2f}</td>
        </tr>"""

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: SimSun, serif; font-size: 12px; margin: 20px; }}
            h1 {{ text-align: center; font-size: 18px; margin-bottom: 5px; }}
            .header {{ display: flex; justify-content: space-between; margin-bottom: 15px; }}
            .header-info {{ line-height: 1.8; }}
            table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
            th, td {{ border: 1px solid #000; padding: 6px 8px; font-size: 11px; }}
            th {{ background-color: #f0f0f0; font-weight: bold; }}
            .summary {{ margin-top: 15px; text-align: right; line-height: 2; }}
            .footer {{ margin-top: 30px; display: flex; justify-content: space-between; }}
            .stamp {{ border: 1px dashed #999; padding: 20px; text-align: center; width: 120px; }}
            .contract-ref {{ background-color: #e8f5e9; padding: 8px; margin-bottom: 15px; border: 1px solid #4caf50; }}
        </style>
    </head>
    <body>
        <h1>采 购 订 单</h1>

        <div class="contract-ref">
            <p><strong>关联合同：</strong>{contract_no}</p>
        </div>

        <div class="header">
            <div class="header-info">
                <p><strong>订单编号：</strong>{po_no}</p>
                <p><strong>供应商：</strong>{supplier}</p>
                <p><strong>采购方：</strong>{buyer}</p>
            </div>
            <div class="header-info">
                <p><strong>订单日期：</strong>{po_date.strftime('%Y年%m月%d日')}</p>
                <p><strong>期望交货：</strong>{(po_date + timedelta(days=15)).strftime('%Y年%m月%d日')}</p>
                <p><strong>付款方式：</strong>月结30天</p>
            </div>
        </div>

        <table>
            <thead>
                <tr>
                    <th>序号</th>
                    <th>物料编码</th>
                    <th>物料名称</th>
                    <th>规格型号</th>
                    <th>单位</th>
                    <th>数量</th>
                    <th>单价</th>
                    <th>金额</th>
                </tr>
            </thead>
            <tbody>
                {items_html}
            </tbody>
        </table>

        <div class="summary">
            <p><strong>合计金额：</strong>¥{total:,.2f}</p>
            <p><strong>税额（13%）：</strong>¥{tax:,.2f}</p>
            <p><strong>价税合计：</strong>¥{total + tax:,.2f}</p>
        </div>

        <div class="footer">
            <div class="stamp">
                <p>采购方盖章</p>
                <br><br>
            </div>
            <div class="stamp">
                <p>供应商确认</p>
                <br><br>
            </div>
        </div>
    </body>
    </html>
    """


def generate_invoice_html(supplier, buyer, contract_no, po_no, invoice_no, invoice_date, items) -> str:
    """生成发票 HTML"""
    total = calc_total(items, "invoice_qty", "invoice_price")
    tax = total * Decimal("0.13")

    items_html = ""
    for item in items:
        subtotal = calc_subtotal(item["invoice_qty"], item["invoice_price"])
        items_html += f"""
        <tr>
            <td>{item['item_no']}</td>
            <td>{item['item_code']}</td>
            <td>{item['item_name']}</td>
            <td>{item['spec']}</td>
            <td>{item['unit']}</td>
            <td style="text-align:right">{item['invoice_qty']}</td>
            <td style="text-align:right">¥{item['invoice_price']:,.2f}</td>
            <td style="text-align:right">¥{subtotal:,.2f}</td>
        </tr>"""

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: SimSun, serif; font-size: 12px; margin: 20px; }}
            h1 {{ text-align: center; font-size: 18px; margin-bottom: 5px; }}
            .header {{ display: flex; justify-content: space-between; margin-bottom: 15px; }}
            .header-info {{ line-height: 1.8; }}
            table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
            th, td {{ border: 1px solid #000; padding: 6px 8px; font-size: 11px; }}
            th {{ background-color: #f0f0f0; font-weight: bold; }}
            .summary {{ margin-top: 15px; text-align: right; line-height: 2; }}
            .invoice-header {{ background-color: #fff3cd; padding: 10px; margin-bottom: 15px; border: 1px solid #ffc107; }}
            .contract-ref {{ background-color: #e3f2fd; padding: 8px; margin-bottom: 15px; border: 1px solid #2196f3; }}
        </style>
    </head>
    <body>
        <h1>增 值 税 专 用 发 票</h1>

        <div class="invoice-header">
            <p><strong>发票代码：</strong>3200241100</p>
            <p><strong>发票号码：</strong>{invoice_no}</p>
            <p><strong>开票日期：</strong>{invoice_date.strftime('%Y年%m月%d日')}</p>
        </div>

        <div class="contract-ref">
            <p><strong>关联合同：</strong>{contract_no}</p>
            <p><strong>关联订单：</strong>{po_no}</p>
        </div>

        <div class="header">
            <div class="header-info">
                <p><strong>购买方：</strong>{buyer}</p>
                <p><strong>纳税人识别号：</strong>91320000MA1XXXXX</p>
            </div>
            <div class="header-info">
                <p><strong>销售方：</strong>{supplier}</p>
                <p><strong>纳税人识别号：</strong>91320000MA2XXXXX</p>
            </div>
        </div>

        <table>
            <thead>
                <tr>
                    <th>序号</th>
                    <th>物料编码</th>
                    <th>货物名称</th>
                    <th>规格型号</th>
                    <th>单位</th>
                    <th>数量</th>
                    <th>单价</th>
                    <th>金额</th>
                </tr>
            </thead>
            <tbody>
                {items_html}
            </tbody>
        </table>

        <div class="summary">
            <p><strong>金额合计：</strong>¥{total:,.2f}</p>
            <p><strong>税率：</strong>13%</p>
            <p><strong>税额：</strong>¥{tax:,.2f}</p>
            <p><strong>价税合计：</strong>¥{total + tax:,.2f}</p>
        </div>
    </body>
    </html>
    """


# ============================================================
#  主函数
# ============================================================

def save_html_as_file(html_content: str, filename: str, output_dir: str):
    """保存 HTML 内容到文件"""
    filepath = os.path.join(output_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"  [OK] {filepath}")
    return filepath


def main():
    """生成测试数据"""
    print("=" * 60)
    print("三单匹配测试数据生成器（合同-订单-发票）")
    print("=" * 60)

    # 创建输出目录
    output_dir = os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures", "match")
    output_dir = os.path.abspath(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    print(f"\n输出目录: {output_dir}\n")

    # ──────────────────────────────────────────────────────────
    # 场景1：完全匹配 - 华强电子服务器
    # ──────────────────────────────────────────────────────────
    print("[场景1] 完全匹配 - 华强电子服务器")
    print("  合同单价=订单单价=发票单价，数量在合同范围内")

    sc1_items = [
        {"item_no": 1, "item_code": "MAT-E-001", "item_name": "高性能服务器 Dell R750", "spec": "2U机架式/双路Xeon/256GB内存", "unit": "台",
         "contract_price": Decimal("45000.00"), "contract_qty": 50, "po_qty": 10, "po_price": Decimal("45000.00"), "invoice_qty": 10, "invoice_price": Decimal("45000.00")},
        {"item_no": 2, "item_code": "MAT-E-002", "item_name": "企业级固态硬盘 Samsung PM9A3", "spec": "3.84TB NVMe U.2", "unit": "块",
         "contract_price": Decimal("2800.00"), "contract_qty": 200, "po_qty": 10, "po_price": Decimal("2800.00"), "invoice_qty": 10, "invoice_price": Decimal("2800.00")},
        {"item_no": 3, "item_code": "MAT-E-003", "item_name": "万兆光纤交换机 Huawei CE6850", "spec": "48口万兆+6口40G", "unit": "台",
         "contract_price": Decimal("32000.00"), "contract_qty": 20, "po_qty": 10, "po_price": Decimal("32000.00"), "invoice_qty": 10, "invoice_price": Decimal("32000.00")},
    ]

    save_html_as_file(
        generate_contract_html("华强电子科技有限公司", "星辰采购有限公司", "HT-2026-0001", date(2026, 1, 1), date(2026, 12, 31), sc1_items),
        "scenario1_contract.html", output_dir)
    save_html_as_file(
        generate_po_html("华强电子科技有限公司", "星辰采购有限公司", "HT-2026-0001", "PO-2026-8888", date(2026, 6, 1), sc1_items),
        "scenario1_po.html", output_dir)
    save_html_as_file(
        generate_invoice_html("华强电子科技有限公司", "星辰采购有限公司", "HT-2026-0001", "PO-2026-8888", "INV-2026-8888", date(2026, 6, 20), sc1_items),
        "scenario1_invoice.html", output_dir)

    # ──────────────────────────────────────────────────────────
    # 场景2：价格偏差 - 北京清华同方打印机（发票单价高8%）
    # ──────────────────────────────────────────────────────────
    print("\n[场景2] 价格偏差 - 北京清华同方打印机")
    print("  发票单价 = 合同单价 * 1.08（高8%）")

    sc2_contract_items = [
        {"item_no": 1, "item_code": "MAT-P-001", "item_name": "激光打印机 HP LaserJet Pro M404dn", "spec": "黑白/自动双面/网络打印", "unit": "台",
         "contract_price": Decimal("3500.00"), "contract_qty": 100},
        {"item_no": 2, "item_code": "MAT-P-002", "item_name": "彩色喷墨打印机 Epson L6290", "spec": "墨仓式/复印扫描传真/WiFi", "unit": "台",
         "contract_price": Decimal("2200.00"), "contract_qty": 80},
        {"item_no": 3, "item_code": "MAT-P-003", "item_name": "针式打印机 Epson LQ-630KII", "spec": "80列/平推式/票据打印", "unit": "台",
         "contract_price": Decimal("1800.00"), "contract_qty": 50},
    ]

    sc2_mismatch_items = [
        {**item, "po_qty": 20, "po_price": item["contract_price"],
         "invoice_qty": 20, "invoice_price": item["contract_price"] * Decimal("1.08")}
        for item in sc2_contract_items
    ]

    save_html_as_file(
        generate_contract_html("北京清华同方配件公司", "星辰采购有限公司", "HT-2026-0002", date(2026, 1, 1), date(2026, 12, 31), sc2_contract_items),
        "scenario2_contract.html", output_dir)
    save_html_as_file(
        generate_po_html("北京清华同方配件公司", "星辰采购有限公司", "HT-2026-0002", "PO-2026-9999", date(2026, 5, 15), sc2_mismatch_items),
        "scenario2_po.html", output_dir)
    save_html_as_file(
        generate_invoice_html("北京清华同方配件公司", "星辰采购有限公司", "HT-2026-0002", "PO-2026-9999", "INV-2026-9999", date(2026, 6, 5), sc2_mismatch_items),
        "scenario2_invoice.html", output_dir)

    # ──────────────────────────────────────────────────────────
    # 场景3：超量下单 - 华强电子服务器（超过合同上限）
    # ──────────────────────────────────────────────────────────
    print("\n[场景3] 超量下单 - 华强电子服务器")
    print("  合同上限50台，订单60台")

    sc3_items = [
        {**item, "po_qty": 60, "po_price": item["contract_price"],
         "invoice_qty": 60, "invoice_price": item["contract_price"]}
        for item in sc1_items
    ]

    save_html_as_file(
        generate_contract_html("华强电子科技有限公司", "星辰采购有限公司", "HT-2026-0003", date(2026, 1, 1), date(2026, 12, 31), sc1_items),
        "scenario3_contract.html", output_dir)
    save_html_as_file(
        generate_po_html("华强电子科技有限公司", "星辰采购有限公司", "HT-2026-0003", "PO-2026-7777", date(2026, 4, 10), sc3_items),
        "scenario3_po.html", output_dir)
    save_html_as_file(
        generate_invoice_html("华强电子科技有限公司", "星辰采购有限公司", "HT-2026-0003", "PO-2026-7777", "INV-2026-7777", date(2026, 4, 25), sc3_items),
        "scenario3_invoice.html", output_dir)

    # ──────────────────────────────────────────────────────────
    # 生成 README
    # ──────────────────────────────────────────────────────────
    readme_content = """# 三单匹配测试数据（合同-订单-发票）

## 测试场景

### 场景1：完全匹配
- **供应商**：华强电子科技有限公司
- **产品**：服务器、硬盘、交换机
- **合同号**：HT-2026-0001
- **预期结果**：完全匹配 (OK)

### 场景2：价格偏差
- **供应商**：北京清华同方配件公司
- **产品**：激光打印机、喷墨打印机、针式打印机
- **合同号**：HT-2026-0002
- **问题**：发票单价比合同价高8%
- **预期结果**：价格维度 Critical

### 场景3：超量下单
- **供应商**：华强电子科技有限公司
- **产品**：服务器、硬盘、交换机
- **合同号**：HT-2026-0003
- **问题**：订单60台，超过合同上限50台
- **预期结果**：数量维度 Warning/Critical

## 匹配维度

| 维度 | 规则 | 权重 |
|------|------|------|
| 价格匹配 | PO/发票单价 ≤ 合同单价 | 35% |
| 数量匹配 | PO数量 ≤ 合同上限 | 25% |
| 物料匹配 | PO/发票物料在合同清单内 | 25% |
| 日期匹配 | PO/发票日期在合同期内 | 15% |

## 使用方法

```bash
# 上传三份文件
curl -X POST http://localhost:8000/api/v1/match/upload \\
  -F "contract_file=@scenario2_contract.html" \\
  -F "po_file=@scenario2_po.html" \\
  -F "invoice_file=@scenario2_invoice.html"
```
"""

    readme_path = os.path.join(output_dir, "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(readme_content)
    print(f"\n  [OK] {readme_path}")

    print("\n" + "=" * 60)
    print("生成完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
