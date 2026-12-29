"""httpx practice: safe fetching for hotspot/market data (offline, MockTransport)."""
import httpx

def make_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler),
                        timeout=httpx.Timeout(5.0, connect=2.0),
                        headers={"User-Agent": "pp-study/1.0"})

def fetch_json(client, url):
    r = client.get(url)
    r.raise_for_status()  # 4xx/5xx raise, never silently parse error page as data
    return r.json()

def test_ok_and_headers():
    seen = {}
    def h(req):
        seen["ua"] = req.headers.get("user-agent"); seen["url"] = str(req.url)
        return httpx.Response(200, json={"price": 48555.1})
    with make_client(h) as c:
        assert fetch_json(c, "https://example.com/ticker?symbol=BTC") == {"price": 48555.1}
    assert seen["ua"] == "pp-study/1.0" and "symbol=BTC" in seen["url"]

def test_status_raises():
    with make_client(lambda r: httpx.Response(429, json={"err": "rate"})) as c:
        try:
            fetch_json(c, "https://example.com/x"); assert False
        except httpx.HTTPStatusError as e:
            assert e.response.status_code == 429  # caller + tenacity decides retry

def test_defaults_are_traps():
    # httpx default timeout is 5s (requests has none) - good; but follow_redirects=False
    with make_client(lambda r: httpx.Response(302, headers={"location": "https://example.com/y"})) as c:
        r = c.get("https://example.com/x")
        assert r.status_code == 302 and not r.is_success  # must opt in: follow_redirects=True
    assert httpx.Timeout(5.0).connect == 5.0

def test_timeout_exception_type():
    def h(req): raise httpx.ConnectTimeout("slow", request=req)
    with make_client(h) as c:
        try:
            c.get("https://example.com/x"); assert False
        except httpx.TimeoutException:
            pass  # retryable class, distinct from HTTPStatusError

if __name__ == "__main__":
    for t in [test_ok_and_headers, test_status_raises, test_defaults_are_traps, test_timeout_exception_type]:
        t(); print("PASS", t.__name__)
    print("4/4 passed")
