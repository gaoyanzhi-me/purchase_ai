# 监控系统配置指南

## 1. Prometheus 配置

Prometheus 已配置为抓取后端的 `/metrics` 端点。

**检查步骤：**
1. 访问 http://your-server:13703/targets
2. 确认 `purchase-backend` 目标状态为 UP
3. 如果状态为 DOWN，检查后端是否正常运行

**常见问题：**
- 如果目标显示 `connection refused`，说明后端未启动或端口不对
- 如果显示 `context deadline exceeded`，说明网络不通

## 2. Grafana 配置

Grafana 已配置 Prometheus 和 Loki 数据源。

**访问地址：** http://your-server:13704
**默认账号：** admin / admin

**检查步骤：**
1. 登录 Grafana
2. 左侧菜单 → Configuration → Data Sources
3. 确认 Prometheus 和 Loki 数据源状态为绿色

**预置仪表盘：**
- purchase-ai-overview: HTTP 请求、LLM 调用、图执行指标
- purchase-ai-logs: 日志查看（需要 Loki）

## 3. Langfuse 配置

Langfuse 需要配置环境变量才能启用。

**访问地址：** http://your-server:13705

**配置步骤：**

### 3.1 创建 Langfuse 项目

1. 访问 http://your-server:13705
2. 首次访问需要创建管理员账号
3. 创建项目，获取 Public Key 和 Secret Key

### 3.2 配置后端环境变量

编辑 `docker/.env` 文件，添加以下配置：

```bash
# Langfuse 配置
LANGFUSE_ENABLED=true
LANGFUSE_PUBLIC_KEY=pk-lf-xxxxxxxxxxxx  # 从 Langfuse 项目设置获取
LANGFUSE_SECRET_KEY=sk-lf-xxxxxxxxxxxx  # 从 Langfuse 项目设置获取
LANGFUSE_HOST=http://langfuse:3000
LANGFUSE_TRACING_ENABLED=true
LANGFUSE_DEBUG=false
```

### 3.3 重启后端服务

```bash
cd docker
docker compose restart backend
```

### 3.4 验证配置

1. 查看后端日志，确认 Langfuse 初始化成功：
   ```bash
   docker compose logs backend | grep langfuse
   ```
   应该看到：`Langfuse 初始化成功: host=http://langfuse:3000`

2. 在后端进行一些操作（如对话、分析等）
3. 访问 Langfuse 界面，查看 Traces 页面是否有数据

## 4. 常见问题排查

### 4.1 Prometheus 无数据

**检查后端 metrics 端点：**
```bash
# 在服务器上执行
curl http://localhost:13701/metrics
```

应该返回 Prometheus 格式的指标数据。

**检查 Prometheus 目标状态：**
访问 http://your-server:13703/targets，查看 `purchase-backend` 目标。

### 4.2 Grafana 无数据

**检查数据源连接：**
1. Grafana → Configuration → Data Sources
2. 点击 Prometheus 数据源
3. 点击 "Save & Test" 按钮
4. 应该显示 "Data source is working"

**检查仪表盘：**
1. Grafana → Dashboards
2. 打开 purchase-ai-overview 仪表盘
3. 右上角选择时间范围（如 Last 1 hour）

### 4.3 Langfuse 无数据

**检查环境变量：**
```bash
docker compose exec backend env | grep LANGFUSE
```

**检查后端日志：**
```bash
docker compose logs backend | grep -i langfuse
```

**常见错误：**
- `Langfuse 已启用但未配置 public_key/secret_key`：需要配置密钥
- `Langfuse 初始化失败`：检查网络连接和密钥是否正确

## 5. 生成测试数据

配置完成后，需要进行一些操作来生成监控数据：

1. **HTTP 请求指标**：访问前端页面，进行对话、分析等操作
2. **LLM 调用指标**：进行对话或需求分析
3. **图执行指标**：进行需求分析、供应商评估等操作
4. **Langfuse 追踪**：进行 LLM 相关操作

## 6. 端口说明

| 服务 | 端口 | 说明 |
|------|------|------|
| 后端 API | 13701 | FastAPI 服务 |
| 前端 | 13702 | Nginx 静态文件 |
| Prometheus | 13703 | 监控数据采集 |
| Grafana | 13704 | 监控可视化 |
| Langfuse | 13705 | LLM 可观测性 |
| Loki | 13706 | 日志聚合 |

## 7. 联系支持

如果按照以上步骤配置后仍然无法看到数据，请检查：

1. Docker 容器是否正常运行：`docker compose ps`
2. 容器日志是否有错误：`docker compose logs`
3. 网络是否通畅：`docker compose exec backend ping prometheus`
