# backend/scripts/seed_all.py
"""
全量种子数据脚本 — 建表 + 所有业务数据

用法：
    cd backend
    python -m scripts.seed_all          # 建表 + 种子（幂等）

设计原则：
    - 幂等: 所有步骤可重复执行，不会重复插入
    - 顺序: sys_user → sys_role → sys_permission → sys_user_role → sys_role_permission
            → supplier → supplier_* → purchase_order → purchase_order_item
            → contract → invoice → stock → stock_transaction → budget → budget_transaction
            → system_config
    - 安全: 密码使用 bcrypt 哈希
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from decimal import Decimal
from datetime import date, datetime, timedelta
import random

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from loguru import logger

from backend.core.database import AsyncSessionLocal, engine
from backend.core.security import hash_password
from backend.model.base import Base

# ── 导入所有模型确保注册 ──
from backend.model.user import User
from backend.model.role import Role, UserRole
from backend.model.permission import Permission, RolePermission
from backend.model.system_config import SystemConfig
from backend.model.supplier import (
    Supplier, SupplierQualification, SupplierQuotation,
    SupplierDeliveryRecord, SupplierQualityMetric,
)
from backend.model.purchase_order import PurchaseOrder, PurchaseOrderItem
from backend.model.contract import Contract
from backend.model.invoice import Invoice
from backend.model.inventory import Stock, StockTransaction
from backend.model.budget import Budget, BudgetTransaction
from backend.model.match_batch import MatchBatch, MatchDocument, MatchDiscrepancy
from backend.model.session import ChatSession
from backend.model.login_log import LoginLog
from backend.model.conversation_memory import ConversationMemory

TENANT_ID = 1

random.seed(2026)


# ============================================================
#  工具函数
# ============================================================

async def table_has_rows(session: AsyncSession, model) -> bool:
    """检查表是否已有数据（幂等判断）"""
    result = await session.execute(select(func.count()).select_from(model))
    return result.scalar() > 0


async def get_role_map(session: AsyncSession) -> dict[str, int]:
    """获取角色编码 → ID 映射"""
    result = await session.execute(select(Role))
    return {r.role_code: r.id for r in result.scalars().all()}


async def get_perm_map(session: AsyncSession) -> dict[str, int]:
    """获取权限编码 → ID 映射"""
    result = await session.execute(select(Permission))
    return {p.permission_code: p.id for p in result.scalars().all()}


async def get_supplier_ids(session: AsyncSession) -> list[int]:
    """获取所有供应商ID"""
    result = await session.execute(select(Supplier.id))
    return [r[0] for r in result.all()]


async def get_user_id(session: AsyncSession, username: str = "admin") -> int:
    result = await session.execute(select(User.id).where(User.username == username))
    return result.scalar_one()


async def get_po_ids(session: AsyncSession) -> list[int]:
    result = await session.execute(select(PurchaseOrder.id))
    return [r[0] for r in result.all()]


# ============================================================
#  步骤 1: 建表
# ============================================================

async def step_create_tables():
    """创建所有数据库表"""
    logger.info("=" * 60)
    logger.info("Step 1: 创建数据库表...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("  ✅ 所有表创建/验证完成")


# ============================================================
#  步骤 2: 预置管理员账号
# ============================================================

async def step_seed_user():
    """预置管理员账号（幂等）"""
    logger.info("-" * 40)
    logger.info("Step 2: 预置管理员账号...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, User):
            logger.info("  用户表已有数据，跳过")
            return

        user = User(
            username="admin",
            email="admin@purchase.local",
            hashed_password=hash_password("admin123"),
            phone="13800000001",
            is_active=True,
        )
        session.add(user)
        await session.commit()
        logger.info(f"  ✅ 管理员账号: admin / admin123 (id={user.id})")


# ============================================================
#  步骤 3: 角色种子数据
# ============================================================

ROLES = [
    ("ROLE_ADMIN", "超级管理员", "系统最高权限，管理所有模块"),
    ("ROLE_PURCHASE_MANAGER", "采购经理", "采购订单审批、供应商管理"),
    ("ROLE_PURCHASER", "采购员", "采购订单创建、供应商查询"),
    ("ROLE_FINANCE", "财务审计", "预算管理、发票审核、三单匹配"),
    ("ROLE_WAREHOUSE", "仓管员", "库存管理、出入库操作"),
    ("ROLE_USER", "普通用户", "只读查看权限"),
]


async def step_seed_roles():
    """角色种子数据（幂等）"""
    logger.info("-" * 40)
    logger.info("Step 3: 角色种子数据...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, Role):
            logger.info("  角色表已有数据，跳过")
            return

        for code, name, desc in ROLES:
            session.add(Role(role_code=code, role_name=name, description=desc, tenant_id=TENANT_ID))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(ROLES)} 个角色")


# ============================================================
#  步骤 4: 权限种子数据
# ============================================================

PERMISSIONS = [
    # 采购管理
    (None, "purchase:menu", "采购管理", "menu", "/purchase", "ShoppingCart", 1),
    (None, "purchase:order:menu", "采购订单", "menu", "/purchase/order", None, 11),
    (None, "purchase:order:list", "订单列表", "button", None, None, 12),
    (None, "purchase:order:create", "创建订单", "button", None, None, 13),
    (None, "purchase:order:approve", "审批订单", "button", None, None, 14),
    (None, "purchase:order:delete", "删除订单", "button", None, None, 15),
    (None, "purchase:order:read", "查看订单详情", "api", "GET /api/v1/order/*", None, 16),
    (None, "purchase:order:write", "修改订单", "api", "POST|PUT /api/v1/order/*", None, 17),

    # 供应商管理
    (None, "supplier:menu", "供应商管理", "menu", "/supplier", "UserFilled", 2),
    (None, "supplier:list", "供应商列表", "button", None, None, 21),
    (None, "supplier:create", "添加供应商", "button", None, None, 22),
    (None, "supplier:evaluate", "供应商评估", "button", None, None, 23),
    (None, "supplier:read", "查看供应商详情", "api", "GET /api/v1/supplier/*", None, 24),
    (None, "supplier:write", "修改供应商", "api", "POST|PUT /api/v1/supplier/*", None, 25),

    # 库存管理
    (None, "inventory:menu", "库存管理", "menu", "/inventory", "Box", 3),
    (None, "inventory:list", "库存列表", "button", None, None, 31),
    (None, "inventory:create", "入库操作", "button", None, None, 32),
    (None, "inventory:read", "查看库存", "api", "GET /api/v1/inventory/*", None, 33),
    (None, "inventory:write", "修改库存", "api", "POST|PUT /api/v1/inventory/*", None, 34),

    # 预算管理
    (None, "budget:menu", "预算管理", "menu", "/budget", "Money", 4),
    (None, "budget:list", "预算列表", "button", None, None, 41),
    (None, "budget:validate", "预算校验", "button", None, None, 42),
    (None, "budget:read", "查看预算", "api", "GET /api/v1/budget/*", None, 43),
    (None, "budget:write", "修改预算", "api", "POST|PUT /api/v1/budget/*", None, 44),

    # 三单匹配
    (None, "match:menu", "三单匹配", "menu", "/match", "DocumentChecked", 5),
    (None, "match:upload", "上传文件匹配", "button", None, None, 51),
    (None, "match:history", "匹配历史", "button", None, None, 52),
    (None, "match:read", "查看匹配结果", "api", "GET /api/v1/match/*", None, 53),
    (None, "match:write", "执行匹配", "api", "POST /api/v1/match/*", None, 54),

    # 系统管理
    (None, "system:menu", "系统管理", "menu", "/system", "Setting", 6),
    (None, "system:config:read", "查看配置", "api", "GET /api/v1/system/config", None, 61),
    (None, "system:config:write", "修改配置", "api", "POST|PUT /api/v1/system/config", None, 62),
    (None, "system:user:read", "查看用户", "api", "GET /api/v1/user/*", None, 63),
    (None, "system:role:read", "查看角色权限", "api", "GET /api/v1/role/*", None, 64),
]


async def step_seed_permissions():
    """权限种子数据（幂等）"""
    logger.info("-" * 40)
    logger.info("Step 4: 权限种子数据...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, Permission):
            logger.info("  权限表已有数据，跳过")
            return

        perm_map: dict[str, int] = {}  # code → id
        for parent_code, code, name, ptype, path, icon, sort in PERMISSIONS:
            parent_id = perm_map.get(parent_code) if parent_code else None
            perm = Permission(
                parent_id=parent_id,
                permission_code=code,
                permission_name=name,
                permission_type=ptype,
                resource_path=path,
                icon=icon,
                sort_order=sort,
            )
            session.add(perm)
            await session.flush()
            perm_map[code] = perm.id

        await session.commit()
        logger.info(f"  ✅ 创建 {len(PERMISSIONS)} 条权限")


# ============================================================
#  步骤 5: 用户角色关联
# ============================================================

async def step_seed_user_role():
    """admin → ROLE_ADMIN"""
    logger.info("-" * 40)
    logger.info("Step 5: 用户角色关联...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, UserRole):
            logger.info("  用户角色关联表已有数据，跳过")
            return

        user_id = await get_user_id(session)
        role_map = await get_role_map(session)
        session.add(UserRole(user_id=user_id, role_id=role_map["ROLE_ADMIN"]))
        await session.commit()
        logger.info(f"  ✅ admin → ROLE_ADMIN")


# ============================================================
#  步骤 6: 角色权限关联 — ROLE_ADMIN 拥有全部权限
# ============================================================

async def step_seed_role_permissions():
    """角色权限关联"""
    logger.info("-" * 40)
    logger.info("Step 6: 角色权限关联...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, RolePermission):
            logger.info("  角色权限关联表已有数据，跳过")
            return

        role_map = await get_role_map(session)
        perm_map = await get_perm_map(session)

        admin_role_id = role_map["ROLE_ADMIN"]
        for perm_code, perm_id in perm_map.items():
            session.add(RolePermission(role_id=admin_role_id, permission_id=perm_id))

        # 采购经理: 采购 + 供应商 + 预算只读 + 库存只读
        pm_role_id = role_map["ROLE_PURCHASE_MANAGER"]
        pm_perms = [c for c in perm_map if c.startswith("purchase:") or c.startswith("supplier:")
                     or c in ("budget:read", "inventory:read")]
        for pc in pm_perms:
            session.add(RolePermission(role_id=pm_role_id, permission_id=perm_map[pc]))

        # 采购员: 采购订单创建/查看 + 供应商查看
        purchaser_id = role_map["ROLE_PURCHASER"]
        purchaser_perms = [c for c in perm_map if c in (
            "purchase:menu", "purchase:order:menu", "purchase:order:list",
            "purchase:order:create", "purchase:order:read",
            "supplier:menu", "supplier:list", "supplier:read",
        )]
        for pc in purchaser_perms:
            session.add(RolePermission(role_id=purchaser_id, permission_id=perm_map[pc]))

        # 财务: 预算 + 三单匹配 + 发票
        finance_id = role_map["ROLE_FINANCE"]
        finance_perms = [c for c in perm_map if c.startswith("budget:") or c.startswith("match:")
                          or c in ("purchase:order:read", "supplier:read")]
        for pc in finance_perms:
            session.add(RolePermission(role_id=finance_id, permission_id=perm_map[pc]))

        # 仓管员: 库存
        wh_id = role_map["ROLE_WAREHOUSE"]
        wh_perms = [c for c in perm_map if c.startswith("inventory:")]
        for pc in wh_perms:
            session.add(RolePermission(role_id=wh_id, permission_id=perm_map[pc]))

        # 普通用户: 全部只读
        user_id = role_map["ROLE_USER"]
        read_perms = [c for c in perm_map if c.endswith(":read") or c.endswith(":list")]
        for pc in read_perms:
            session.add(RolePermission(role_id=user_id, permission_id=perm_map[pc]))

        await session.commit()
        logger.info("  ✅ 角色权限关联完成（6 个角色）")


# ============================================================
#  步骤 7: 供应商种子数据
# ============================================================

SUPPLIERS = [
    {"code": "SUP-001", "name": "深圳优品电子科技有限公司", "category": "电子元器件", "contact": "张明", "phone": "13800138001", "email": "zhangming@youpin-dz.cn", "address": "深圳市南山区科技园南路88号", "capital": 5000, "year": 2010, "scope": "集成电路、电子元器件研发生产销售", "tax": "91440300MA5ABC1234", "legal": "张建国"},
    {"code": "SUP-002", "name": "上海华诚精密机械有限公司", "category": "精密加工件", "contact": "李伟", "phone": "13700137001", "email": "liwei@huacheng-jm.cn", "address": "上海市浦东新区张江高科技园区", "capital": 8000, "year": 2005, "scope": "精密机械零部件加工制造", "tax": "91310000MA5DEF5678", "legal": "李建国"},
    {"code": "SUP-003", "name": "广州瑞达包装材料有限公司", "category": "包装材料", "contact": "王芳", "phone": "13600136001", "email": "wangfang@ruida-pack.cn", "address": "广州市黄埔区科学城香雪大道", "capital": 2000, "year": 2015, "scope": "各类包装材料生产销售", "tax": "91440100MA5GHI9012", "legal": "王志强"},
    {"code": "SUP-004", "name": "北京神州信息技术有限公司", "category": "IT设备", "contact": "赵强", "phone": "13500135001", "email": "zhaoqiang@shenzhou-it.cn", "address": "北京市海淀区中关村软件园", "capital": 15000, "year": 2002, "scope": "服务器、网络设备、IT解决方案", "tax": "91110000MA5JKL3456", "legal": "赵建国"},
    {"code": "SUP-005", "name": "杭州明达办公用品有限公司", "category": "办公耗材", "contact": "陈梅", "phone": "13400134001", "email": "chenmei@mingda-oa.cn", "address": "杭州市西湖区文三路", "capital": 500, "year": 2018, "scope": "办公用品、耗材批发零售", "tax": "91330000MA5MNO7890", "legal": "陈建国"},
    {"code": "SUP-006", "name": "成都鑫源化工有限公司", "category": "化工原料", "contact": "刘刚", "phone": "13300133001", "email": "liugang@xinyuan-hg.cn", "address": "成都市高新区天府大道", "capital": 10000, "year": 2008, "scope": "化工原料、试剂研发生产", "tax": "91510000MA5PQR1234", "legal": "刘建国"},
    {"code": "SUP-007", "name": "武汉博远物流设备有限公司", "category": "物流设备", "contact": "周磊", "phone": "13200132001", "email": "zhoulei@boyuan-wl.cn", "address": "武汉市东湖高新区光谷大道", "capital": 6000, "year": 2012, "scope": "物流设备、仓储货架生产安装", "tax": "91420000MA5STU5678", "legal": "周建国"},
    {"code": "SUP-008", "name": "东莞联达五金制品有限公司", "category": "五金标准件", "contact": "吴敏", "phone": "13100131001", "email": "wumin@lianda-wj.cn", "address": "东莞市长安镇振安路", "capital": 1500, "year": 2016, "scope": "五金标准件、紧固件生产销售", "tax": "91441900MA5VWX9012", "legal": "吴建国"},
]


async def step_seed_suppliers():
    """供应商种子数据"""
    logger.info("-" * 40)
    logger.info("Step 7: 供应商种子数据...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, Supplier):
            logger.info("  供应商表已有数据，跳过")
            return

        for s in SUPPLIERS:
            session.add(Supplier(
                supplier_code=s["code"],
                supplier_name=s["name"],
                category=s["category"],
                contact=s["contact"],
                phone=s["phone"],
                email=s["email"],
                address=s["address"],
                registered_capital=Decimal(s["capital"]) * 10000,
                established_year=s["year"],
                business_scope=s["scope"],
                tax_no=s["tax"],
                legal_representative=s["legal"],
                supplier_status="active",
                tenant_id=TENANT_ID,
            ))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(SUPPLIERS)} 个供应商")


# ============================================================
#  步骤 8: 供应商资质
# ============================================================

async def step_seed_qualifications():
    """供应商资质"""
    logger.info("-" * 40)
    logger.info("Step 8: 供应商资质...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, SupplierQualification):
            logger.info("  供应商资质表已有数据，跳过")
            return

        sids = await get_supplier_ids(session)
        quals = [
            (sids[0], "ISO9001质量管理体系", "体系认证", "SGS", date(2024, 1, 15), date(2027, 1, 14), "A级"),
            (sids[0], "IATF16949汽车行业认证", "行业认证", "TÜV Rheinland", date(2023, 6, 1), date(2026, 5, 31), "B级"),
            (sids[1], "ISO9001质量管理体系", "体系认证", "BSI", date(2023, 3, 20), date(2026, 3, 19), "A级"),
            (sids[1], "AS9100航空航天认证", "行业认证", "TÜV SÜD", date(2024, 9, 10), date(2027, 9, 9), "A级"),
            (sids[2], "ISO14001环境管理体系", "体系认证", "SGS", date(2024, 5, 1), date(2027, 4, 30), "B级"),
            (sids[3], "ISO27001信息安全认证", "体系认证", "DNV", date(2023, 11, 1), date(2026, 10, 31), "A级"),
            (sids[3], "CMMI Level 3", "行业认证", "CMMI Institute", date(2024, 2, 15), date(2027, 2, 14), "B级"),
            (sids[4], "ISO9001质量管理体系", "体系认证", "SGS", date(2024, 7, 1), date(2027, 6, 30), "C级"),
            (sids[5], "ISO9001质量管理体系", "体系认证", "BSI", date(2023, 8, 15), date(2026, 8, 14), "A级"),
            (sids[5], "危险化学品经营许可证", "行政许可", "应急管理局", date(2024, 1, 1), date(2027, 12, 31), None),
            (sids[6], "ISO9001质量管理体系", "体系认证", "SGS", date(2024, 4, 10), date(2027, 4, 9), "B级"),
            (sids[7], "ISO9001质量管理体系", "体系认证", "SGS", date(2023, 12, 1), date(2026, 11, 30), "C级"),
        ]
        for q in quals:
            session.add(SupplierQualification(
                supplier_id=q[0], qualification_name=q[1], qualification_type=q[2],
                issuing_authority=q[3], certification_date=q[4], expiry_date=q[5],
                qualification_level=q[6], tenant_id=TENANT_ID,
            ))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(quals)} 条资质记录")


# ============================================================
#  步骤 9: 供应商报价
# ============================================================

MATERIALS = [
    ("MAT-001", "MCU芯片 STM32F407VGT6", 85.50, "颗", "半导体"),
    ("MAT-002", "DDR4内存颗粒 8Gb", 28.30, "颗", "半导体"),
    ("MAT-003", "精密轴承 6205-2RS", 12.80, "个", "机械零件"),
    ("MAT-004", "铝合金法兰盘 DN50", 156.00, "件", "机械零件"),
    ("MAT-005", "瓦楞纸箱 600x400x300mm", 2.35, "个", "包装材料"),
    ("MAT-006", "PE缠绕膜 50cm×300m", 4.20, "卷", "包装材料"),
    ("MAT-007", "企业级SSD 1.92TB", 3200.00, "块", "IT设备"),
    ("MAT-008", "千兆以太网交换机 24口", 1850.00, "台", "IT设备"),
    ("MAT-009", "A4复印纸 70g 500张/包", 18.90, "包", "办公耗材"),
    ("MAT-010", "硒鼓 HP 26A 黑色", 420.00, "个", "办公耗材"),
    ("MAT-011", "工业酒精 99.5% 500ml", 15.60, "瓶", "化工原料"),
    ("MAT-012", "环氧树脂 AB胶 1kg套装", 45.80, "套", "化工原料"),
    ("MAT-013", "重型货架 2000×600×2000mm", 850.00, "组", "物流设备"),
    ("MAT-014", "手动液压叉车 2吨", 3500.00, "台", "物流设备"),
    ("MAT-015", "不锈钢螺栓 M8×30", 0.15, "个", "五金标准件"),
    ("MAT-016", "碳钢平垫圈 M8", 0.03, "个", "五金标准件"),
    ("MAT-017", "FPGA芯片 XC7K325T", 1200.00, "片", "半导体"),
    ("MAT-018", "工业触摸屏 10寸", 680.00, "台", "IT设备"),
    ("MAT-019", "防静电包装袋 300×400mm", 0.85, "个", "包装材料"),
    ("MAT-020", "液压油 ISO VG46 200L", 3200.00, "桶", "化工原料"),
]


async def step_seed_quotations():
    """供应商报价"""
    logger.info("-" * 40)
    logger.info("Step 9: 供应商报价...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, SupplierQuotation):
            logger.info("  供应商报价表已有数据，跳过")
            return

        sids = await get_supplier_ids(session)
        # 每个供应商报 2-4 种物料
        mapping = [
            (0, [0, 16, 1]), (1, [2, 3]), (2, [4, 5, 18]),
            (3, [6, 7, 17, 19]), (4, [8, 9]), (5, [10, 11]),
            (6, [12, 13]), (7, [14, 15]),
        ]

        count = 0
        since = date(2026, 1, 1)
        for si, mi_list in mapping:
            for mi in mi_list:
                m = MATERIALS[mi]
                # 价格在基准价 ±5% 内浮动
                price = Decimal(str(round(m[2] * random.uniform(0.93, 1.07), 4)))
                discount = Decimal(str(round(random.uniform(0, 0.1), 4)))
                final = round(price * (1 - discount), 4)
                session.add(SupplierQuotation(
                    supplier_id=sids[si],
                    item_name=m[1],
                    item_code=m[0],
                    unit_price=price,
                    currency="CNY",
                    discount=discount,
                    final_price=Decimal(str(final)),
                    min_quantity=Decimal(random.choice([10, 50, 100, 500, 1000])),
                    valid_from=since,
                    valid_until=date(2026, 12, 31),
                    tenant_id=TENANT_ID,
                ))
                count += 1

        await session.commit()
        logger.info(f"  ✅ 创建 {count} 条报价记录")


# ============================================================
#  步骤 10: 供应商交付记录
# ============================================================

async def step_seed_delivery_records():
    """供应商交付记录"""
    logger.info("-" * 40)
    logger.info("Step 10: 供应商交付记录...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, SupplierDeliveryRecord):
            logger.info("  交付记录表已有数据，跳过")
            return

        sids = await get_supplier_ids(session)
        count = 0
        for si in range(len(sids)):
            for _ in range(random.randint(3, 5)):
                promised = date(2026, random.randint(1, 6), random.randint(1, 28))
                delay = random.choice([0, 0, 0, 1, 2, 3])
                actual = promised + timedelta(days=delay)
                qty = Decimal(random.choice([100, 200, 500, 1000, 2000]))
                delivered = qty * Decimal(str(round(random.uniform(0.9, 1.0), 4)))
                session.add(SupplierDeliveryRecord(
                    supplier_id=sids[si],
                    order_no=f"PO-2026-{random.randint(1000, 9999):04d}",
                    promised_date=promised,
                    actual_date=actual,
                    is_on_time=(delay == 0),
                    delay_days=delay,
                    total_quantity=qty,
                    delivered_quantity=delivered,
                    tenant_id=TENANT_ID,
                ))
                count += 1

        await session.commit()
        logger.info(f"  ✅ 创建 {count} 条交付记录")


# ============================================================
#  步骤 11: 供应商质量指标
# ============================================================

async def step_seed_quality_metrics():
    """供应商质量指标"""
    logger.info("-" * 40)
    logger.info("Step 11: 供应商质量指标...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, SupplierQualityMetric):
            logger.info("  质量指标表已有数据，跳过")
            return

        sids = await get_supplier_ids(session)
        grades = ["A", "A", "B", "A", "C", "B", "B", "C"]
        for si, grade in zip(sids, grades):
            total = random.randint(500, 5000)
            passed = int(total * random.uniform(0.92, 0.999))
            session.add(SupplierQualityMetric(
                supplier_id=si,
                total_inspected=total,
                passed_quantity=passed,
                qualification_rate=Decimal(str(round(passed / total, 4))),
                return_rate=Decimal(str(round(random.uniform(0.001, 0.04), 4))),
                complaint_count=random.randint(0, 5),
                quality_grade=grade,
                period_start=date(2026, 1, 1),
                period_end=date(2026, 6, 30),
                tenant_id=TENANT_ID,
            ))

        await session.commit()
        logger.info(f"  ✅ 创建 {len(sids)} 条质量指标")


# ============================================================
#  步骤 12: 采购订单 + 明细
# ============================================================

ORDER_TEMPLATES = [
    ("normal", "pending_approval", "采购部", "张采购", 1, None, date(2026, 8, 15), "货到30天付款", "深圳市南山区"),
    ("normal", "approved", "采购部", "张采购", 1, None, date(2026, 7, 30), "预付30%货到付70%", "深圳市南山区"),
    ("urgent", "in_progress", "研发部", "李研发", 2, None, date(2026, 7, 5), "预付全款", "北京市海淀区"),
    ("normal", "completed", "生产部", "王生产", 3, None, date(2026, 6, 1), "货到30天付款", "上海市浦东新区"),
    ("framework", "approved", "采购部", "张采购", 1, None, date(2027, 1, 31), "按季度结算", "深圳市南山区"),
    ("normal", "pending_approval", "IT部", "赵IT", 4, None, date(2026, 9, 1), "货到验收后15天付款", "北京市海淀区"),
    ("normal", "in_progress", "行政部", "陈行政", 5, None, date(2026, 7, 20), "月结30天", "杭州市西湖区"),
    ("urgent", "completed", "生产部", "王生产", 6, None, date(2026, 5, 15), "预付50%货到付50%", "成都市高新区"),
    ("normal", "approved", "仓储部", "周仓管", 7, None, date(2026, 8, 10), "货到30天付款", "武汉市东湖高新区"),
    ("normal", "in_progress", "生产部", "王生产", 8, None, date(2026, 7, 15), "月结60天", "东莞市长安镇"),
    ("normal", "pending_approval", "采购部", "张采购", 1, None, date(2026, 9, 20), "货到30天付款", "深圳市南山区"),
    ("urgent", "approved", "研发部", "李研发", 3, None, date(2026, 7, 3), "预付全款", "北京市海淀区"),
    ("framework", "in_progress", "采购部", "张采购", 2, None, date(2026, 12, 31), "按季度结算", "上海市浦东新区"),
    ("normal", "completed", "IT部", "赵IT", 4, None, date(2026, 4, 10), "货到验收后15天付款", "北京市海淀区"),
    ("normal", "cancelled", "行政部", "陈行政", 5, None, date(2026, 5, 1), "月结30天", "杭州市西湖区"),
]


def _po_item(material_idx: int, qty: int, price_adj: float = 0, received: int | None = None):
    m = MATERIALS[material_idx]
    unit_price = Decimal(str(round(m[2] * (1 + price_adj), 4)))
    return {
        "item_name": m[1],
        "item_code": m[0],
        "item_category": m[4],
        "spec": f"{m[3]}装" if m[3] in ("个", "件", "颗", "片") else m[3],
        "unit": m[3],
        "quantity": Decimal(qty),
        "unit_price": unit_price,
        "subtotal_amount": unit_price * Decimal(qty),
        "received": received,
    }


async def step_seed_purchase_orders():
    """采购订单 + 明细"""
    logger.info("-" * 40)
    logger.info("Step 12: 采购订单 + 明细...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, PurchaseOrder):
            logger.info("  采购订单表已有数据，跳过")
            return

        sids = await get_supplier_ids(session)
        # 每条 order 对应的物料组
        item_groups = [
            [(0, 500, 0, 500), (1, 2000, 0, 2000)],                                     # SUP-001 电子
            [(0, 300, -0.02, None), (16, 200, 0, None)],                                   # SUP-001 电子
            [(17, 50, 0.05, 50), (2, 1000, 0, 1000)],                                      # SUP-002 机械（部分超额）
            [(3, 200, -0.03, 200)],                                                         # SUP-002 机械
            [(2, 5000, 0, None)],                                                           # SUP-002 机械（框架）
            [(6, 20, 0, None), (7, 5, 0, None)],                                            # SUP-004 IT
            [(8, 200, 0, None), (9, 30, 0, None)],                                          # SUP-005 办公
            [(10, 500, 0.02, 500), (11, 100, 0, 100)],                                      # SUP-006 化工
            [(12, 50, 0, None), (13, 3, 0, None)],                                          # SUP-007 物流
            [(14, 50000, -0.05, None), (15, 100000, 0, None)],                              # SUP-008 五金
            [(1, 1000, 0.03, None), (0, 200, -0.01, None)],                                 # SUP-001 电子
            [(6, 10, 0.05, 10)],                                                             # SUP-004 IT 紧急
            [(3, 500, -0.02, None)],                                                         # SUP-002 机械 框架
            [(7, 8, -0.03, 8), (18, 15, 0, 15)],                                            # SUP-004 IT
            [(9, 50, 0, None)],                                                              # SUP-005 办公 取消
        ]

        # 供应商索引映射到实际 sid
        supplier_idx = [0, 0, 1, 1, 1, 3, 4, 5, 6, 7, 0, 3, 1, 3, 4]

        for i, (ot, ost, dept, app, si, _, edd, pay, addr) in enumerate(ORDER_TEMPLATES):
            order_no = f"PO-2026-{1000 + i:04d}"
            items = item_groups[i]
            total = Decimal("0")
            for mi, qty, adj, _ in items:
                m = MATERIALS[mi]
                total += Decimal(str(round(m[2] * (1 + adj), 4))) * Decimal(qty)

            actual_delivery = edd + timedelta(days=random.choice([-2, 0, 1, 3])) if ost in ("completed",) else None
            order = PurchaseOrder(
                order_no=order_no,
                order_type=ot,
                order_status=ost,
                supplier_id=sids[supplier_idx[i]],
                supplier_name=SUPPLIERS[supplier_idx[i]]["name"],
                department=dept,
                applicant_user_id=1,
                applicant_name=app,
                total_amount=total,
                currency="CNY",
                tax_amount=round(total * Decimal("0.13"), 2),
                expected_delivery_date=edd,
                actual_delivery_date=actual_delivery,
                payment_terms=pay,
                delivery_address=addr,
                remarks=f"测试采购订单 #{i + 1}",
                tenant_id=TENANT_ID,
            )
            session.add(order)
            await session.flush()

            for j, (mi, qty, adj, received) in enumerate(items):
                m = MATERIALS[mi]
                unit_price = Decimal(str(round(m[2] * (1 + adj), 4)))
                session.add(PurchaseOrderItem(
                    order_id=order.id,
                    order_no=order_no,
                    item_no=j + 1,
                    item_name=m[1],
                    item_code=m[0],
                    item_category=m[4],
                    spec=f"{m[3]}装" if m[3] in ("个", "件", "颗", "片") else m[3],
                    unit=m[3],
                    quantity=Decimal(qty),
                    unit_price=unit_price,
                    subtotal_amount=unit_price * Decimal(qty),
                    tax_rate=Decimal("13"),
                    expected_delivery_date=edd,
                    actual_received_quantity=Decimal(received) if received else None,
                    received_date=actual_delivery if received else None,
                ))

        await session.commit()
        logger.info(f"  ✅ 创建 {len(ORDER_TEMPLATES)} 条订单 + {sum(len(g) for g in item_groups)} 条明细")


# ============================================================
#  步骤 13: 合同
# ============================================================

CONTRACTS = [
    ("CT-2026-0001", "purchase", "active", "STM32 MCU 年度采购框架合同", Decimal("427500.00"), 0, date(2026, 1, 10), date(2026, 1, 15), date(2026, 12, 31)),
    ("CT-2026-0002", "purchase", "active", "精密机械零件采购合同", Decimal("312000.00"), 1, date(2026, 2, 20), date(2026, 3, 1), date(2026, 8, 31)),
    ("CT-2026-0003", "framework", "active", "包装材料年度框架协议", Decimal("150000.00"), 2, date(2026, 1, 5), date(2026, 1, 5), date(2026, 12, 31)),
    ("CT-2026-0004", "purchase", "active", "数据中心 IT 设备采购合同", Decimal("850000.00"), 3, date(2026, 3, 15), date(2026, 4, 1), date(2026, 10, 31)),
    ("CT-2026-0005", "service", "active", "办公用品供应服务合同", Decimal("48000.00"), 4, date(2026, 4, 10), date(2026, 5, 1), date(2027, 4, 30)),
    ("CT-2026-0006", "purchase", "active", "化工原料供应合同", Decimal("236000.00"), 5, date(2026, 2, 1), date(2026, 2, 15), date(2026, 8, 14)),
    ("CT-2026-0007", "purchase", "active", "仓储设备采购安装合同", Decimal("148500.00"), 6, date(2026, 5, 1), date(2026, 5, 15), date(2026, 9, 30)),
    ("CT-2026-0008", "purchase", "expired", "五金标准件年度合同（已到期）", Decimal("42000.00"), 7, date(2025, 6, 1), date(2025, 6, 15), date(2026, 5, 31)),
]


async def step_seed_contracts():
    """合同"""
    logger.info("-" * 40)
    logger.info("Step 13: 合同...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, Contract):
            logger.info("  合同表已有数据，跳过")
            return

        sids = await get_supplier_ids(session)
        handlers = ["张采购", "张采购", "王生产", "赵IT", "陈行政", "王生产", "周仓管", "王生产"]
        departments = ["采购部", "采购部", "生产部", "IT部", "行政部", "生产部", "仓储部", "生产部"]

        for i, (cno, ctype, cstatus, title, amount, si, sign, eff, exp) in enumerate(CONTRACTS):
            session.add(Contract(
                contract_no=cno,
                contract_type=ctype,
                contract_status=cstatus,
                title=title,
                party_a="深圳创新科技有限公司",
                party_b=SUPPLIERS[si]["name"],
                supplier_id=sids[si],
                supplier_name=SUPPLIERS[si]["name"],
                total_amount=amount,
                currency="CNY",
                signed_date=sign,
                effective_date=eff,
                expiry_date=exp,
                payment_terms="按合同约定执行",
                delivery_terms="按合同约定交付",
                department=departments[i],
                handler_user_id=1,
                handler_name=handlers[i],
                tenant_id=TENANT_ID,
            ))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(CONTRACTS)} 份合同")


# ============================================================
#  步骤 14: 发票
# ============================================================

INVOICES = [
    ("INV-2026-0001", "vat_special", "verified", Decimal("427500.00"), Decimal("55575.00"), date(2026, 3, 15), 0, "PO-2026-1000"),
    ("INV-2026-0002", "vat_special", "pending", Decimal("312000.00"), Decimal("40560.00"), date(2026, 6, 20), 1, "PO-2026-1003"),
    ("INV-2026-0003", "vat_normal", "verified", Decimal("35200.00"), Decimal("4576.00"), date(2026, 4, 10), 2, "PO-2026-1002"),
    ("INV-2026-0004", "vat_special", "verified", Decimal("850000.00"), Decimal("110500.00"), date(2026, 5, 20), 3, "PO-2026-1011"),
    ("INV-2026-0005", "electronic", "pending", Decimal("18900.00"), Decimal("2457.00"), date(2026, 6, 5), 4, "PO-2026-1006"),
    ("INV-2026-0006", "vat_special", "verified", Decimal("236000.00"), Decimal("30680.00"), date(2026, 4, 25), 5, "PO-2026-1007"),
    ("INV-2026-0007", "vat_special", "pending", Decimal("148500.00"), Decimal("19305.00"), date(2026, 6, 15), 6, "PO-2026-1008"),
    ("INV-2026-0008", "vat_special", "expired", Decimal("42000.00"), Decimal("5460.00"), date(2025, 12, 10), 7, "PO-2026-1009"),
]


async def step_seed_invoices():
    """发票"""
    logger.info("-" * 40)
    logger.info("Step 14: 发票...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, Invoice):
            logger.info("  发票表已有数据，跳过")
            return

        sids = await get_supplier_ids(session)
        for ino, itype, istatus, amt, tax, idate, si, po_no in INVOICES:
            session.add(Invoice(
                invoice_no=ino,
                invoice_type=itype,
                invoice_status=istatus,
                invoice_amount=amt,
                tax_amount=tax,
                total_amount=amt + tax,
                currency="CNY",
                invoice_date=idate,
                supplier_id=sids[si],
                supplier_name=SUPPLIERS[si]["name"],
                supplier_tax_no=SUPPLIERS[si]["tax"],
                purchase_order_no=po_no,
                contract_no=f"CT-2026-{1000 + si:04d}" if si < 7 else "CT-2026-0008",
                tenant_id=TENANT_ID,
            ))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(INVOICES)} 张发票")


# ============================================================
#  步骤 15: 库存
# ============================================================

STOCKS = [
    ("MAT-001", "MCU芯片 STM32F407VGT6", "QFP-176封装", "半导体", "颗", 8500, 1000, 20000, 1, "深圳主仓", "A-01-03"),
    ("MAT-002", "DDR4内存颗粒 8Gb", "FBGA-96封装", "半导体", "颗", 12000, 2000, 30000, 1, "深圳主仓", "A-01-05"),
    ("MAT-003", "精密轴承 6205-2RS", "内径25外径52厚度15", "机械零件", "个", 3200, 500, 10000, 2, "上海仓", "B-02-01"),
    ("MAT-004", "铝合金法兰盘 DN50", "50mm口径", "机械零件", "件", 450, 100, 1500, 2, "上海仓", "B-02-03"),
    ("MAT-005", "瓦楞纸箱 600x400x300mm", "五层瓦楞", "包装材料", "个", 15000, 3000, 50000, 3, "广州仓", "C-01-01"),
    ("MAT-006", "PE缠绕膜 50cm×300m", "拉伸膜", "包装材料", "卷", 800, 200, 3000, 3, "广州仓", "C-01-02"),
    ("MAT-007", "企业级SSD 1.92TB", "NVMe U.2", "IT设备", "块", 80, 20, 200, 4, "北京仓", "D-01-01"),
    ("MAT-008", "千兆以太网交换机 24口", "L2管理型", "IT设备", "台", 35, 10, 100, 4, "北京仓", "D-01-03"),
    ("MAT-009", "A4复印纸 70g 500张/包", "70g/㎡", "办公耗材", "包", 2500, 500, 8000, 5, "杭州仓", "E-01-01"),
    ("MAT-010", "硒鼓 HP 26A 黑色", "适用于HP LJ Pro", "办公耗材", "个", 60, 15, 200, 5, "杭州仓", "E-01-02"),
    ("MAT-011", "工业酒精 99.5% 500ml", "分析纯", "化工原料", "瓶", 1200, 300, 5000, 6, "成都仓", "F-01-01"),
    ("MAT-012", "环氧树脂 AB胶 1kg套装", "快干型", "化工原料", "套", 300, 80, 1000, 6, "成都仓", "F-01-03"),
    ("MAT-013", "重型货架 2000×600×2000mm", "承重500kg/层", "物流设备", "组", 120, 30, 300, 7, "武汉仓", "G-01-01"),
    ("MAT-014", "手动液压叉车 2吨", "标准款", "物流设备", "台", 15, 5, 40, 7, "武汉仓", "G-01-02"),
    ("MAT-015", "不锈钢螺栓 M8×30", "304不锈钢", "五金标准件", "个", 150000, 20000, 500000, 8, "东莞仓", "H-01-01"),
    ("MAT-016", "碳钢平垫圈 M8", "镀锌", "五金标准件", "个", 200000, 30000, 600000, 8, "东莞仓", "H-01-02"),
    ("MAT-017", "FPGA芯片 XC7K325T", "FBGA-900封装", "半导体", "片", 200, 30, 500, 1, "深圳主仓", "A-02-01"),
    ("MAT-018", "工业触摸屏 10寸", "电阻式 1024x768", "IT设备", "台", 25, 5, 80, 4, "北京仓", "D-02-01"),
    ("MAT-019", "防静电包装袋 300×400mm", "双层屏蔽", "包装材料", "个", 8000, 1500, 30000, 3, "广州仓", "C-02-01"),
    ("MAT-020", "液压油 ISO VG46 200L", "抗磨型", "化工原料", "桶", 25, 5, 60, 6, "成都仓", "F-02-01"),
    ("MAT-021", "电源模块 DC-DC 12V/5A", "工业级", "半导体", "个", 3500, 500, 10000, 1, "深圳主仓", "A-03-01"),
    ("MAT-022", "气动接头 PL6-M5", "黄铜镀镍", "机械零件", "个", 5000, 800, 20000, 2, "上海仓", "B-03-01"),
    ("MAT-023", "封箱胶带 48mm×100m", "透明BOPP", "包装材料", "卷", 1200, 300, 4000, 3, "广州仓", "C-03-01"),
    ("MAT-024", "UPS不间断电源 3kVA", "在线式", "IT设备", "台", 10, 3, 30, 4, "北京仓", "D-03-01"),
    ("MAT-025", "工业齿轮油 ISO VG220 200L", "极压型", "化工原料", "桶", 18, 4, 50, 6, "成都仓", "F-03-01"),
]


async def step_seed_stocks():
    """库存"""
    logger.info("-" * 40)
    logger.info("Step 15: 库存...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, Stock):
            logger.info("  库存表已有数据，跳过")
            return

        warehouse_names = {1: "深圳主仓", 2: "上海仓", 3: "广州仓", 4: "北京仓", 5: "杭州仓", 6: "成都仓", 7: "武汉仓", 8: "东莞仓"}
        for s in STOCKS:
            session.add(Stock(
                material_code=s[0], material_name=s[1], spec=s[2], category=s[3],
                unit=s[4], current_quantity=Decimal(s[5]), safety_stock=Decimal(s[6]),
                max_stock=Decimal(s[7]), warehouse_id=s[8],
                warehouse_name=warehouse_names[s[8]], location=s[9],
                last_restock_date=date(2026, random.randint(3, 6), random.randint(1, 28)),
                last_outbound_date=date(2026, random.randint(4, 7), random.randint(1, 28)),
                status="active", tenant_id=TENANT_ID,
            ))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(STOCKS)} 条库存")


# ============================================================
#  步骤 16: 库存出入库记录
# ============================================================

async def step_seed_stock_transactions():
    """库存出入库记录"""
    logger.info("-" * 40)
    logger.info("Step 16: 库存出入库记录...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, StockTransaction):
            logger.info("  出入库记录表已有数据，跳过")
            return

        count = 0
        for s in STOCKS:
            code = s[0]
            qty = s[5]
            # 每次创建 3-6 条出入库记录
            for _ in range(random.randint(3, 6)):
                ttype = random.choice(["inbound", "inbound", "inbound", "outbound"])
                tx_qty = Decimal(int(qty * random.uniform(0.05, 0.3)))
                if ttype == "outbound":
                    tx_qty = -tx_qty
                session.add(StockTransaction(
                    material_code=code,
                    transaction_type=ttype,
                    quantity=tx_qty,
                    balance_after=Decimal(qty),
                    reference_no=f"PO-2026-{random.randint(1000, 1015):04d}" if ttype == "outbound" else None,
                    reference_type="purchase_order" if ttype == "outbound" else "purchase_order",
                    warehouse_id=s[8],
                    operator=random.choice(["张采购", "李研发", "王生产", "赵IT", "周仓管"]),
                    remark="-",
                    tenant_id=TENANT_ID,
                ))
                count += 1

        await session.commit()
        logger.info(f"  ✅ 创建 {count} 条出入库记录")


# ============================================================
#  步骤 17: 预算
# ============================================================

BUDGETS = [
    ("采购部", 5000000, 2350000),
    ("研发部", 8000000, 4120000),
    ("生产部", 12000000, 6580000),
    ("IT部", 3500000, 1850000),
    ("行政部", 1500000, 620000),
    ("仓储部", 2000000, 780000),
]


async def step_seed_budgets():
    """预算"""
    logger.info("-" * 40)
    logger.info("Step 17: 预算...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, Budget):
            logger.info("  预算表已有数据，跳过")
            return

        for dept, total, used in BUDGETS:
            session.add(Budget(
                department=dept,
                budget_year=2026,
                budget_total=Decimal(total),
                budget_used=Decimal(used),
                budget_available=Decimal(total - used),
                budget_category="采购预算",
                status="active",
                approver="张经理",
                remark=f"{dept}2026年度采购预算",
                tenant_id=TENANT_ID,
            ))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(BUDGETS)} 条预算")


# ============================================================
#  步骤 18: 预算使用记录
# ============================================================

async def step_seed_budget_transactions():
    """预算使用记录"""
    logger.info("-" * 40)
    logger.info("Step 18: 预算使用记录...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, BudgetTransaction):
            logger.info("  预算使用记录表已有数据，跳过")
            return

        result = await session.execute(select(Budget))
        all_budgets = result.scalars().all()
        count = 0

        for budget in all_budgets:
            # 初始分配
            session.add(BudgetTransaction(
                budget_id=budget.id,
                department=budget.department,
                amount=budget.budget_total,
                transaction_type="allocate",
                description=f"{budget.department} 2026年度预算分配",
                operator="张经理",
                tenant_id=TENANT_ID,
            ))
            count += 1

            # 各笔冻结/花费
            for _ in range(random.randint(3, 6)):
                amt = Decimal(str(round(random.uniform(20000, 300000), 2)))
                ttype = random.choice(["freeze", "expense", "expense"])
                ref = f"PO-2026-{random.randint(1000, 1015):04d}" if ttype == "expense" else None
                session.add(BudgetTransaction(
                    budget_id=budget.id,
                    department=budget.department,
                    amount=amt,
                    transaction_type=ttype,
                    reference_no=ref,
                    description=f"{budget.department} {'冻结' if ttype == 'freeze' else '支出'} ¥{amt:,.2f}",
                    operator=random.choice(["张采购", "李研发", "王生产", "赵IT", "陈行政"]),
                    tenant_id=TENANT_ID,
                ))
                count += 1

        await session.commit()
        logger.info(f"  ✅ 创建 {count} 条预算使用记录")


# ============================================================
#  步骤 19: 系统配置
# ============================================================

SYSTEM_CONFIGS = [
    ("mcp.default_timeout", "30", "int", "MCP Tool 默认超时时间（秒）", True),
    ("mcp.cache_enabled", "true", "bool", "是否启用 MCP 调用缓存", True),
    ("mcp.cache_default_ttl", "60", "int", "MCP 缓存默认 TTL（秒）", True),
    ("upload.max_file_size_mb", "20", "int", "最大上传文件大小（MB）", True),
    ("upload.allowed_types", "jpg,jpeg,png,pdf", "string", "允许的上传文件类型", True),
    ("llm.default_temperature", "0.7", "float", "LLM 默认温度参数", True),
    ("llm.max_tokens", "4096", "int", "LLM 最大输出 Token 数", True),
    ("match.score_threshold_warning", "0.8", "float", "三单匹配预警阈值（低于此值为 warning）", True),
    ("match.score_threshold_critical", "0.5", "float", "三单匹配严重阈值（低于此值为 critical）", True),
    ("session.default_title", "新对话", "string", "新会话默认标题", True),
    ("pagination.default_page_size", "20", "int", "默认分页大小", True),
    ("pagination.max_page_size", "100", "int", "最大分页大小", True),
]


async def step_seed_system_configs():
    """系统配置"""
    logger.info("-" * 40)
    logger.info("Step 19: 系统配置...")
    async with AsyncSessionLocal() as session:
        if await table_has_rows(session, SystemConfig):
            logger.info("  系统配置表已有数据，跳过")
            return

        for key, value, ctype, desc, public in SYSTEM_CONFIGS:
            session.add(SystemConfig(
                config_key=key,
                config_value=value,
                config_type=ctype,
                description=desc,
                is_public=public,
                tenant_id=TENANT_ID,
            ))
        await session.commit()
        logger.info(f"  ✅ 创建 {len(SYSTEM_CONFIGS)} 条系统配置")


# ============================================================
#  主流程
# ============================================================

async def main():
    logger.info("=" * 60)
    logger.info("  采购智能 AI 平台 — 全量种子数据脚本")
    logger.info("=" * 60)

    try:
        # 1. 建表
        await step_create_tables()

        # 2. 用户
        await step_seed_user()

        # 3. 角色
        await step_seed_roles()

        # 4. 权限
        await step_seed_permissions()

        # 5. 用户角色
        await step_seed_user_role()

        # 6. 角色权限
        await step_seed_role_permissions()

        # 7~11: 供应商相关
        await step_seed_suppliers()
        await step_seed_qualifications()
        await step_seed_quotations()
        await step_seed_delivery_records()
        await step_seed_quality_metrics()

        # 12. 采购订单
        await step_seed_purchase_orders()

        # 13. 合同
        await step_seed_contracts()

        # 14. 发票
        await step_seed_invoices()

        # 15~16: 库存
        await step_seed_stocks()
        await step_seed_stock_transactions()

        # 17~18: 预算
        await step_seed_budgets()
        await step_seed_budget_transactions()

        # 19. 系统配置
        await step_seed_system_configs()

        logger.info("=" * 60)
        logger.info("  ✅ 全量种子数据创建完成！")
        logger.info("=" * 60)

        # 输出统计
        async with AsyncSessionLocal() as session:
            tables = [
                ("sys_user", User), ("sys_role", Role), ("sys_permission", Permission),
                ("sys_user_role", UserRole), ("sys_role_permission", RolePermission),
                ("system_config", SystemConfig),
                ("supplier", Supplier), ("supplier_qualification", SupplierQualification),
                ("supplier_quotation", SupplierQuotation), ("supplier_delivery_record", SupplierDeliveryRecord),
                ("supplier_quality_metric", SupplierQualityMetric),
                ("purchase_order", PurchaseOrder), ("purchase_order_item", PurchaseOrderItem),
                ("contract", Contract), ("invoice", Invoice),
                ("stock", Stock), ("stock_transaction", StockTransaction),
                ("budget", Budget), ("budget_transaction", BudgetTransaction),
            ]
            logger.info("-- 数据统计 --")
            for name, model in tables:
                result = await session.execute(select(func.count()).select_from(model))
                cnt = result.scalar()
                logger.info(f"  {name}: {cnt} 条")

        logger.info("=" * 60)
        logger.info(f"  默认管理员: admin / admin123")
        logger.info(f"  默认角色: {', '.join(r[0] for r in ROLES)}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"❌ 种子数据创建失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    from backend.core.log_config import setup_logging
    setup_logging()
    asyncio.run(main())
