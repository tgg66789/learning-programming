"""护栏版限流：防 API/发布频率超限。limits 5.8.0 实测。
坑: parse("0/minute") 不报错(永远拒绝); cost 负数被接受; cost>limit 时
FixedWindow 返回 False 却把配额扣光(remaining=0), MovingWindow 不扣;
test() 只查不扣; MemoryStorage 只在单进程内有效, cron 每轮新进程=计数清零,
跨轮次必须用 Redis 等持久后端, 不能拿内存版冒充跨进程限流。
"""
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter

class RateGuard:
    def __init__(self, spec: str):
        item = parse(spec)  # 坏粒度在这里抛 ValueError
        if item.amount <= 0:
            raise ValueError(f"配额必须>0: {spec!r}")
        self.item, self.limiter = item, MovingWindowRateLimiter(MemoryStorage())

    def _key(self, account: str, action: str) -> tuple[str, str]:
        account, action = account.strip().lower(), action.strip().lower()
        if not account or not action:
            raise ValueError("account/action 不能为空(空标识会串桶)")
        return account, action

    def allow(self, account: str, action: str, cost: int = 1) -> dict:
        if not isinstance(cost, int) or isinstance(cost, bool) or not 1 <= cost <= self.item.amount:
            raise ValueError(f"cost 必须是 1..{self.item.amount} 的整数: {cost!r}")
        key = self._key(account, action)
        ok = self.limiter.hit(self.item, *key, cost=cost)
        stats = self.limiter.get_window_stats(self.item, *key)
        return {"allowed": ok, "remaining": stats.remaining, "reset_time": stats.reset_time}

    def peek(self, account: str, action: str) -> bool:
        return self.limiter.test(self.item, *self._key(account, action))

def test_basic_and_isolation():
    g = RateGuard("3/minute")
    assert [g.allow("XHS", "publish")["allowed"] for _ in range(3)] == [True]*3
    r = g.allow("xhs", "publish"); assert r["allowed"] is False and r["remaining"] == 0
    assert g.allow("xhs", "comment")["allowed"] is True   # action 分桶
    assert g.allow("tiktok", "publish")["allowed"] is True  # account 分桶

def test_peek_does_not_consume():
    g = RateGuard("2/minute")
    assert [g.peek("a", "fetch") for _ in range(5)] == [True]*5
    assert g.allow("a", "fetch")["remaining"] == 1

def test_bad_spec_and_cost_rejected():
    for spec in ("0/minute", "10/fortnight", "bogus"):
        try: RateGuard(spec); assert False, spec
        except ValueError: pass
    g = RateGuard("3/minute")
    for cost in (0, -1, 4, True, 1.5):
        try: g.allow("a", "b", cost=cost); assert False, cost
        except ValueError: pass
    assert g.allow("a", "b", cost=2)["remaining"] == 1  # 坏 cost 没扣配额

def test_empty_identifier_rejected():
    g = RateGuard("3/minute")
    for acc, act in (("", "publish"), ("xhs", "  ")):
        try: g.allow(acc, act); assert False
        except ValueError: pass

if __name__ == "__main__":
    test_basic_and_isolation(); test_peek_does_not_consume()
    test_bad_spec_and_cost_rejected(); test_empty_identifier_rejected()
    print("4/4 passed")
