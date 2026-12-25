"""Python 全栈练习: 任务管理 API
后端: Python 标准库 http.server + sqlite3 (真数据库, 参数化查询防 SQL 注入)
安全: pbkdf2 密码哈希+盐 / Token 24h 过期 / 资源归属校验 / 输入校验
前端: index.html 用 fetch 调用, textContent 渲染防 XSS
"""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

TOKEN_TTL = int(os.environ.get("TOKEN_TTL_SECONDS", 24 * 60 * 60))
SESSIONS: dict[str, dict] = {}  # token -> {user, exp}; 生产环境放 Redis/JWT


def hash_password(pw: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"pbkdf2${salt}${digest}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, salt, digest = stored.split("$")
    except ValueError:
        return False
    calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return hmac.compare_digest(calc, digest)  # 常量时间比较, 防时序攻击


def init_db(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, pw TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_tasks_owner ON tasks(owner);
        """
    )
    conn.commit()
    return conn


def make_handler(conn: sqlite3.Connection):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # 测试时保持安静
            pass

        def send_json(self, code: int, obj) -> None:
            body = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def read_json(self):
            try:
                length = int(self.headers.get("Content-Length", 0))
                return json.loads(self.rfile.read(length) or b"{}")
            except (ValueError, json.JSONDecodeError):
                return None

        def current_user(self):
            sess = SESSIONS.get(self.headers.get("x-token", ""))
            if sess and sess["exp"] > time.time():
                return sess["user"]
            return None

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/":
                html = (Path(__file__).parent / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return
            if u.path == "/api/tasks":
                user = self.current_user()
                if not user:
                    return self.send_json(401, {"err": "未登录或 Token 已过期"})
                q = parse_qs(u.query)
                keyword = q.get("q", [""])[0]
                limit = min(int(q.get("limit", ["50"])[0] or 50), 100)  # 分页上限, 防一次拉爆
                rows = conn.execute(
                    "SELECT id,title,done FROM tasks WHERE owner=? AND title LIKE ? ORDER BY id DESC LIMIT ?",
                    (user, f"%{keyword}%", limit),
                ).fetchall()
                return self.send_json(200, [dict(r) for r in rows])
            self.send_json(404, {"err": "接口不存在"})

        def do_POST(self):
            u = urlparse(self.path)
            b = self.read_json()
            if b is None:
                return self.send_json(400, {"err": "JSON 不合法"})
            if u.path == "/api/register":
                name, pw = str(b.get("username", "")).strip(), str(b.get("password", ""))
                if not name or len(pw) < 6:
                    return self.send_json(400, {"err": "账号必填, 密码至少 6 位"})
                try:
                    conn.execute("INSERT INTO users(username,pw) VALUES(?,?)", (name, hash_password(pw)))
                    conn.commit()
                except sqlite3.IntegrityError:
                    return self.send_json(409, {"err": "用户已存在"})
                return self.send_json(201, {"ok": 1})
            if u.path == "/api/login":
                row = conn.execute(
                    "SELECT pw FROM users WHERE username=?", (str(b.get("username", "")),)
                ).fetchone()
                if not row or not verify_password(str(b.get("password", "")), row["pw"]):
                    return self.send_json(401, {"err": "账号或密码错误"})
                token = secrets.token_urlsafe(32)
                SESSIONS[token] = {"user": b["username"], "exp": time.time() + TOKEN_TTL}
                return self.send_json(200, {"token": token, "expiresIn": TOKEN_TTL})
            if u.path == "/api/tasks":
                user = self.current_user()
                if not user:
                    return self.send_json(401, {"err": "未登录或 Token 已过期"})
                title = str(b.get("title", "")).strip()
                if not title or len(title) > 100:
                    return self.send_json(400, {"err": "标题必填且不超过 100 字"})
                cur = conn.execute(
                    "INSERT INTO tasks(owner,title,created_at) VALUES(?,?,?)", (user, title, time.time())
                )
                conn.commit()
                return self.send_json(201, {"id": cur.lastrowid, "title": title, "done": 0})
            self.send_json(404, {"err": "接口不存在"})

        def do_PATCH(self):
            u = urlparse(self.path)
            b = self.read_json()
            user = self.current_user()
            if not user:
                return self.send_json(401, {"err": "未登录或 Token 已过期"})
            if u.path.startswith("/api/tasks/") and b is not None:
                task_id = u.path.split("/")[3]
                # WHERE 带 owner: 只能改自己的任务, 防越权 (IDOR)
                cur = conn.execute(
                    "UPDATE tasks SET done=? WHERE id=? AND owner=?",
                    (1 if b.get("done") else 0, task_id, user),
                )
                conn.commit()
                if cur.rowcount == 0:
                    return self.send_json(404, {"err": "任务不存在"})
                return self.send_json(200, {"ok": 1})
            self.send_json(404, {"err": "接口不存在"})

    return Handler


if __name__ == "__main__":
    db = init_db(str(Path(__file__).parent / "app.db"))
    port = int(os.environ.get("PORT", 8000))
    print(f"running on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), make_handler(db)).serve_forever()
