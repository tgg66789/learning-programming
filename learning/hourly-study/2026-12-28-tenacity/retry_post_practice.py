"""jd/tenacity practice: safe retry policy for publishing/upload calls.

Lessons encoded:
- Bare @retry retries forever with no wait -> always set stop + wait.
- Only retry transient failures (429 / 5xx / timeout); a 4xx client
  error (bad params, auth, violation) will fail identically, so fail fast.
- wait_exception honours a server Retry-After hint (429 case).
- reraise=True surfaces the real exception, not a wrapped RetryError.
- Idempotency: retrying a publish POST can double-post if the first
  attempt actually landed. Pass a dedup key / check-then-post; the
  fake server below dedupes on `dedup_key`.
"""
from tenacity import (
    retry, retry_if_exception, stop_after_attempt, wait_exponential,
    wait_exception,
)


class ApiError(Exception):
    def __init__(self, status, retry_after=None):
        super().__init__(f"HTTP {status}")
        self.status = status
        self.retry_after = retry_after


def is_transient(exc):
    return isinstance(exc, (TimeoutError, ConnectionError)) or (
        isinstance(exc, ApiError) and (exc.status == 429 or exc.status >= 500)
    )


def wait_from_retry_after(exc):
    # Tiny waits in tests; production would return the real header value.
    if isinstance(exc, ApiError) and exc.retry_after is not None:
        return min(exc.retry_after, 0.05)
    return 0.01


def make_publisher(server):
    attempts = {"n": 0}

    @retry(
        retry=retry_if_exception(is_transient),
        stop=stop_after_attempt(4),
        wait=wait_exception(wait_from_retry_after)
        + wait_exponential(multiplier=0.01, min=0.01, max=0.05),
        reraise=True,
    )
    def publish(text, dedup_key):
        attempts["n"] += 1
        return server(text, dedup_key)

    publish.attempts = attempts
    return publish


def run_tests():
    # 1) Transient 503,503 then success: retried, result returned.
    calls = []
    def flaky(text, key):
        calls.append(key)
        if len(calls) < 3:
            raise ApiError(503)
        return {"id": 1, "text": text}
    pub = make_publisher(flaky)
    assert pub("hello", "k1")["id"] == 1 and pub.attempts["n"] == 3

    # 2) Client error 400: NOT retried, real exception re-raised.
    pub2 = make_publisher(lambda t, k: (_ for _ in ()).throw(ApiError(400)))
    try:
        pub2("bad", "k2"); assert False, "should raise"
    except ApiError as e:
        assert e.status == 400 and pub2.attempts["n"] == 1

    # 3) 429 with Retry-After then success; dedup key prevents double-post
    #    when the first attempt landed but the response was lost (timeout).
    posted = {}
    state = {"n": 0}
    def lossy(text, key):
        state["n"] += 1
        if key not in posted:
            posted[key] = {"id": 7, "text": text}
        if state["n"] == 1:
            raise ApiError(429, retry_after=30)
        if state["n"] == 2:
            raise TimeoutError("response lost")
        return posted[key]
    pub3 = make_publisher(lossy)
    assert pub3("post", "k3")["id"] == 7
    assert len(posted) == 1 and pub3.attempts["n"] == 3

    # 4) Persistent 500: stops after 4 attempts, reraise (not RetryError).
    pub4 = make_publisher(lambda t, k: (_ for _ in ()).throw(ApiError(500)))
    try:
        pub4("x", "k4"); assert False, "should raise"
    except ApiError as e:
        assert e.status == 500 and pub4.attempts["n"] == 4

    print("4/4 tests passed")


if __name__ == "__main__":
    run_tests()
