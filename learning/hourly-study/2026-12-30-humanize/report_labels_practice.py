"""humanize 练习：汇报数字人话化，但钱和精确数不许被约掉。

实测坑（humanize 4.17.0）：
- intword 会约数：1,249,999 和 1,250,000 都变 "1.2 million"，只能给播放量这类概览数，
  金额/台账必须 intcomma 精确显示。
- naturalsize 默认十进制 kB/GB（硬盘口径），binary=True 才是 KiB/MiB（内存口径），
  同一个 10^9 字节两种写法差一截，必须显式选。
- naturaltime 传 int 是"多少秒前"，不是时间戳；aware/naive 混传不报错、结果悄悄错。
- i18n.activate 是全局状态，多线程/多语言汇报要成对 deactivate 恢复。
"""
import datetime as dt
from contextlib import contextmanager
from decimal import Decimal

import humanize


def money_label(amount: Decimal, currency: str = "USD") -> str:
    """金额：精确千分位，拒绝 float（先 Decimal 算清再显示）。"""
    if isinstance(amount, float):
        raise TypeError("金额不许 float，先转 Decimal")
    return f"{currency} {humanize.intcomma(amount)}"


def views_label(n: int) -> dict:
    """播放量概览可以约数，但把精确数一并带上，汇报时能对账。"""
    if n < 0:
        raise ValueError("播放量不能为负")
    return {"short": humanize.intword(n), "exact": humanize.intcomma(n)}


def size_label(nbytes: int, *, binary: bool) -> str:
    """文件大小必须显式声明口径：binary=True 内存/文件系统，False 硬盘厂商口径。"""
    if nbytes < 0:
        raise ValueError("字节数不能为负")
    return humanize.naturalsize(nbytes, binary=binary)


def ago_label(when: dt.datetime, now: dt.datetime) -> str:
    """相对时间：两边时区口径必须一致，混传直接拒绝（库本身不报错）。"""
    if (when.tzinfo is None) != (now.tzinfo is None):
        raise ValueError("aware/naive 混传，结果会悄悄错，先统一时区")
    return humanize.naturaltime(when, when=now)


@contextmanager
def locale(lang: str):
    """i18n 是全局开关，用完必须恢复，避免污染后面的英文汇报。"""
    humanize.i18n.activate(lang)
    try:
        yield
    finally:
        humanize.i18n.deactivate()


def _test_money_exact():
    assert money_label(Decimal("1249999.50")) == "USD 1,249,999.50"
    try:
        money_label(1.5)  # type: ignore[arg-type]
        raise AssertionError("float 应被拒绝")
    except TypeError:
        pass


def _test_views_keeps_exact():
    v = views_label(1_249_999)
    assert v == {"short": "1.2 million", "exact": "1,249,999"}, v


def _test_size_binary_explicit():
    assert size_label(1024, binary=True) == "1.0 KiB"
    assert size_label(1024, binary=False) == "1.0 kB"
    assert size_label(10**9, binary=True) == "953.7 MiB"


def _test_ago_and_locale_restore():
    now = dt.datetime(2026, 12, 30, 22, 19)
    assert ago_label(now - dt.timedelta(minutes=3), now) == "3 minutes ago"
    try:
        ago_label(now.replace(tzinfo=dt.timezone.utc), now)
        raise AssertionError("混传应被拒绝")
    except ValueError:
        pass
    with locale("zh_CN"):
        assert ago_label(now - dt.timedelta(minutes=3), now) == "3分之前"
    # 恢复后回到英文，证明全局状态没被污染
    assert ago_label(now - dt.timedelta(minutes=3), now) == "3 minutes ago"


if __name__ == "__main__":
    for t in (_test_money_exact, _test_views_keeps_exact,
              _test_size_binary_explicit, _test_ago_and_locale_restore):
        t()
        print("ok", t.__name__)
    print("4/4 passed")
