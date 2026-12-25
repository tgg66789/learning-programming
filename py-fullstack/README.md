# Python 全栈练习：任务管理

后端 Python 标准库 `http.server` + SQLite，前端原生 HTML/JS + fetch。

- 密码 pbkdf2 哈希 + 盐，常量时间比较
- Token 24 小时过期
- 参数化查询防 SQL 注入
- 任务归属校验防越权（IDOR）
- 前端 textContent 渲染防 XSS

运行：`python3 app.py` 后打开 http://127.0.0.1:8000
测试：`python3 test_app.py`
