# backend/migrations/README.md

## Alembic 数据库迁移指南

### 初始化迁移（已有数据库）

```bash
# 标记当前数据库为最新版本（跳过首次 create_all）
cd backend
alembic stamp head

# 生成初始迁移
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

### 日常使用

```bash
# 1. 修改 ORM 模型（model/*.py）

# 2. 生成迁移脚本
cd backend
alembic revision --autogenerate -m "描述你的修改"

# 3. 检查生成的迁移脚本（migrations/versions/）
# 4. 执行迁移
alembic upgrade head

# 5. 如需回滚
alembic downgrade -1
```

### 常用命令

| 命令 | 说明 |
|------|------|
| `alembic current` | 查看当前数据库版本 |
| `alembic history` | 查看迁移历史 |
| `alembic upgrade head` | 升级到最新版本 |
| `alembic downgrade -1` | 回滚一个版本 |
| `alembic revision --autogenerate -m "msg"` | 自动生成迁移 |
| `alembic stamp head` | 标记为最新（不执行迁移） |

### 注意事项

- 数据库 URL 从 `.env` / `settings.py` 动态读取
- 使用异步 MySQL 连接（aiomysql）
- `compare_type=True` 已开启，会检测字段类型变化
- 迁移前请确保数据库可连接
