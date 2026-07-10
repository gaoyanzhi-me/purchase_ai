# 登录JWT鉴权设计文档

> 版本：v1.0  
> 更新日期：2026-07-10  
> 技术栈：前后端分离 + JWT + Redis

---

## 目录

- [一、登录流程](#一登录流程)
- [二、访问受保护接口流程](#二访问受保护接口流程)
- [三、刷新Token流程](#三刷新token流程)
- [四、退出登录流程](#四退出登录流程)
- [五、Redis数据结构设计](#五redis数据结构设计)
- [六、安全要点汇总](#六安全要点汇总)

---

## 一、登录流程

### 1.1 前端

1. 用户输入用户名/密码，点击登录按钮。
2. 前端对密码做初步处理（可选，如前端先做一次哈希，但推荐 HTTPS 下直接传明文，由后端加盐哈希）。
3. 发送 `POST` 请求到 `/api/auth/login`，请求体携带：
   ```json
   {
     "username": "string",
     "password": "string"
   }
   收到后端响应后处理：

成功：获取 accessToken 和 refreshToken

accessToken → 存入内存变量（如 Vuex / Pinia / Redux / Zustand）

refreshToken → 存入 localStorage（或 httpOnly Cookie，更安全）

失败：提示错误信息给用户。

后续所有 API 请求均在请求头中携带：

text
Authorization: Bearer {accessToken}

### 1.2 后端

接收 { username, password }。

查询数据库，验证用户是否存在。

验证密码（使用加盐哈希比对，如 bcrypt）。

验证失败 → 返回 401 Unauthorized；验证成功 → 继续。

生成两个 Token：

accessToken

有效期：短（建议 15 分钟）

Payload 包含：userId、username、role 等

refreshToken

有效期：长（建议 3 天）

Payload 包含：userId、jti（JWT ID，唯一标识）

将 refreshToken 相关信息存入 Redis：

Key：refresh_token:{userId}

Value：refreshToken 的 jti（或直接存整个 refreshToken 字符串）

过期时间：与 refreshToken 有效期一致（3 天）

返回响应给前端：

json
{
  "accessToken": "string",
  "refreshToken": "string",
  "userInfo": {
    "userId": "string",
    "username": "string",
    "role": "string"
  }
}

## 二、访问受保护接口流程

### 2.1 前端（请求拦截器）

从内存中取出 accessToken。

判断 accessToken 是否存在：

存在 → 请求头携带 Authorization: Bearer {accessToken}。

不存在 → 直接跳转登录页（或尝试刷新 Token）。

发送请求。

收到响应后处理：

200 成功 → 正常处理业务数据。

401 未授权 → accessToken 已过期，调用刷新 Token 接口：

刷新成功 → 用新的 accessToken 重放原请求。

刷新失败 → 清除本地存储的 Token 和用户信息，跳转登录页。

### 2.2 后端（中间件/拦截器）

从请求头获取 Authorization: Bearer {token}。

判断 Token 是否存在：

无 Token → 返回 401 Unauthorized。

验证 accessToken 签名和有效期：

有效 → 解析 payload，注入上下文（如 req.user = { userId, username, role }），放行。

过期 → 返回 401 Unauthorized（让前端去刷新）。

无效/伪造 → 返回 401 Unauthorized。

## 三、刷新Token流程

### 3.1 前端

请求拦截器收到 401 响应，且当前请求不是登录/刷新接口本身时触发。

从 localStorage 取出 refreshToken。

判断 refreshToken 是否存在：

不存在 → 直接跳转登录页。

发送 POST 请求到 /api/auth/refresh，请求体携带：

json
{
  "refreshToken": "string"
}
处理响应：

成功：

更新内存中的 accessToken。

如果后端也返回了新的 refreshToken，更新 localStorage。

重放之前失败的请求。

失败：

清除所有 Token 和用户信息。

跳转登录页。

### 3.2 后端

接收 { refreshToken }。

验证 refreshToken 签名和有效期：

无效/过期 → 返回 401 Unauthorized。

解析 payload，得到 userId 和 jti。

查询 Redis：

Key：refresh_token:{userId}

比对 Redis 中的值是否与 jti 一致（或直接比对整个 refreshToken）

不一致或不存在 → 返回 401 Unauthorized（refreshToken 已被使用/撤销）

验证通过，执行 Token 轮转（防止重放攻击）：

删除 Redis 中旧的 refreshToken。

生成新的 accessToken 和 refreshToken（含新 jti）。

将新的 refreshToken 存入 Redis，重置过期时间。

返回响应给前端：

json
{
  "accessToken": "string",
  "refreshToken": "string"
}

## 四、退出登录流程

### 4.1 前端

用户点击退出登录按钮。

发送 POST 请求到 /api/auth/logout，请求体携带（可选）：

json
{
  "refreshToken": "string"
}
无论后端响应如何，前端本地清除：

内存中的 accessToken

localStorage 中的 refreshToken

用户状态信息

跳转到登录页。

### 4.2 后端

接收 { refreshToken }（也可通过解析当前 accessToken 得到 userId）。

解析 refreshToken，得到 userId。

删除 Redis 中的 Key：refresh_token:{userId}。

（可选）将当前 accessToken 加入黑名单：

Key：blacklist:{accessToken的jti}

Value：1

过期时间：与 accessToken 剩余有效期一致

返回成功响应。

## 五、Redis数据结构设计

场景	Key 格式	Value	过期时间
刷新Token存储	refresh_token:{userId}	jti（Token 唯一 ID）	3 天
Token 黑名单（可选）	blacklist:{jti}	1	accessToken 剩余有效期
登录失败计数（防爆破）	login_fail:{username}	失败次数	15 分钟
用户在线状态（可选）	user_online:{userId}	1	30 分钟（心跳续期）
Token 有效期配置建议
Token 类型	有效期	说明
accessToken	15 分钟	短时效，降低泄露风险
refreshToken	3 天	长时效，用于无感刷新
Redis refresh_token	3 天	与 refreshToken 有效期同步