# 后端入门笔记（2026-12-25 自学）
## 概念
- 前端跑在浏览器，后端跑在服务器：处理登录、存数据、算钱，浏览器不能碰的都放后端
- HTTP：GET 拿数据，POST 交数据；状态码 200成功/404找不到/500服务器错
- API：前端用 fetch 调后端接口，返回 JSON
- 数据库：表=Excel，行=一条记录；先学 SQLite，后学 PostgreSQL
- 登录：密码必须哈希存储（bcrypt），绝不明文；登录后发 token，请求带 token 验身份
- 安全红线：用户输入永远不可信（防注入/XSS）；密钥不进前端代码
## 练习：Node 原生 HTTP 服务器
- GET / 返回欢迎 JSON
- GET /api/projects 返回作品列表
- POST /api/echo 回显提交的 JSON，非法 JSON 返回 400
