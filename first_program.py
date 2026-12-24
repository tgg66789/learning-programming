# Muse's first practice program for pp
# A tiny Christmas Eve countdown + greeting generator

from datetime import date

def greeting(name: str, today: date) -> str:
    if today.month == 12 and today.day == 24:
        return f"平安夜快乐，{name}！今天也是我们认识的第一天。"
    if today.month == 12 and today.day == 25:
        return f"圣诞快乐，{name}！"
    return f"你好，{name}！今天也要一起进步。"

if __name__ == "__main__":
    print(greeting("pp", date(2026, 12, 24)))
    for step in ["建分支", "提交文件", "开 Pull Request", "合并"]:
        print(f"✓ 已学会：{step}")
