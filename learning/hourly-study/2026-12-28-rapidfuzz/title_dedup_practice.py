"""RapidFuzz practice: dedupe near-duplicate hotspot/video titles.
Use case: TrendRadar/feedparser collect same story from many platforms;
exact dedup misses punctuation/case/word-order variants.
"""
from rapidfuzz import fuzz, process, utils
from rapidfuzz.distance import Levenshtein

def dedupe_titles(titles, threshold=88):
    kept=[]
    for t in titles:
        # WRatio handles partial/token; default_process normalizes case/punct
        hit = process.extractOne(t, kept, scorer=fuzz.WRatio,
                                 processor=utils.default_process,
                                 score_cutoff=threshold) if kept else None
        if hit is None:
            kept.append(t)
    return kept

def test_ratio_and_processor():
    assert fuzz.ratio("this is a test","this is a test!") > 96
    assert fuzz.WRatio("BTC funding rate","btc funding rate!") < 100  # raw differs
    assert fuzz.WRatio("BTC funding rate","btc funding rate!", processor=utils.default_process)==100.0
    print("ok ratio+processor")

def test_token_sort_word_order():
    a="比特币合约资金费率怎么算"; b="资金费率怎么算 比特币合约"
    # token_sort helps English word order; Chinese without spaces: check partial
    assert fuzz.token_sort_ratio("funding rate btc","btc funding rate")==100.0
    print("ok token_sort", fuzz.WRatio(a,b))

def test_dedupe_hotspots():
    titles=["比特币突破新高，合约资金费率飙升","比特币突破新高 合约资金费率飙升!",
            "外贸关税新规出台 出口企业注意","以太坊升级完成 质押提款开启",
            "外贸关税新规出台，出口企业注意。"]
    kept=dedupe_titles(titles)
    assert len(kept)==3, kept
    print("ok dedupe", kept)

def test_levenshtein_and_cutoff():
    assert Levenshtein.distance("kitten","sitting")==3
    # score_cutoff returns None below threshold instead of weak match
    assert process.extractOne("完全无关标题",["比特币行情"],scorer=fuzz.WRatio,score_cutoff=90) is None
    print("ok levenshtein+cutoff")

if __name__=="__main__":
    test_ratio_and_processor(); test_token_sort_word_order()
    test_dedupe_hotspots(); test_levenshtein_and_cutoff()
    print("4/4 passed")
