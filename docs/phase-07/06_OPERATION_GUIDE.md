# 06 运维手册

> **文档版本:** v1.0
>
> **所属阶段:** Phase 07 — Deployment
>
> **文档类型:** AI Coding Specification（运维操作手册）
>
> **前置依赖:** Phase 07 02_DOCKER_COMPOSE.md / Phase 07 03_NGINX.md / Phase 07 04_DEPLOYMENT.md
>
> **冻结原则:** 本文档定义的运维流程、备份策略、故障恢复步骤不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改备份策略（MySQL 全量 + 文件存储同步）。
严禁修改日志路径（/var/log/nginx/ + docker logs）。
严禁在生产环境直接操作数据库（必须通过备份/恢复流程）。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台日常运维的完整手册，包括：

- 服务管理（启停/重启/状态查看）
- 日志查看与采集
- 数据备份与恢复
- 版本升级与回滚
- 监控告警
- 故障排查

---

## 2. 服务管理

### 2.1 常用命令速查

```bash
# 项目目录
cd /opt/purchase-project

# ── 启动/停止/重启 ──

# 启动所有服务
docker compose -f docker/docker-compose.yml up -d

# 停止所有服务
docker compose -f docker/docker-compose.yml down

# 重启所有服务
docker compose -f docker/docker-compose.yml restart

# 重启单个服务
docker compose -f docker/docker-compose.yml restart backend

# 查看运行状态
docker compose -f docker/docker-compose.yml ps

# ── 日志 ──

# 查看所有日志（跟随模式）
docker compose -f docker/docker-compose.yml logs -f --tail=100

# 查看特定服务日志
docker compose -f docker/docker-compose.yml logs -f --tail=50 backend
docker compose -f docker/docker-compose.yml logs -f --tail=50 mysql

# 查看 Nginx 访问日志
docker exec purchase-frontend tail -f /var/log/nginx/access.log

# 查看 Nginx 错误日志
docker exec purchase-frontend tail -f /var/log/nginx/error.log

# ── 进入容器 ──

docker exec -it purchase-backend bash
docker exec -it purchase-mysql mysql -u root -p
docker exec -it purchase-redis redis-cli -a <REDIS_PASSWORD>
```

### 2.2 优雅重启

```bash
# Backend 优雅重启（等待现有请求处理完）
docker compose -f docker/docker-compose.yml stop -t 30 backend
docker compose -f docker/docker-compose.yml start backend

# Frontend 零中断重载 Nginx 配置
docker exec purchase-frontend nginx -t   # 先测试配置
docker exec purchase-frontend nginx -s reload
```

---

## 3. 日志管理

### 3.1 日志路径

| 日志 | 位置 | 轮转策略 |
|------|------|---------|
| Backend 应用日志 | `docker logs purchase-backend` | Docker 默认 json-file |
| Nginx 访问日志 | 容器内 `/var/log/nginx/access.log` | 每日轮转，保留 30 天 |
| Nginx 错误日志 | 容器内 `/var/log/nginx/error.log` | 按大小轮转 |
| MySQL 日志 | `docker logs purchase-mysql` | Docker 默认 |
| Redis 日志 | `docker logs purchase-redis` | Docker 默认 |

### 3.2 日志采集（ELK 集成，可选）

```yaml
# docker/docker-compose.yml 追加 logging 配置
services:
  backend:
    logging:
      driver: "json-file"
      options:
        max-size: "50m"
        max-file: "10"

  frontend:
    logging:
      driver: "json-file"
      options:
        max-size: "50m"
        max-file: "10"
```

---

## 4. 数据备份

### 4.1 MySQL 备份

```bash
#!/bin/bash
# backup/mysql-backup.sh — MySQL 每日备份脚本

BACKUP_DIR="/opt/purchase-project/backups/mysql"
RETENTION_DAYS=30
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "$BACKUP_DIR"

# 全量备份
docker exec purchase-mysql \
    mysqldump -u root -p"${MYSQL_ROOT_PASSWORD}" \
    --single-transaction \
    --quick \
    --routines \
    --triggers \
    purchase_db \
    | gzip > "${BACKUP_DIR}/mysql_${TIMESTAMP}.sql.gz"

echo "MySQL 备份完成: mysql_${TIMESTAMP}.sql.gz"

# 清理过期备份
find "$BACKUP_DIR" -name "mysql_*.sql.gz" -mtime +${RETENTION_DAYS} -delete

echo "已清理 ${RETENTION_DAYS} 天前的备份"
```

### 4.2 文件备份

```bash
#!/bin/bash
# backup/file-backup.sh — MinIO 文件备份

BACKUP_DIR="/opt/purchase-project/backups/files"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "$BACKUP_DIR"

# 同步 MinIO 数据目录
docker cp purchase-minio:/data "${BACKUP_DIR}/minio_${TIMESTAMP}"

# 同步上传目录
tar czf "${BACKUP_DIR}/uploads_${TIMESTAMP}.tar.gz" \
    -C /var/lib/docker/volumes purchase-uploads

echo "文件备份完成"
```

### 4.3 一键备份脚本

```bash
#!/bin/bash
# backup/full-backup.sh — 全量备份

echo "====== 开始全量备份 $(date) ======"

# MySQL
/opt/purchase-project/backup/mysql-backup.sh

# 文件
/opt/purchase-project/backup/file-backup.sh

echo "====== 备份完成 ======"
```

### 4.4 设置定时任务

```bash
# 添加 crontab：每天凌晨 3 点执行备份
crontab -e

# 添加：
0 3 * * * /opt/purchase-project/backup/full-backup.sh >> /var/log/backup.log 2>&1
```

---

## 5. 数据恢复

### 5.1 MySQL 恢复

```bash
# 1. 列出备份文件
ls -la /opt/purchase-project/backups/mysql/

# 2. 解压目标备份
gunzip /opt/purchase-project/backups/mysql/mysql_20260709_030000.sql.gz

# 3. 恢复到容器
docker exec -i purchase-mysql \
    mysql -u root -p"${MYSQL_ROOT_PASSWORD}" purchase_db \
    < /opt/purchase-project/backups/mysql/mysql_20260709_030000.sql

# 4. 重启 Backend 刷新连接池
docker compose -f docker/docker-compose.yml restart backend
```

### 5.2 文件恢复

```bash
# 恢复 MinIO 数据
docker compose -f docker/docker-compose.yml stop minio
docker cp /opt/purchase-project/backups/files/minio_20260709_030000/. purchase-minio:/data/
docker compose -f docker/docker-compose.yml start minio
```

---

## 6. 版本升级

### 6.1 升级流程

```mermaid
flowchart TD
    A[1. 检查当前版本] --> B[2. 代码备份]
    B --> C[3. 拉取新代码]
    C --> D[4. 构建新镜像]
    D --> E[5. 滚动更新]
    E --> F{健康检查通过?}
    F -->|是| G[✅ 升级完成]
    F -->|否| H[6. 回滚]
    H --> A
```

### 6.2 升级命令

```bash
cd /opt/purchase-project

# 1. 检查当前版本
docker compose -f docker/docker-compose.yml images

# 2. 备份数据库
/opt/purchase-project/backup/full-backup.sh

# 3. 拉取新代码
git pull origin main
# 或 git checkout v1.1.0

# 4. 构建新镜像
docker compose -f docker/docker-compose.yml build --no-cache

# 5. 滚动更新（逐个替换容器，最小化停机时间）
docker compose -f docker/docker-compose.yml up -d --no-deps backend
docker compose -f docker/docker-compose.yml up -d --no-deps frontend

# 6. 验证
curl http://localhost/api/v1/health
docker compose -f docker/docker-compose.yml ps
```

### 6.3 回滚

```bash
# 回滚到指定 Git 版本
git checkout v1.0.0

# 重建并重启
docker compose -f docker/docker-compose.yml build --no-cache
docker compose -f docker/docker-compose.yml up -d

# 如果需要恢复数据库
# 执行 5.1 MySQL 恢复流程
```

---

## 7. 监控告警

### 7.1 容器监控

```bash
# 资源使用情况
docker stats --no-stream

# 磁盘使用
df -h
docker system df

# 定期清理未使用的镜像和卷（谨慎）
docker system prune -a --volumes --filter "until=24h"
```

### 7.2 关键指标

| 指标 | 监控命令 | 告警阈值 |
|------|---------|---------|
| 磁盘使用率 | `df -h /` | > 80% |
| 内存使用率 | `free -m` | > 90% |
| Backend 响应时间 | `curl -w "%{time_total}" /api/v1/health` | > 2s |
| 容器运行状态 | `docker ps --filter "status=exited"` | 任何异常退出 |

### 7.3 简易健康检查脚本

```bash
#!/bin/bash
# health-check.sh — 定时健康检查

ENDPOINT="http://localhost/api/v1/health"
TIMEOUT=5

response=$(curl -s -o /dev/null -w "%{http_code}" --max-time $TIMEOUT "$ENDPOINT")

if [ "$response" != "200" ]; then
    echo "[$(date)] 健康检查失败！HTTP $response" >> /var/log/health-alert.log

    # 自动重启 Backend（可选）
    cd /opt/purchase-project
    docker compose -f docker/docker-compose.yml restart backend
fi
```

```bash
# 添加 crontab：每 5 分钟执行一次健康检查
*/5 * * * * /opt/purchase-project/health-check.sh
```

---

## 8. 故障排查

### 8.1 常见问题

| 问题 | 可能原因 | 解决方案 |
|------|---------|---------|
| 502 Bad Gateway | Backend 未启动或挂了 | `docker logs purchase-backend --tail=50` 查看错误日志 |
| 数据库连接拒绝 | MySQL 未就绪 | 等待健康检查通过，或 `docker compose restart mysql` |
| 页面空白 | 前端构建产物丢失 | 重新构建前端镜像 |
| 登录失败 | 数据库初始化未执行 | 检查 `docker/mysql/init.sql` 是否正确执行 |
| SSE 连接中断 | proxy_read_timeout 太短 | 增加到 300s |
| 磁盘满 | 日志或备份积累 | 清理过期备份和 Docker 日志 |
| 内存溢出 | Redis 或 MySQL 内存不足 | 限制 maxmemory 或增加资源 |

### 8.2 诊断命令

```bash
# 查看最近 5 分钟的错误日志
docker logs purchase-backend --since 5m | grep -i error

# 查看 MySQL 慢查询
docker exec purchase-mysql mysql -u root -p -e "SHOW FULL PROCESSLIST;"

# 查看 Redis 内存使用
docker exec purchase-redis redis-cli -a <PASSWORD> INFO memory

# 查看 Docker 磁盘占用
docker system df -v

# 测试 API 连通性
curl -v http://localhost/api/v1/health
```

### 8.3 Emergency Restart（紧急恢复）

```bash
# 情况：所有服务无响应，需要快速恢复
cd /opt/purchase-project

# 1. 强制停止
docker compose -f docker/docker-compose.yml down --timeout 10

# 2. 启动数据库（必须）
docker compose -f docker/docker-compose.yml up -d mysql redis minio

# 3. 等待数据库就绪
sleep 15

# 4. 启动应用
docker compose -f docker/docker-compose.yml up -d backend frontend

# 5. 验证
sleep 5
curl http://localhost/api/v1/health
```

---

## 9. 安全运维

### 9.1 定期任务清单

| 频率 | 任务 | 命令 |
|------|------|------|
| 每日 | 数据库备份 | `backup/full-backup.sh` |
| 每周 | 检查证书到期时间 | `openssl x509 -enddate -noout -in docker/nginx/certs/fullchain.pem` |
| 每月 | 清理 Docker 垃圾 | `docker system prune -a --filter "until=720h"` |
| 每月 | 更新系统补丁 | `apt update && apt upgrade -y` |
| 按需 | 修改默认密码 | 更新 .env 并重启服务 |

### 9.2 审计日志

```bash
# 查看 Backend 登录日志
docker logs purchase-backend | grep "登录"

# 查看 API 请求统计
docker exec purchase-frontend cat /var/log/nginx/access.log \
    | awk '{print $7}' | sort | uniq -c | sort -rn | head -20
```

---

## 10. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整运维手册 |
