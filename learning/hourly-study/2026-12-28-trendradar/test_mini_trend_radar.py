"""Tests for mini_trend_radar. Run: python3 test_mini_trend_radar.py"""
from mini_trend_radar import parse_rules, match_group, score, digest

RULES = parse_rules("""
[GLOBAL_FILTER]
震惊
广告

[WORD_GROUPS]
比特币
BTC
+合约
!爆仓带单
@2

/(?<![a-z])ai(?![a-z])/ => AI 相关
人工智能

外贸
关税
""")

passed = 0
def check(name, cond):
    global passed
    assert cond, f"FAIL {name}"
    passed += 1
    print(f"ok {name}")

# 1 normal OR + required AND
check("normal+required hit", match_group("比特币合约资金费率怎么算", RULES) is not None)
check("missing required -> no", match_group("比特币现货入门", RULES) is None)
# 2 global filter highest priority
check("global filter wins", match_group("震惊！比特币合约暴涨", RULES) is None)
# 3 ! filter is effectively global (upstream flat-list behaviour)
check("!filter blocks own group", match_group("比特币合约爆仓带单群", RULES) is None)
check("!filter leaks to other group", match_group("外贸关税爆仓带单", RULES) is None)
# 4 regex word boundary: ai != training
check("regex ai hit", match_group("AI 工具更新", RULES)["display"] == "AI 相关 / 人工智能")
check("regex ai no training", match_group("Resistance training tips", RULES) is None)
# 5 weighted score: rank dominates, weights must sum to 1
check("rank1 > rank40", score(1, 1, 0.5) > score(40, 1, 0.5))
try:
    score(1, 1, 0.5, weights=(0.6, 0.3, 0.3)); check("bad weights rejected", False)
except ValueError:
    check("bad weights rejected", True)
# 6 digest: @2 cap + incremental dedup + sorting
items = [
    {"title": f"比特币合约第{i}课", "platform": "bilibili", "rank": i,
     "appearances": 3, "hotness": 0.5} for i in (1, 2, 3)
] + [{"title": "外贸关税新规解读", "platform": "头条", "rank": 5,
      "appearances": 8, "hotness": 0.9}]
out, seen = digest(items, RULES, mode="incremental")
check("@2 cap applied", sum(1 for o in out if "比特币" in o["title"]) == 2)
check("sorted by score desc", [o["score"] for o in out] ==
      sorted((o["score"] for o in out), reverse=True))
out2, _ = digest(items, RULES, mode="incremental", seen=seen)
check("incremental: nothing new second run", out2 == [])
out3, _ = digest(items, RULES, mode="current", seen=seen)
check("current mode repeats on-chart items", len(out3) == 3)

print(f"\n{passed} tests passed")
