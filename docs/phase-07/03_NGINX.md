# 03 Nginx 反向代理

> **文档版本:** v1.0
>
> **所属阶段:** Phase 07 — Deployment
>
> **文档类型:** AI Coding Specification（唯一代码生成依据）
>
> **前置依赖:** Phase 06 01_FRONTEND_ARCHITECTURE.md / Phase 07 01_DOCKER.md / Phase 07 02_DOCKER_COMPOSE.md
>
> **冻结原则:** 本文档定义的 Nginx 配置、代理规则、SSE 优化不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改反向代理路径映射（/ → SPA, /api/* → Backend）。
严禁修改 SSE 代理缓冲关闭配置。
严禁修改安全响应头。
严禁新增 location 块（仅 / 和 /api/）。
```

---

## 1. 文档目标

定义前端 Nginx 容器的完整配置，包括：

- SPA 静态文件 serve
- `/api/*` 反向代理到 Backend
- SSE 长连接优化
- Gzip 压缩
- 安全响应头
- 限流策略

---

## 2. Nginx 配置分层

```
docker/nginx/
├── nginx.conf          # 主配置（worker / events / gzip / upstream）
└── default.conf        # 站点配置（server / location）
```

---

## 3. nginx.conf — 主配置

```nginx
# docker/nginx/nginx.conf
# ──────────────────────────────────────────
# Nginx 主配置
# ──────────────────────────────────────────

user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

# 事件模块
events {
    worker_connections 1024;
    use epoll;
    multi_accept on;
}

http {
    # ── 基础设置 ──
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # 日志格式（JSON，便于 ELK 采集）
    log_format json escape=json '{'
        '"time":"$time_iso8601",'
        '"remote_addr":"$remote_addr",'
        '"method":"$request_method",'
        '"uri":"$request_uri",'
        '"status":$status,'
        '"body_bytes":$body_bytes_sent,'
        '"request_time":$request_time,'
        '"upstream_addr":"$upstream_addr",'
        '"upstream_status":$upstream_status,'
        '"upstream_response_time":"$upstream_response_time",'
        '"http_referer":"$http_referer",'
        '"http_user_agent":"$http_user_agent"'
    '}';

    access_log /var/log/nginx/access.log json;

    # ── 性能优化 ──
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    keepalive_requests 100;
    types_hash_max_size 2048;
    server_tokens off;

    # ── 上传限制 ──
    client_max_body_size 20M;
    client_body_buffer_size 128k;
    client_header_buffer_size 1k;
    large_client_header_buffers 4 4k;

    # ── Gzip 压缩 ──
    gzip on;
    gzip_vary on;
    gzip_comp_level 5;
    gzip_min_length 256;
    gzip_proxied any;
    gzip_types
        text/plain
        text/css
        text/javascript
        application/javascript
        application/json
        application/xml
        image/svg+xml
        font/woff2;

    # ── 安全响应头 ──
    add_header X-Frame-Options SAMEORIGIN always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy strict-origin-when-cross-origin always;

    # ── 上游服务器 ──
    upstream backend {
        server backend:8000;
        keepalive 32;
    }

    # ── 包含站点配置 ──
    include /etc/nginx/conf.d/*.conf;
}
```

---

## 4. default.conf — 站点配置

```nginx
# docker/nginx/default.conf
# ──────────────────────────────────────────
# 站点配置：SPA 静态文件 + API 反向代理
# ──────────────────────────────────────────

# HTTP（80 端口）
server {
    listen 80;
    server_name _;

    # 访问日志
    access_log /var/log/nginx/access.log json;
    error_log /var/log/nginx/error.log;

    # 根目录
    root /usr/share/nginx/html;
    index index.html;

    # ── API 反向代理 ──
    location /api/ {
        proxy_pass http://backend;
        proxy_http_version 1.1;

        # 请求头转发
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port $server_port;

        # 超时设置
        proxy_connect_timeout 30s;
        proxy_send_timeout 60s;
        proxy_read_timeout 180s;  # SSE 长连接 3 分钟

        # ⚠️ SSE 关键配置：必须关闭缓冲
        proxy_buffering off;
        proxy_cache off;
        proxy_request_buffering off;

        # 长连接
        proxy_set_header Connection '';
    }

    # ── SPA 静态文件 ──
    location / {
        try_files $uri $uri/ /index.html;

        # 静态资源缓存
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            expires 30d;
            add_header Cache-Control "public, immutable";
        }
    }

    # ── 健康检查端点（无日志） ──
    location /health {
        access_log off;
        return 200 "OK";
    }
}
```

---

## 5. SSE 配置详解

SSE 需要长连接和零缓冲，以下配置缺一不可：

| 配置项 | 值 | 原因 |
|--------|-----|------|
| `proxy_buffering` | `off` | 禁用 Nginx 缓冲，Token 实时推送到前端 |
| `proxy_cache` | `off` | 禁止缓存 SSE 流 |
| `proxy_request_buffering` | `off` | 允许客户端持续发送数据（如有需要） |
| `proxy_read_timeout` | `180s` | SSE 最大连接时长，超过则断开 |
| `proxy_set_header Connection` | `''` | 清空 Connection 头，保持长连接 |
| `proxy_http_version` | `1.1` | HTTP/1.1 支持分块传输 |
| `chunked_transfer_encoding` | `on`（默认） | 流式数据传输 |

---

## 6. 安全配置

### 6.1 限流

```nginx
# 在 http 块中添加限流区域
http {
    # IP 限流：每秒 10 个请求，突发 20
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

    # 连接数限流：每 IP 10 个并发连接
    limit_conn_zone $binary_remote_addr zone=conn_limit:10m;
}

# 在 API location 中应用限流
location /api/ {
    limit_req zone=api_limit burst=20 nodelay;
    limit_conn conn_limit 10;
    # ... 其余代理配置
}

# 登录接口单独限流：每秒 1 次，防止暴力破解
location /api/v1/auth/login {
    limit_req zone=api_limit burst=3 nodelay;
    proxy_pass http://backend;
    # ... 其余代理配置
}
```

### 6.2 IP 白名单（可选）

```nginx
# 管理接口仅允许内网访问
location /api/v1/admin/ {
    allow 192.168.0.0/16;
    allow 10.0.0.0/8;
    deny all;
    proxy_pass http://backend;
}
```

---

## 7. 缓存策略

| 资源类型 | 缓存时间 | Cache-Control |
|---------|---------|--------------|
| index.html | 不缓存 | `no-cache` |
| JS/CSS（带 hash） | 30 天 | `public, immutable` |
| 图片/字体 | 30 天 | `public, immutable` |
| API 响应 | 不缓存 | Nginx 不做缓存 |

---

## 8. 日志轮转

```bash
# /etc/logrotate.d/nginx（宿主机配置）
/var/log/nginx/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 640 nginx adm
    sharedscripts
    postrotate
        [ -f /var/run/nginx.pid ] && kill -USR1 `cat /var/run/nginx.pid`
    endscript
}
```

---

## 9. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，完整 Nginx 配置设计 |
