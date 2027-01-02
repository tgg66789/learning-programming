# -*- coding: utf-8 -*-
"""jieba 热点标题关键词护栏版练习（2027-01-02 小时学习）。

实测坑（jieba 0.42.1）：
- 默认词典把 比特币 切成 比特/币、以太坊 切成 以太/坊，TF-IDF 关键词跟着污染。
- jieba.add_word 改的是全局分词器，污染同进程所有调用；要用独立 Tokenizer。
- jieba.analyse.extract_tags 走全局分词器，独立 Tokenizer 的自定义词不生效，
  必须把 TFIDF 实例的 tokenizer 换成自己的。
- 空格/标点也是 token（lcut("   ") 返回三个空格），关键词前必须过滤。
- cut_all 全模式出重叠词（中国/中国科学院/科学院），只适合召回不适合计数。
"""
import logging
import re

import jieba
import jieba.analyse as analyse

jieba.setLogLevel(logging.ERROR)

DOMAIN_WORDS = ["比特币", "以太坊", "资金费率", "标记价格", "爆仓", "强平",
                "止损", "返佣", "仓位管理", "合约"]
STOPWORDS = {"的", "了", "和", "是", "怎么", "哪个", "先学", "做", "在", "有"}
_TICKER = re.compile(r"^[A-Z]{2,10}$")


def make_tokenizer():
    tok = jieba.Tokenizer()
    for w in DOMAIN_WORDS:
        tok.add_word(w, freq=100000)
    return tok


def clean_tokens(text, tok):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("标题为空或非字符串，拒绝提取关键词")
    out = []
    for w in tok.lcut(text):
        w = w.strip()
        if not w or w in STOPWORDS:
            continue
        if len(w) < 2 and not _TICKER.match(w):
            continue
        if not re.search(r"[\u4e00-\u9fffA-Za-z0-9]", w):
            continue
        out.append(w.upper() if _TICKER.match(w) else w)
    if not out:
        raise ValueError("过滤后无可用词，拒绝编造关键词")
    return out


def hotspot_keywords(text, top_k=5):
    tok = make_tokenizer()
    clean_tokens(text, tok)  # 先护栏校验，再提取
    extractor = analyse.TFIDF()
    extractor.tokenizer = tok  # 关键：否则 extract_tags 用全局词典，领域词被拆
    kws = extractor.extract_tags(text, topK=top_k)
    kws = [k for k in kws if k not in STOPWORDS and len(k) >= 2]
    if not kws:
        raise ValueError("无关键词产出")
    return kws


def test_domain_words_not_split():
    tok = make_tokenizer()
    assert tok.lcut("比特币合约爆仓风险")[:2] == ["比特币", "合约"]
    assert "以太坊" in tok.lcut("以太坊资金费率")
    # 独立 Tokenizer 不污染全局
    assert jieba.lcut("比特币合约")[0] == "比特"


def test_keywords_clean():
    kws = hotspot_keywords("比特币合约爆仓风险，比特币价格大跌导致合约爆仓，新手先学止损和仓位管理")
    assert "比特币" in kws and "比特" not in kws, kws
    assert "爆仓" in kws, kws


def test_ticker_and_punct_filter():
    tok = make_tokenizer()
    toks = clean_tokens("BTC/USDT 合约 10x 爆仓！", tok)
    assert "BTC" in toks and "USDT" in toks and "/" not in toks and "！" not in toks, toks


def test_empty_rejected():
    for bad in ["", "   ", "！！！", None]:
        try:
            hotspot_keywords(bad)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝: {bad!r}")


if __name__ == "__main__":
    test_domain_words_not_split()
    test_keywords_clean()
    test_ticker_and_punct_filter()
    test_empty_rejected()
    print("4/4 passed")
    print(hotspot_keywords("比特币合约爆仓风险，比特币价格大跌导致合约爆仓，新手先学止损和仓位管理"))
