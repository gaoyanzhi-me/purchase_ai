"""
供应商测试数据重置脚本（清空旧数据 + 插入新数据）
运行方式: python scripts/reset_suppliers.py
"""

import asyncio
import random
from datetime import datetime, date, timedelta
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.settings import settings

DATABASE_URL = (
    f"mysql+aiomysql://{settings.mysql_user}:{settings.mysql_password}"
    f"@{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}"
    f"?charset=utf8mb4"
)

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# ============================================================
# 测试数据定义
# ============================================================

SUPPLIERS = [
    ("SUP-001", "深圳优品电子科技有限公司", "IT设备", "张伟", "13800138001", "zhangwei@youpin.com", "深圳市南山区科技园南路88号", 5000, 2015, "计算机及配件、办公设备销售", "91440300MA5F3XXX01", "张伟"),
    ("SUP-002", "广州华创信息技术有限公司", "IT设备", "李娜", "13800138002", "lina@huachuang.com", "广州市天河区科韵路100号", 3000, 2016, "信息技术服务、软件开发", "91440100MA5GXXXX02", "李明"),
    ("SUP-003", "上海鼎盛办公用品有限公司", "办公用品", "王芳", "13800138003", "wangfang@dingsheng.com", "上海市浦东新区张江高科技园区", 2000, 2014, "办公用品及耗材销售", "91310115MA1HXXXX03", "王建国"),
    ("SUP-004", "北京中科智达科技有限公司", "IT设备", "赵强", "13800138004", "zhaoqiang@zhikeda.com", "北京市海淀区中关村大街1号", 8000, 2012, "计算机软硬件及外围设备", "91110108MA00XXXX04", "赵志强"),
    ("SUP-005", "杭州数联网络科技有限公司", "IT设备", "孙丽", "13800138005", "sunli@shulian.com", "杭州市西湖区文三路478号", 4000, 2017, "网络设备及解决方案", "91330100MA2XXXXX05", "孙建"),
    ("SUP-006", "成都博瑞电子有限公司", "电子元器件", "周杰", "13800138006", "zhoujie@borui.com", "成都市高新区天府大道中段", 6000, 2013, "电子元器件及模块销售", "91510100MA6XXXXX06", "周明"),
    ("SUP-007", "武汉光谷精密机械有限公司", "机械设备", "吴敏", "13800138007", "wumin@guanggu.com", "武汉市东湖高新区光谷大道", 10000, 2010, "精密机械设备及零部件", "91420100MAXXXX07", "吴强"),
    ("SUP-008", "南京紫金包装材料有限公司", "包装材料", "郑华", "13800138008", "zhenghua@zijin.com", "南京市江宁区将军大道", 2500, 2018, "包装材料及制品销售", "91320115MA1XXXXX08", "郑伟"),
    ("SUP-009", "天津滨海五金工具有限公司", "五金工具", "陈刚", "13800138009", "chengang@binhai.com", "天津市滨海新区开发区", 3500, 2015, "五金工具及机电产品", "91120116MA0XXXXX09", "陈明"),
    ("SUP-010", "苏州工业园区化工有限公司", "化工原料", "林静", "13800138010", "linjing@sipchem.com", "苏州工业园区星湖街328号", 7000, 2011, "化工原料及精细化工品", "91320594MA1XXXXX10", "林伟"),
    ("SUP-011", "深圳创想科技有限公司", "IT设备", "黄磊", "13800138011", "huanglei@chuangxiang.com", "深圳市福田区华强北路200号", 4500, 2016, "计算机及周边设备", "91440300MA5EXXXX11", "黄明"),
    ("SUP-012", "上海通用办公设备公司", "办公用品", "刘洋", "13800138012", "liuyang@tongyong.com", "上海市徐汇区漕河泾开发区", 2800, 2017, "办公设备及用品销售", "91310104MA1XXXXX12", "刘建国"),
    ("SUP-013", "广州天河电子有限公司", "电子元器件", "杨帆", "13800138013", "yangfan@tianhe.com", "广州市黄埔区科学城", 5500, 2014, "电子元器件、集成电路", "91440112MA5XXXXX13", "杨明"),
    ("SUP-014", "北京中关村软件有限公司", "IT设备", "徐峰", "13800138014", "xufeng@zgcsoft.com", "北京市朝阳区望京科技园", 9000, 2011, "软件开发及IT服务", "91110105MA0XXXXX14", "徐强"),
    ("SUP-015", "杭州阿里云配件有限公司", "IT设备", "马丽", "13800138015", "mali@aliyun.com", "杭州市余杭区文一西路969号", 6500, 2015, "云计算设备及配件", "91330110MA2XXXXX15", "马超"),
    ("SUP-016", "成都蜀都精密仪器有限公司", "机械设备", "何勇", "13800138016", "heyong@shudu.com", "成都市武侯区科华北路88号", 8500, 2012, "精密仪器及检测设备", "91510107MA6XXXXX16", "何明"),
    ("SUP-017", "武汉华星光电配件有限公司", "电子元器件", "朱婷", "13800138017", "zhuting@huaxing.com", "武汉市洪山区光谷软件园", 3800, 2018, "光电产品及配件", "91420111MA4XXXXX17", "朱强"),
    ("SUP-018", "南京金陵包装有限公司", "包装材料", "胡伟", "13800138018", "huwei@jinling.com", "南京市栖霞区经济技术开发区", 2200, 2019, "包装设计及材料供应", "91320113MA1XXXXX18", "胡明"),
    ("SUP-019", "天津天工机械有限公司", "机械设备", "罗刚", "13800138019", "luogang@tiangong.com", "天津市西青区中北工业园", 12000, 2009, "工业机械设备制造", "91120111MA0XXXXX19", "罗明"),
    ("SUP-020", "苏州苏净化工有限公司", "化工原料", "谢静", "13800138020", "xiejing@sujing.com", "苏州高新区科技城", 5800, 2013, "化工产品及环保材料", "91320505MA1XXXXX20", "谢伟"),
    ("SUP-021", "深圳腾讯配件有限公司", "IT设备", "曹磊", "13800138021", "caolei@tencent.com", "深圳市南山区高新科技园中区", 7500, 2014, "计算机配件及周边", "91440300MA5EXXXX21", "曹明"),
    ("SUP-022", "上海复旦微电子有限公司", "电子元器件", "许峰", "13800138022", "xufeng@fudan.com", "上海市杨浦区国定路400号", 4200, 2016, "微电子及芯片设计", "91310110MA1XXXXX22", "许强"),
    ("SUP-023", "广州珠江办公家具有限公司", "办公用品", "邓小平", "13800138023", "dengxp@zhujiang.com", "广州市白云区太和镇工业区", 3200, 2017, "办公家具及配件", "91440111MA5XXXXX23", "邓明"),
    ("SUP-024", "北京清华同方配件公司", "IT设备", "韩磊", "13800138024", "hanlei@tsinghua.com", "北京市海淀区五道口45号", 5500, 2013, "计算机及网络设备", "91110108MA0XXXXX24", "韩明"),
    ("SUP-025", "杭州海康威视配件有限公司", "电子元器件", "蔡明", "13800138025", "caiming@hikvision.com", "杭州市滨江区阡陌路555号", 6800, 2015, "安防监控设备配件", "91330108MA2XXXXX25", "蔡强"),
]

ITEMS = [
    ("笔记本电脑", "NB-001", 4500, 8000),
    ("台式电脑主机", "PC-001", 3500, 6000),
    ("显示器", "MN-001", 1200, 3000),
    ("打印机", "PR-001", 2000, 5000),
    ("复印机", "CP-001", 8000, 25000),
    ("投影仪", "PJ-001", 3000, 15000),
    ("服务器", "SV-001", 15000, 50000),
    ("交换机", "SW-001", 800, 5000),
    ("路由器", "RT-001", 300, 2000),
    ("键盘鼠标套装", "KB-001", 100, 500),
    ("办公桌", "DK-001", 800, 3000),
    ("办公椅", "CH-001", 500, 2000),
    ("文件柜", "FC-001", 600, 2500),
    ("A4打印纸", "PP-001", 20, 50),
    ("墨盒硒鼓", "TK-001", 150, 800),
    ("网线", "NW-001", 50, 200),
    ("电源线", "PW-001", 30, 150),
    ("螺丝螺母", "SC-001", 5, 20),
    ("电容电阻", "EC-001", 1, 10),
    ("集成电路芯片", "IC-001", 20, 500),
]

QUALIFICATIONS = [
    ("ISO9001质量管理体系认证", "certification", "中国质量认证中心", "A"),
    ("ISO14001环境管理体系认证", "certification", "中国环境科学研究院", "A"),
    ("ISO45001职业健康安全认证", "certification", "中国安全生产科学研究院", "B"),
    ("高新技术企业认定", "certification", "科技部", "A"),
    ("营业执照", "license", "市场监督管理局", "A"),
    ("税务登记证", "license", "税务局", "A"),
    ("CCC强制认证", "certification", "中国质量认证中心", "A"),
    ("CE认证", "certification", "SGS", "B"),
    ("RoHS认证", "certification", "TÜV", "B"),
    ("行业准入许可证", "license", "工信部", "A"),
]


async def reset_and_seed():
    """清空旧数据并插入新数据"""
    async with async_session() as session:
        async with session.begin():
            print("清空供应商相关表...")
            await session.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
            await session.execute(text("TRUNCATE TABLE supplier_quality_metric"))
            await session.execute(text("TRUNCATE TABLE supplier_delivery_record"))
            await session.execute(text("TRUNCATE TABLE supplier_quotation"))
            await session.execute(text("TRUNCATE TABLE supplier_qualification"))
            await session.execute(text("TRUNCATE TABLE supplier"))
            await session.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
            print("  > 清空完成")

            # 1. 插入供应商主表
            print("插入供应商数据...")
            for s in SUPPLIERS:
                await session.execute(text("""
                    INSERT INTO supplier (supplier_code, supplier_name, category, contact, phone, email, address,
                        registered_capital, established_year, business_scope, tax_no, legal_representative,
                        supplier_status, tenant_id, created_at, updated_at)
                    VALUES (:code, :name, :category, :contact, :phone, :email, :address,
                        :capital, :year, :scope, :tax_no, :legal,
                        'active', 1, NOW(), NOW())
                """), {
                    "code": s[0], "name": s[1], "category": s[2], "contact": s[3],
                    "phone": s[4], "email": s[5], "address": s[6],
                    "capital": s[7], "year": s[8], "scope": s[9],
                    "tax_no": s[10], "legal": s[11],
                })
            print(f"  > 插入 {len(SUPPLIERS)} 家供应商")

            # 获取插入的供应商ID
            result = await session.execute(text("SELECT id, supplier_name FROM supplier ORDER BY id"))
            supplier_rows = result.fetchall()

            # 2. 插入供应商资质
            qual_count = 0
            for supplier_id, _ in supplier_rows:
                num_quals = random.randint(2, 4)
                selected = random.sample(QUALIFICATIONS, num_quals)
                for q in selected:
                    cert_date = date.today() - timedelta(days=random.randint(30, 730))
                    expiry_date = cert_date + timedelta(days=random.randint(365, 1095))
                    await session.execute(text("""
                        INSERT INTO supplier_qualification (supplier_id, qualification_name, qualification_type,
                            issuing_authority, certification_date, expiry_date, qualification_level, tenant_id, created_at)
                        VALUES (:sid, :name, :type, :authority, :cert_date, :expiry, :level, 1, NOW())
                    """), {
                        "sid": supplier_id, "name": q[0], "type": q[1], "authority": q[2],
                        "cert_date": cert_date, "expiry": expiry_date, "level": q[3],
                    })
                    qual_count += 1
            print(f"  > 插入 {qual_count} 条资质记录")

            # 3. 插入报价记录
            quote_count = 0
            for supplier_id, _ in supplier_rows:
                num_quotes = random.randint(3, 6)
                selected_items = random.sample(ITEMS, num_quotes)
                for item in selected_items:
                    base_price = random.uniform(item[2], item[3])
                    discount = random.uniform(0.85, 1.0)
                    final_price = base_price * discount
                    valid_from = date.today() - timedelta(days=random.randint(0, 30))
                    valid_until = valid_from + timedelta(days=random.randint(60, 180))
                    await session.execute(text("""
                        INSERT INTO supplier_quotation (supplier_id, item_name, item_code, unit_price, currency,
                            discount, final_price, min_quantity, valid_from, valid_until, tenant_id, created_at)
                        VALUES (:sid, :item_name, :item_code, :price, 'CNY', :discount, :final, :min_qty, :from, :until, 1, NOW())
                    """), {
                        "sid": supplier_id, "item_name": item[0], "item_code": item[1],
                        "price": round(base_price, 2), "discount": round(discount, 4),
                        "final": round(final_price, 2), "min_qty": random.randint(1, 10),
                        "from": valid_from, "until": valid_until,
                    })
                    quote_count += 1
            print(f"  > 插入 {quote_count} 条报价记录")

            # 4. 插入交付记录
            delivery_count = 0
            for supplier_id, _ in supplier_rows:
                num_deliveries = random.randint(5, 15)
                for j in range(num_deliveries):
                    promised = date.today() - timedelta(days=random.randint(30, 365))
                    if random.random() < 0.7:
                        actual = promised
                        is_on_time = True
                        delay = 0
                    else:
                        delay = random.randint(1, 15)
                        actual = promised + timedelta(days=delay)
                        is_on_time = False
                    total_qty = random.randint(10, 500)
                    delivered_qty = total_qty if is_on_time else int(total_qty * random.uniform(0.8, 1.0))
                    order_no = f"PO-{random.randint(10000, 99999)}"
                    await session.execute(text("""
                        INSERT INTO supplier_delivery_record (supplier_id, order_no, promised_date, actual_date,
                            is_on_time, delay_days, total_quantity, delivered_quantity, tenant_id, created_at)
                        VALUES (:sid, :order, :promised, :actual, :on_time, :delay, :total, :delivered, 1, NOW())
                    """), {
                        "sid": supplier_id, "order": order_no, "promised": promised,
                        "actual": actual, "on_time": is_on_time, "delay": delay,
                        "total": total_qty, "delivered": delivered_qty,
                    })
                    delivery_count += 1
            print(f"  > 插入 {delivery_count} 条交付记录")

            # 5. 插入质量指标
            quality_count = 0
            for supplier_id, _ in supplier_rows:
                num_metrics = random.randint(2, 4)
                for j in range(num_metrics):
                    period_start = date.today() - timedelta(days=random.randint(90, 365))
                    period_end = period_start + timedelta(days=random.randint(30, 90))
                    total_inspected = random.randint(100, 2000)
                    qual_rate = random.uniform(0.85, 0.99)
                    passed = int(total_inspected * qual_rate)
                    return_rate = 1 - qual_rate
                    complaint = random.randint(0, 5)
                    grade = "A" if qual_rate >= 0.95 else ("B" if qual_rate >= 0.90 else ("C" if qual_rate >= 0.85 else "D"))
                    await session.execute(text("""
                        INSERT INTO supplier_quality_metric (supplier_id, total_inspected, passed_quantity,
                            qualification_rate, return_rate, complaint_count, quality_grade,
                            period_start, period_end, tenant_id, created_at)
                        VALUES (:sid, :total, :passed, :qual_rate, :return_rate, :complaint, :grade,
                            :start, :end, 1, NOW())
                    """), {
                        "sid": supplier_id, "total": total_inspected, "passed": passed,
                        "qual_rate": round(qual_rate, 4), "return_rate": round(return_rate, 4),
                        "complaint": complaint, "grade": grade,
                        "start": period_start, "end": period_end,
                    })
                    quality_count += 1
            print(f"  > 插入 {quality_count} 条质量指标")

        print("\n[OK] 所有测试数据重置完成！")
        print(f"   - 供应商: {len(SUPPLIERS)} 家")
        print(f"   - 资质: {qual_count} 条")
        print(f"   - 报价: {quote_count} 条")
        print(f"   - 交付: {delivery_count} 条")
        print(f"   - 质量: {quality_count} 条")


async def main():
    try:
        await reset_and_seed()
    except Exception as e:
        print(f"[ERROR] 操作失败: {e}")
        raise
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
