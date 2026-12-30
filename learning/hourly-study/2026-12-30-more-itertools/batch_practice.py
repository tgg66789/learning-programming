"""more-itertools 11.2.1 练习: 客户名单分批发送 / 去重 / 滑窗均线
运行: pip install more-itertools && python batch_practice.py
"""
from more_itertools import chunked, constrained_batches, unique_everseen, windowed


def test_chunked_and_strict():
    leads = list(range(7))
    assert list(chunked(leads, 3)) == [[0, 1, 2], [3, 4, 5], [6]]
    # strict=True: 不能整除就大声报错,适合"每批必须满员"的场景(如凑满一箱)
    try:
        list(chunked(leads, 3, strict=True))
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    print("PASS chunked 分批 + strict 整除校验")


def test_unique_everseen_key():
    emails = ["A@x.com", "a@x.com", "b@x.com", "B@x.com"]
    # key 归一后去重,保留首次出现的原样,顺序不变——客户名单去重不用 set 打乱顺序
    assert list(unique_everseen(emails, key=str.lower)) == ["A@x.com", "b@x.com"]
    print("PASS unique_everseen 按 key 去重保序")


def test_constrained_batches_by_size():
    msgs = ["aaaa", "bb", "cccccc", "d"]
    # 按总长度上限分批(API 请求体/消息条数+长度双限时用),返回 tuple
    batches = list(constrained_batches(msgs, max_size=7, get_len=len))
    assert batches == [("aaaa", "bb"), ("cccccc", "d")], batches
    assert all(sum(map(len, b)) <= 7 for b in batches)
    print("PASS constrained_batches 按大小上限分批")


def test_windowed_pads_none():
    closes = [10.0, 11.0, 12.0, 13.0]
    ma3 = [sum(w) / 3 for w in windowed(closes, 3)]
    assert ma3 == [11.0, 12.0]
    # 坑: 数据比窗口短时默认用 None 填充,不是空——均线代码直接 sum 会 TypeError,
    # 要么先查长度,要么显式处理 None;别把填充值当真实数据
    assert list(windowed([1, 2], 3)) == [(1, 2, None)]
    print("PASS windowed 滑窗 + 短数据 None 填充坑")


if __name__ == "__main__":
    test_chunked_and_strict()
    test_unique_everseen_key()
    test_constrained_batches_by_size()
    test_windowed_pads_none()
    print("4/4 PASS")
