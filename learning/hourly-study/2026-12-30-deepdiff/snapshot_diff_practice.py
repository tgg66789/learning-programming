"""DeepDiff practice: snapshot change detection with guardrails.

Use case: compare two JSON snapshots (market tickers / hotspot lists /
account stats) and report only real changes -- not fetch timestamps,
list reordering, or sub-tolerance float jitter. But never hide count
changes or type changes (str price from one API vs float from another).
"""
from deepdiff import DeepDiff

VOLATILE = [r"root(\['[^']+'\])*\['(ts|fetched_at|request_id)'\]"]


def _key_rows(value):
    """List-of-dicts -> dict keyed by id/symbol.

    Without this, ignore_order+math_epsilon fails to match reordered rows
    whose prices jittered within epsilon, and reports whole rows swapped.
    """
    if isinstance(value, dict):
        return {k: _key_rows(v) for k, v in value.items()}
    if isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
        for key in ("id", "symbol"):
            if all(key in v for v in value) and len({v[key] for v in value}) == len(value):
                return {v[key]: _key_rows(v) for v in value}
    return value


def snapshot_changes(old: dict, new: dict, price_epsilon: float = 0.5) -> dict:
    if not isinstance(old, dict) or not isinstance(new, dict):
        raise TypeError("snapshots must be dicts")
    diff = DeepDiff(
        _key_rows(old), _key_rows(new),
        ignore_order=True,          # tag/list reorder is not a change
        report_repetition=True,     # ...but [1,1,2]->[1,2,2] IS a change
        exclude_regex_paths=VOLATILE,
        math_epsilon=price_epsilon, # absolute float tolerance
    )
    return {
        "added": sorted(diff.get("dictionary_item_added", [])),
        "removed": sorted(diff.get("dictionary_item_removed", [])),
        "changed": sorted(diff.get("values_changed", {}).keys()),
        "type_changed": sorted(diff.get("type_changes", {}).keys()),
        "repetition": sorted(diff.get("repetition_change", {}).keys()),
        "has_change": bool(diff),
    }


def test_real_changes_only():
    old = {"BTC": {"last": 87000.0}, "ETH": {"last": 3000.0},
           "tags": ["合约", "科普"], "ts": 1}
    new = {"BTC": {"last": 87400.0}, "SOL": {"last": 130.0},
           "tags": ["科普", "合约"], "ts": 2}
    r = snapshot_changes(old, new)
    assert r["added"] == ["root['SOL']"], r
    assert r["removed"] == ["root['ETH']"], r
    assert r["changed"] == ["root['BTC']['last']"], r  # ts/tags reorder silent
    assert r["has_change"]


def test_float_jitter_tolerance():
    # within epsilon: no change; beyond: change. significant_digits would
    # NOT do this for large prices (87000.0 vs 87000.4 still differs).
    assert not snapshot_changes({"p": 87000.0}, {"p": 87000.4})["has_change"]
    assert snapshot_changes({"p": 87000.0}, {"p": 87002.0})["has_change"]


def test_repetition_not_hidden():
    # Plain ignore_order returns {} here -- count change silently lost.
    assert DeepDiff([1, 1, 2], [1, 2, 2], ignore_order=True) == {}
    r = snapshot_changes({"ids": [1, 1, 2]}, {"ids": [1, 2, 2]})
    assert r["has_change"] and r["repetition"], r


def test_type_change_flagged():
    # One API returns "87000.0" (str), another 87000.0 (float): flag it,
    # don't call it equal and don't call it a price move.
    r = snapshot_changes({"p": "87000.0"}, {"p": 87000.0})
    assert r["type_changed"] == ["root['p']"] and not r["changed"], r
    try:
        snapshot_changes([1], {"a": 1})
        raise AssertionError("non-dict snapshot not rejected")
    except TypeError:
        pass


if __name__ == "__main__":
    test_real_changes_only()
    test_float_jitter_tolerance()
    test_repetition_not_hidden()
    test_type_change_flagged()
    # reordered rows + within-epsilon jitter: no change (keyed by id first)
    a = {"rows": [{"id": "BTC", "last": 87000.0}, {"id": "ETH", "last": 3000.0}]}
    b = {"rows": [{"id": "ETH", "last": 3000.2}, {"id": "BTC", "last": 87000.4}]}
    assert not snapshot_changes(a, b)["has_change"]
    print("4/4 passed")
