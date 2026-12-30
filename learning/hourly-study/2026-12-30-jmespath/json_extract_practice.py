"""JMESPath practice: extract fields from exchange/hotspot JSON safely.

Learned from https://github.com/jmespath/jmespath.py (pip jmespath 1.1.0).
JMESPath is a declarative query language for JSON: one expression instead
of nested loops. The danger is silent data loss, so every extraction here
is paired with a guard.
"""
import jmespath

# Simulated exchange ticker payload (SOL row is missing `last` on purpose).
PAYLOAD = {
    "data": [
        {"symbol": "BTC/USDT", "last": 97000, "volume": 12.5},
        {"symbol": "ETH/USDT", "last": 3400, "volume": 88.0},
        {"symbol": "SOL/USDT", "volume": 5.0},
    ]
}

# Compile once, reuse per poll (like re.compile) instead of re-parsing.
ROWS = jmespath.compile("data[].{symbol: symbol, last: last, volume: volume}")
TOP_VOLUME = jmespath.compile("sort_by(data, &volume)[-1].symbol")


def extract_rows(payload):
    """Return rows, but refuse to silently publish a row with no price."""
    rows = ROWS.search(payload)
    if rows is None:
        raise ValueError("payload has no data[] list")
    bad = [r["symbol"] for r in rows if r["last"] is None]
    if bad:
        raise ValueError(f"missing last price for: {bad}")
    return rows


def test_filter_and_sort():
    # Numbers in expressions are backtick literals: `5000`, not '5000'.
    assert jmespath.search("data[?last>`5000`].symbol", PAYLOAD) == ["BTC/USDT"]
    assert TOP_VOLUME.search(PAYLOAD) == "ETH/USDT"
    assert jmespath.search("length(data[?last])", PAYLOAD) == 2


def test_projection_drops_none_but_hash_keeps_it():
    # PITFALL (verified): list projection silently drops missing values,
    # so len() shrinks with no error -- counts no longer match symbols.
    assert jmespath.search("data[].last", PAYLOAD) == [97000, 3400]
    # Multi-select hash keeps the row with None, which a guard can catch.
    rows = ROWS.search(PAYLOAD)
    assert rows[2] == {"symbol": "SOL/USDT", "last": None, "volume": 5.0}


def test_missing_path_is_none_not_error():
    # PITFALL: a typo'd field returns None / [] instead of raising.
    assert jmespath.search("data[0].nope.deeper", PAYLOAD) is None
    assert jmespath.search("data[*].missing", PAYLOAD) == []
    # So extraction must validate, not trust "no exception == good data".
    try:
        extract_rows(PAYLOAD)
    except ValueError as exc:
        assert "SOL/USDT" in str(exc)
    else:
        raise AssertionError("missing price was not rejected")
    good = {"data": [{"symbol": "BTC/USDT", "last": 97000, "volume": 1.0}]}
    assert extract_rows(good)[0]["last"] == 97000


def test_string_literal_comparison_raises():
    # '5000' is a string; comparing int > str raises TypeError (verified).
    try:
        jmespath.search("data[?last>'5000']", PAYLOAD)
    except TypeError:
        pass
    else:
        raise AssertionError("string/number comparison should raise")


if __name__ == "__main__":
    test_filter_and_sort()
    test_projection_drops_none_but_hash_keeps_it()
    test_missing_path_is_none_not_error()
    test_string_literal_comparison_raises()
    print("4/4 tests passed")
