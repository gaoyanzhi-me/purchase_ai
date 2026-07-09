# 05 HTTPS 与证书管理

> **文档版本:** v1.0
>
> **所属阶段:** Phase 07 — Deployment
>
> **文档类型:** AI Coding Specification（部署操作手册）
>
> **前置依赖:** Phase 07 03_NGINX.md / Phase 07 04_DEPLOYMENT.md
>
> **冻结原则:** 本文档定义的 HTTPS 方案、证书管理流程不可修改。

---

## AI Coding Rules（最高优先级，禁止修改）

```
严禁修改 HTTPS 端口（443）。
严禁修改证书存储路径（/etc/nginx/certs/）。
严禁跳过 HTTPS 部署到公网的生产环境。
```

---

## 1. 文档目标

定义采购智能 AI Agent 平台 HTTPS 方案的完整设计，包括：

- Let's Encrypt 免费证书自动签发与续期
- 自签名证书（内网/测试场景）
- HTTP → HTTPS 强制跳转
- Nginx SSL 配置
- 证书生命周期管理

---

## 2. HTTPS 方案选择

| 方案 | 适用场景 | 费用 | 自动化 |
|------|---------|------|--------|
| **Let's Encrypt** | 公网生产环境（推荐） | 免费 | certbot 自动续期 |
| 自签名证书 | 内网/开发/测试 | 免费 | 手动 |
| 商业证书 | 企业合规要求 | 付费 | 按供应商 |

> **最终选择：Let's Encrypt（公网）+ 自签名证书（内网）**

---

## 3. Let's Encrypt 方案

### 3.1 前置条件

| 条件 | 说明 |
|------|------|
| 公网 IP | 服务器有独立公网 IP |
| 域名 | 如 `purchase.example.com` |
| DNS 解析 | 域名 A 记录指向服务器公网 IP |
| 端口 80 | 必须开放（ACME 验证需要） |

### 3.2 签发证书

```bash
# 1. 安装 certbot
sudo apt update && sudo apt install -y certbot

# 2. 停止占用 80 端口的服务
docker compose -f docker/docker-compose.yml stop frontend

# 3. 签发证书（standalone 模式）
sudo certbot certonly \
    --standalone \
    --non-interactive \
    --agree-tos \
    --email admin@example.com \
    -d purchase.example.com

# 证书位置：
# 证书链: /etc/letsencrypt/live/purchase.example.com/fullchain.pem
# 私钥:   /etc/letsencrypt/live/purchase.example.com/privkey.pem
```

### 3.3 部署证书到 Nginx

```bash
# 方法 1: 复制到项目目录（推荐，与 Compose 卷挂载对齐）
sudo cp /etc/letsencrypt/live/purchase.example.com/fullchain.pem \
       docker/nginx/certs/fullchain.pem
sudo cp /etc/letsencrypt/live/purchase.example.com/privkey.pem \
       docker/nginx/certs/privkey.pem
sudo chmod 644 docker/nginx/certs/*.pem

# 方法 2: 创建软链接
sudo ln -sf /etc/letsencrypt/live/purchase.example.com/fullchain.pem \
            docker/nginx/certs/fullchain.pem
sudo ln -sf /etc/letsencrypt/live/purchase.example.com/privkey.pem \
            docker/nginx/certs/privkey.pem
```

### 3.4 自动续期

```bash
# certbot 默认创建了 systemd timer，每 12 小时检查一次
sudo systemctl status certbot.timer

# 手动测试续期（不实际续期）
sudo certbot renew --dry-run

# 创建续期后钩子：续期后自动复制证书并重载 Nginx
sudo mkdir -p /etc/letsencrypt/renewal-hooks/deploy

sudo tee /etc/letsencrypt/renewal-hooks/deploy/purchase-deploy.sh << 'EOF'
#!/bin/bash
# 证书续期后：复制到项目目录 + 重载 Nginx
set -e
DOMAIN="purchase.example.com"
CERT_DIR="/opt/purchase-project/docker/nginx/certs"

cp /etc/letsencrypt/live/$DOMAIN/fullchain.pem $CERT_DIR/fullchain.pem
cp /etc/letsencrypt/live/$DOMAIN/privkey.pem $CERT_DIR/privkey.pem
chmod 644 $CERT_DIR/*.pem

# 重载 Nginx（仅 SSL 配置重载，不中断服务）
docker exec purchase-frontend nginx -s reload
echo "$(date): 证书续期完成并已重载 Nginx" >> /var/log/cert-renew.log
EOF

sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/purchase-deploy.sh
```

---

## 4. Nginx HTTPS 配置

```nginx
# docker/nginx/default.conf（追加 HTTPS server 块）

# HTTP → HTTPS 强制跳转
server {
    listen 80;
    server_name purchase.example.com;
    return 301 https://$host$request_uri;
}

# HTTPS
server {
    listen 443 ssl http2;
    server_name purchase.example.com;

    # SSL 证书
    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;

    # SSL 协议与加密套件（现代配置）
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;

    # SSL 会话缓存
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # HSTS（强制 HTTPS，有效期 1 年）
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # 根目录
    root /usr/share/nginx/html;
    index index.html;

    # API 反向代理（HTTP 协议，内部通信无需加密）
    location /api/ {
        proxy_pass http://backend;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;  # 告知后端原始请求为 HTTPS

        # SSE 优化
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 180s;
        proxy_set_header Connection '';
    }

    # SPA 静态文件
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

---

## 5. 自签名证书（内网/测试）

```bash
# 生成自签名证书（有效期 365 天）
mkdir -p docker/nginx/certs

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout docker/nginx/certs/privkey.pem \
    -out docker/nginx/certs/fullchain.pem \
    -subj "/C=CN/ST=Beijing/L=Beijing/O=Purchase/CN=localhost"

# 浏览器会显示"不安全"警告，需手动信任
# 仅用于内网测试环境
```

---

## 6. SSL 安全验证

```bash
# 在线验证（公网）
# 访问 https://www.ssllabs.com/ssltest/analyze.html?d=purchase.example.com

# 命令行验证
echo | openssl s_client -connect purchase.example.com:443 -servername purchase.example.com 2>/dev/null | openssl x509 -noout -dates
# 预期: notBefore=... notAfter=...（有效期 90 天）
```

---

## 7. 文档版本历史

| 版本 | 日期 | 作者 | 变更说明 |
|------|------|------|----------|
| v1.0 | 2026-07-09 | AI Architect | 初始版本，HTTPS 完整方案 |
