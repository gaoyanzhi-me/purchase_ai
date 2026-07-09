# 05 数据库架构文档

> **文档版本:** v1.0
>
> **所属阶段:** Phase 01 — Architecture Foundation
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** 01_SYSTEM_ARCHITECTURE.md / 03_DIRECTORY_SPECIFICATION.md
>
> **冻结原则:** 本文档定义的表结构为最终版本，后续阶段不得修改已有表结构，仅可新增表。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改已有表结构（仅可 ALTER TABLE ADD COLUMN）。
严禁删除已有字段。
严禁修改字段类型。
严禁修改索引定义。
严禁在代码中拼接 SQL 字符串，统一使用 SQLAlchemy ORM。
严禁跨库查询。
```

---

## 1. 文档目标

定义 Purchase AI Agent Platform 的数据库总体架构，包括：

- 数据库整体 ER 图
- 所有表结构定义（字段名、类型、约束、注释）
- 索引设计
- 表关系说明
- SQLAlchemy Model 映射示例

---

## 2. 数据库总体设计

### 2.1 数据库信息

| 配置项 | 值 |
|--------|-----|
| 数据库名称 | `purchase_platform` |
| 字符集 | utf8mb4 |
| 排序规则 | utf8mb4_unicode_ci |
| 存储引擎 | InnoDB |
| 时区 | Asia/Shanghai (UTC+8) |

### 2.2 总体 ER 图

```mermaid
erDiagram
    sys_user ||--o{ login_log : "记录"
    sys_user ||--o{ sys_user_role : "关联"
    sys_role ||--o{ sys_user_role : "关联"
    sys_role ||--o{ sys_role_permission : "关联"
    sys_permission ||--o{ sys_role_permission : "关联"
    sys_permission ||--o{ sys_permission : "自引用(父级)"

    sys_user {
        int id PK "用户ID，自增"
        varchar username UK "用户名"
        varchar email UK "邮箱"
        varchar hashed_password "bcrypt 哈希密码"
        varchar phone "手机号"
        varchar avatar "头像URL"
        tinyint is_active "启用状态 1启用 0禁用"
        datetime last_login_at "最后登录时间"
        datetime created_at "创建时间"
        datetime updated_at "更新时间"
        tinyint is_deleted "软删除 0未删除 1已删除"
    }

    sys_role {
        int id PK "角色ID，自增"
        varchar name UK "角色名称"
        varchar code UK "角色编码"
        varchar description "角色描述"
        tinyint is_active "启用状态"
        datetime created_at "创建时间"
        datetime updated_at "更新时间"
        tinyint is_deleted "软删除"
    }

    sys_permission {
        int id PK "权限ID，自增"
        varchar name "权限名称"
        varchar code UK "权限编码"
        int parent_id FK "父级权限ID，NULL为顶级"
        varchar type "类型: menu/button/api"
        varchar path "前端路由路径"
        varchar icon "图标名称"
        int sort_order "排序号"
        datetime created_at "创建时间"
        datetime updated_at "更新时间"
    }

    sys_user_role {
        int id PK "自增"
        int user_id FK "用户ID"
        int role_id FK "角色ID"
    }

    sys_role_permission {
        int id PK "自增"
        int role_id FK "角色ID"
        int permission_id FK "权限ID"
    }

    login_log {
        int id PK "自增"
        int user_id FK "用户ID"
        datetime login_at "登录时间"
        varchar ip_address "IP地址"
        varchar user_agent "浏览器UA"
        tinyint status "状态 1成功 0失败"
        varchar fail_reason "失败原因"
    }

    system_config {
        int id PK "自增"
        varchar config_key UK "配置键"
        varchar config_value "配置值"
        varchar config_type "值类型 string/int/bool/json"
        varchar description "配置说明"
        datetime created_at "创建时间"
        datetime updated_at "更新时间"
    }
```

---

## 3. 表结构详细定义

### 3.1 sys_user（用户表）

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | INT | PK, AUTO_INCREMENT | - | 用户 ID |
| username | VARCHAR(50) | NOT NULL, UNIQUE | - | 用户名 |
| email | VARCHAR(100) | NOT NULL, UNIQUE | - | 邮箱 |
| hashed_password | VARCHAR(255) | NOT NULL | - | bcrypt 哈希密码 |
| phone | VARCHAR(20) | NULL | NULL | 手机号 |
| avatar | VARCHAR(500) | NULL | NULL | 头像 URL |
| is_active | TINYINT(1) | NOT NULL | 1 | 启用状态（1 启用，0 禁用） |
| last_login_at | DATETIME | NULL | NULL | 最后登录时间 |
| created_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP | 创建时间 |
| updated_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP ON UPDATE | 更新时间 |
| is_deleted | TINYINT(1) | NOT NULL | 0 | 软删除（0 未删除，1 已删除） |

**索引：**

| 索引名 | 类型 | 字段 | 说明 |
|--------|------|------|------|
| PRIMARY | 主键 | id | 主键索引 |
| uk_username | UNIQUE | username | 用户名唯一索引 |
| uk_email | UNIQUE | email | 邮箱唯一索引 |
| idx_is_active | INDEX | is_active | 启用状态查询 |
| idx_is_deleted | INDEX | is_deleted | 软删除过滤 |

**SQL 建表语句：**

```sql
CREATE TABLE sys_user (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '用户ID',
    username VARCHAR(50) NOT NULL COMMENT '用户名',
    email VARCHAR(100) NOT NULL COMMENT '邮箱',
    hashed_password VARCHAR(255) NOT NULL COMMENT 'bcrypt 哈希密码',
    phone VARCHAR(20) NULL COMMENT '手机号',
    avatar VARCHAR(500) NULL COMMENT '头像URL',
    is_active TINYINT(1) NOT NULL DEFAULT 1 COMMENT '启用状态 1-启用 0-禁用',
    last_login_at DATETIME NULL COMMENT '最后登录时间',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT(1) NOT NULL DEFAULT 0 COMMENT '软删除 0-未删除 1-已删除',
    UNIQUE KEY uk_username (username),
    UNIQUE KEY uk_email (email),
    KEY idx_is_active (is_active),
    KEY idx_is_deleted (is_deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';
```

### 3.2 sys_role（角色表）

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | INT | PK, AUTO_INCREMENT | - | 角色 ID |
| name | VARCHAR(50) | NOT NULL, UNIQUE | - | 角色名称 |
| code | VARCHAR(50) | NOT NULL, UNIQUE | - | 角色编码（ROLE_ADMIN 等） |
| description | VARCHAR(200) | NULL | NULL | 角色描述 |
| is_active | TINYINT(1) | NOT NULL | 1 | 启用状态 |
| created_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP | 创建时间 |
| updated_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP ON UPDATE | 更新时间 |
| is_deleted | TINYINT(1) | NOT NULL | 0 | 软删除 |

**索引：**

| 索引名 | 类型 | 字段 |
|--------|------|------|
| PRIMARY | 主键 | id |
| uk_name | UNIQUE | name |
| uk_code | UNIQUE | code |

**SQL 建表语句：**

```sql
CREATE TABLE sys_role (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '角色ID',
    name VARCHAR(50) NOT NULL COMMENT '角色名称',
    code VARCHAR(50) NOT NULL COMMENT '角色编码',
    description VARCHAR(200) NULL COMMENT '角色描述',
    is_active TINYINT(1) NOT NULL DEFAULT 1 COMMENT '启用状态',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    is_deleted TINYINT(1) NOT NULL DEFAULT 0 COMMENT '软删除',
    UNIQUE KEY uk_name (name),
    UNIQUE KEY uk_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色表';
```

### 3.3 sys_permission（权限表）

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | INT | PK, AUTO_INCREMENT | - | 权限 ID |
| name | VARCHAR(100) | NOT NULL | - | 权限名称 |
| code | VARCHAR(100) | NOT NULL, UNIQUE | - | 权限编码 |
| parent_id | INT | NULL, FK → sys_permission.id | NULL | 父级权限 ID |
| type | VARCHAR(20) | NOT NULL | 'menu' | 类型（menu / button / api） |
| path | VARCHAR(200) | NULL | NULL | 前端路由路径 |
| icon | VARCHAR(50) | NULL | NULL | 图标名称 |
| sort_order | INT | NOT NULL | 0 | 排序号 |
| created_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP | 创建时间 |
| updated_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP ON UPDATE | 更新时间 |

**索引：**

| 索引名 | 类型 | 字段 |
|--------|------|------|
| PRIMARY | 主键 | id |
| uk_code | UNIQUE | code |
| idx_parent_id | INDEX | parent_id |
| idx_type | INDEX | type |

**SQL 建表语句：**

```sql
CREATE TABLE sys_permission (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '权限ID',
    name VARCHAR(100) NOT NULL COMMENT '权限名称',
    code VARCHAR(100) NOT NULL COMMENT '权限编码',
    parent_id INT NULL COMMENT '父级权限ID',
    type VARCHAR(20) NOT NULL DEFAULT 'menu' COMMENT '类型: menu/button/api',
    path VARCHAR(200) NULL COMMENT '前端路由路径',
    icon VARCHAR(50) NULL COMMENT '图标名称',
    sort_order INT NOT NULL DEFAULT 0 COMMENT '排序号',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_code (code),
    KEY idx_parent_id (parent_id),
    KEY idx_type (type),
    CONSTRAINT fk_permission_parent FOREIGN KEY (parent_id) REFERENCES sys_permission(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='权限表';
```

### 3.4 sys_user_role（用户角色关联表）

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | INT | PK, AUTO_INCREMENT | - | 自增 ID |
| user_id | INT | NOT NULL, FK → sys_user.id | - | 用户 ID |
| role_id | INT | NOT NULL, FK → sys_role.id | - | 角色 ID |

**索引：**

| 索引名 | 类型 | 字段 |
|--------|------|------|
| PRIMARY | 主键 | id |
| uk_user_role | UNIQUE | (user_id, role_id) |
| idx_role_id | INDEX | role_id |

**SQL 建表语句：**

```sql
CREATE TABLE sys_user_role (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增ID',
    user_id INT NOT NULL COMMENT '用户ID',
    role_id INT NOT NULL COMMENT '角色ID',
    UNIQUE KEY uk_user_role (user_id, role_id),
    KEY idx_role_id (role_id),
    CONSTRAINT fk_user_role_user FOREIGN KEY (user_id) REFERENCES sys_user(id) ON DELETE CASCADE,
    CONSTRAINT fk_user_role_role FOREIGN KEY (role_id) REFERENCES sys_role(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户角色关联表';
```

### 3.5 sys_role_permission（角色权限关联表）

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | INT | PK, AUTO_INCREMENT | - | 自增 ID |
| role_id | INT | NOT NULL, FK → sys_role.id | - | 角色 ID |
| permission_id | INT | NOT NULL, FK → sys_permission.id | - | 权限 ID |

**索引：**

| 索引名 | 类型 | 字段 |
|--------|------|------|
| PRIMARY | 主键 | id |
| uk_role_permission | UNIQUE | (role_id, permission_id) |
| idx_permission_id | INDEX | permission_id |

**SQL 建表语句：**

```sql
CREATE TABLE sys_role_permission (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增ID',
    role_id INT NOT NULL COMMENT '角色ID',
    permission_id INT NOT NULL COMMENT '权限ID',
    UNIQUE KEY uk_role_permission (role_id, permission_id),
    KEY idx_permission_id (permission_id),
    CONSTRAINT fk_role_perm_role FOREIGN KEY (role_id) REFERENCES sys_role(id) ON DELETE CASCADE,
    CONSTRAINT fk_role_perm_perm FOREIGN KEY (permission_id) REFERENCES sys_permission(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色权限关联表';
```

### 3.6 login_log（登录日志表）

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | BIGINT | PK, AUTO_INCREMENT | - | 日志 ID |
| user_id | INT | NULL, FK → sys_user.id | NULL | 用户 ID |
| login_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP | 登录时间 |
| ip_address | VARCHAR(50) | NOT NULL | - | 客户端 IP |
| user_agent | VARCHAR(500) | NULL | NULL | 浏览器 UA |
| status | TINYINT(1) | NOT NULL | 1 | 状态（1 成功，0 失败） |
| fail_reason | VARCHAR(200) | NULL | NULL | 失败原因 |

**索引：**

| 索引名 | 类型 | 字段 |
|--------|------|------|
| PRIMARY | 主键 | id |
| idx_user_id | INDEX | user_id |
| idx_login_at | INDEX | login_at |
| idx_status | INDEX | status |

**SQL 建表语句：**

```sql
CREATE TABLE login_log (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '日志ID',
    user_id INT NULL COMMENT '用户ID',
    login_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '登录时间',
    ip_address VARCHAR(50) NOT NULL COMMENT '客户端IP',
    user_agent VARCHAR(500) NULL COMMENT '浏览器UA',
    status TINYINT(1) NOT NULL DEFAULT 1 COMMENT '状态 1-成功 0-失败',
    fail_reason VARCHAR(200) NULL COMMENT '失败原因',
    KEY idx_user_id (user_id),
    KEY idx_login_at (login_at),
    KEY idx_status (status),
    CONSTRAINT fk_login_log_user FOREIGN KEY (user_id) REFERENCES sys_user(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='登录日志表';
```

### 3.7 system_config（系统配置表）

| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | INT | PK, AUTO_INCREMENT | - | 配置 ID |
| config_key | VARCHAR(100) | NOT NULL, UNIQUE | - | 配置键 |
| config_value | TEXT | NOT NULL | - | 配置值 |
| config_type | VARCHAR(20) | NOT NULL | 'string' | 值类型（string / int / bool / json） |
| description | VARCHAR(500) | NULL | NULL | 配置说明 |
| created_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP | 创建时间 |
| updated_at | DATETIME | NOT NULL | CURRENT_TIMESTAMP ON UPDATE | 更新时间 |

**索引：**

| 索引名 | 类型 | 字段 |
|--------|------|------|
| PRIMARY | 主键 | id |
| uk_config_key | UNIQUE | config_key |

**SQL 建表语句：**

```sql
CREATE TABLE system_config (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '配置ID',
    config_key VARCHAR(100) NOT NULL COMMENT '配置键',
    config_value TEXT NOT NULL COMMENT '配置值',
    config_type VARCHAR(20) NOT NULL DEFAULT 'string' COMMENT '值类型: string/int/bool/json',
    description VARCHAR(500) NULL COMMENT '配置说明',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_config_key (config_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='系统配置表';
```

---

## 4. SQLAlchemy Model 映射

### 4.1 Base Model

```python
# backend/model/base.py

from datetime import datetime
from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy 2.x 声明式基类"""
    pass


class TimestampMixin:
    """创建时间和更新时间混入"""
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        nullable=False,
        comment="创建时间",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )
```

### 4.2 User Model 示例

```python
# backend/model/user.py

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.model.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """用户表 ORM 模型"""

    __tablename__ = "sys_user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="用户ID")
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, comment="用户名")
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, comment="邮箱")
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False, comment="bcrypt 哈希密码")
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, comment="手机号")
    avatar: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="头像URL")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="启用状态")
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, comment="最后登录时间")
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, comment="软删除")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}')>"
```

---

## 5. 索引设计原则

| 原则 | 说明 |
|------|------|
| 主键 | 所有表使用自增 INT / BIGINT 主键 |
| 唯一约束 | 业务唯一字段（username, email, code）使用 UNIQUE 索引 |
| 查询索引 | 高频查询条件字段（is_active, status, login_at）创建普通索引 |
| 关联索引 | 外键字段（user_id, role_id）必须创建索引 |
| 联合唯一 | 关联表使用联合唯一索引，防止重复关联 |
| 前缀索引 | 长字符串字段（user_agent）不使用索引 |

---

## 6. 数据库连接配置

```python
# backend/core/database.py

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from backend.settings import settings

DATABASE_URL = (
    f"mysql+aiomysql://{settings.mysql_user}:{settings.mysql_password}"
    f"@{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}"
    f"?charset=utf8mb4"
)

engine = create_async_engine(
    DATABASE_URL,
    echo=settings.app_debug,
    pool_size=20,
    max_overflow=10,
    pool_recycle=3600,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
```

---

## 7. 数据库迁移策略

| 阶段 | 策略 |
|------|------|
| 开发阶段 | SQLAlchemy `Base.metadata.create_all()` 自动建表 |
| 生产阶段 | Alembic 版本化管理迁移脚本 |
| 新增表 | 在对应 Phase 的文档中定义，Alembic 生成迁移 |
| 修改表 | 仅允许 ADD COLUMN，禁止 DROP / MODIFY |
| 回滚 | Alembic downgrade |

---

## 8. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，7 张基础表结构定义 |
