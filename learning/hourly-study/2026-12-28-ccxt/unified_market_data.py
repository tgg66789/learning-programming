"""CCXT unified-API study practice (2026-12-28, hourly GitHub study).

What this proves, offline (no API keys, no orders, no network):
1. Why CCXT exists: two exchanges return different raw ticker shapes;
   normalize both into one unified dict {symbol,last,bid,ask,spread_bps}.
2. Funding-rate annualization for education content:
   annualized = rate * (24 / interval_hours) * 365.
3. Leaky-bucket rate limiting (CCXT default): requests queue and are
   released at a steady interval instead of bursting.
4. If ccxt is installed: gate/weex both exist, has[] capability flags,
   and precision is a tick size (1e-6), not "6 decimal places" --
   amount_to_precision truncates, price_to_precision rounds.

Live check attempted 2026-12-28: gate/weex fetch_ticker raised
NetworkError from this VM (exchange egress blocked), so live prices
are NOT claimed here. Re-run the live snippet in NOTES.md where
exchange APIs are reachable.
"""

def normalize_ticker(exchange: str, raw: dict) -> dict:
    """Map exchange-specific raw ticker -> CCXT-style unified ticker."""
    if exchange == "gate":  # Gate spot: currency_pair BTC_USDT, last/highest_bid/lowest_ask
        symbol = raw["currency_pair"].replace("_", "/")
        last, bid, ask = float(raw["last"]), float(raw["highest_bid"]), float(raw["lowest_ask"])
    elif exchange == "weex":  # WEEX spot style: symbol BTCUSDT, lastPrice/bidPrice/askPrice
        s = raw["symbol"]
        assert s.endswith("USDT"), s
        symbol = s[:-4] + "/USDT"
        last, bid, ask = float(raw["lastPrice"]), float(raw["bidPrice"]), float(raw["askPrice"])
    else:
        raise ValueError(f"unknown exchange: {exchange}")
    if not (bid <= last <= ask) or bid <= 0:
        raise ValueError(f"bad book: bid={bid} last={last} ask={ask}")
    mid = (bid + ask) / 2
    return {"symbol": symbol, "last": last, "bid": bid, "ask": ask,
            "spread_bps": round((ask - bid) / mid * 10_000, 4)}


def funding_annualized(rate: float, interval_hours: float = 8) -> float:
    """0.0001 per 8h -> 0.0001*3*365 = 10.95% APR (simple, not compounded)."""
    if interval_hours <= 0:
        raise ValueError("interval_hours must be > 0")
    return rate * (24 / interval_hours) * 365


def leaky_bucket_schedule(n_requests: int, rate_limit_ms: int, start_ms: int = 0) -> list[int]:
    """CCXT default limiter: steady release, bursts are smoothed out."""
    return [start_ms + i * rate_limit_ms for i in range(n_requests)]


def ccxt_offline_check() -> dict:
    import ccxt  # optional; raises ImportError if not installed
    out = {"version": ccxt.__version__,
           "has_gate": "gate" in ccxt.exchanges,
           "has_weex": "weex" in ccxt.exchanges}
    ex = ccxt.gate({"enableRateLimit": True})
    out["has"] = {k: ex.has.get(k) for k in
                  ["fetchTicker", "fetchOHLCV", "fetchFundingRate", "fetchOrderBook"]}
    out["rate_limit_ms"] = ex.rateLimit
    # Inject a market offline to test precision semantics without network.
    ex.set_markets([{
        "id": "BTC_USDT", "symbol": "BTC/USDT", "base": "BTC", "quote": "USDT",
        "baseId": "BTC", "quoteId": "USDT", "active": True, "type": "spot",
        "spot": True, "precision": {"amount": 1e-6, "price": 0.01},
        "limits": {"amount": {"min": 0.00001, "max": None},
                   "price": {"min": None, "max": None},
                   "cost": {"min": 1, "max": None}}, "info": {}}])
    out["amount_to_precision"] = ex.amount_to_precision("BTC/USDT", 0.123456789)
    out["price_to_precision"] = ex.price_to_precision("BTC/USDT", 123456.789)
    return out


def run_tests() -> int:
    passed = 0
    # 1. Same market, two raw shapes -> same unified symbol/spread math
    g = normalize_ticker("gate", {"currency_pair": "BTC_USDT", "last": "100000",
                                  "highest_bid": "99990", "lowest_ask": "100010"})
    w = normalize_ticker("weex", {"symbol": "BTCUSDT", "lastPrice": "100000",
                                  "bidPrice": "99990", "askPrice": "100010"})
    assert g == w and g["symbol"] == "BTC/USDT" and g["spread_bps"] == 2.0, (g, w)
    passed += 1
    # 2. Bad book is rejected, not silently normalized
    try:
        normalize_ticker("gate", {"currency_pair": "BTC_USDT", "last": "1",
                                  "highest_bid": "2", "lowest_ask": "3"})
        raise AssertionError("should have raised")
    except ValueError:
        passed += 1
    # 3. Funding annualization: 0.01% / 8h = 10.95% APR; negative stays negative
    assert abs(funding_annualized(0.0001) - 0.1095) < 1e-12
    assert funding_annualized(-0.0002, 8) < 0
    assert abs(funding_annualized(0.0001, 1) - 0.876) < 1e-12  # hourly funding x8
    passed += 1
    # 4. Leaky bucket smooths a burst of 5 at gate's 50ms rateLimit
    assert leaky_bucket_schedule(5, 50) == [0, 50, 100, 150, 200]
    passed += 1
    # 5. Real ccxt offline: gate+weex supported, capabilities, tick-size precision
    try:
        info = ccxt_offline_check()
    except ImportError:
        print("SKIP ccxt not installed (pip install ccxt)")
        return passed
    assert info["has_gate"] and info["has_weex"], info
    assert all(info["has"].values()), info
    assert info["amount_to_precision"] == "0.123456", info   # truncates down
    assert info["price_to_precision"] == "123456.79", info  # rounds to tick
    print("ccxt offline:", info)
    passed += 1
    return passed


if __name__ == "__main__":
    n = run_tests()
    print(f"PASS {n}/5 tests")
    assert n == 5
