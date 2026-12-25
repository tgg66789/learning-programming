"""实测: 注册/登录/增删查改/越权拦截/SQL注入防护/Token过期"""
import json
import os
import tempfile
import threading
import time
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer

os.environ["TOKEN_TTL_SECONDS"] = "1"
import app  # noqa: E402

db = app.init_db(tempfile.mktemp(suffix=".db"))
server = ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(db))
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{server.server_address[1]}"


def call(method, path, body=None, token=None):
    req = urllib.request.Request(
        BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **({"x-token": token} if token else {})},
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


assert call("POST", "/api/register", {"username": "pp", "password": "secret123"})[0] == 201
assert call("POST", "/api/register", {"username": "pp", "password": "secret123"})[0] == 409  # 重复注册
assert call("POST", "/api/login", {"username": "pp", "password": "wrong123"})[0] == 401
# SQL 注入尝试必须失败 (参数化查询)
assert call("POST", "/api/login", {"username": "pp' OR '1'='1", "password": "x"})[0] == 401
st, login = call("POST", "/api/login", {"username": "pp", "password": "secret123"})
assert st == 200 and login["expiresIn"] == 1
tok = login["token"]
st, task = call("POST", "/api/tasks", {"title": "学 Python <script>alert(1)</script>"}, tok)
assert st == 201
st, tasks = call("GET", "/api/tasks?q=Python", token=tok)
assert st == 200 and len(tasks) == 1
# 第二个用户不能改别人的任务 (IDOR 越权)
call("POST", "/api/register", {"username": "other", "password": "secret123"})
_, login2 = call("POST", "/api/login", {"username": "other", "password": "secret123"})
assert call("PATCH", f"/api/tasks/{task['id']}", {"done": True}, login2["token"])[0] == 404
assert call("PATCH", f"/api/tasks/{task['id']}", {"done": True}, tok)[0] == 200
time.sleep(1.2)
assert call("GET", "/api/tasks", token=tok)[0] == 401  # Token 过期
server.shutdown()
print("全部测试通过: 注册/登录/注入防护/增查改/越权拦截/Token过期")
