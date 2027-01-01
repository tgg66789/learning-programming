"""attrs 护栏练习:内部记录类(报价/台账)防四类静默坏数据。

实测坑(attrs 26.2.0):
1. 现代 @define 默认 on_setattr=[convert, validate],赋值也校验;
   经典 @attr.s 不校验,赋值可绕过 validator。只用 @define。
2. 可变默认 xs=[] 不报错且所有实例共享同一 list;必须 field(factory=list)。
3. converter=Decimal 对 float 给出二进制展开垃圾
   (Decimal(0.1)=0.1000000000000000055...),金额只收 str/int/Decimal。
4. validators.instance_of(int) 放行 bool(True 是 int 子类),
   数量字段要显式拒 bool。
5. field(repr=False) 只藏 repr,asdict 仍含该字段——密钥进台账前
   必须走 safe_dict 排除,不能直接 asdict 落盘。
"""
from decimal import Decimal, InvalidOperation

from attrs import asdict, define, evolve, field, validators


def _to_decimal(value):
    if isinstance(value, bool) or isinstance(value, float):
        raise TypeError("amount must be str/int/Decimal, not float/bool")
    try:
        return Decimal(value)
    except (InvalidOperation, ValueError, TypeError) as e:
        raise ValueError(f"bad amount: {value!r}") from e


def _qty_validator(inst, attr, value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("qty must be int (bool rejected)")
    if value <= 0:
        raise ValueError("qty must be > 0")


@define(frozen=True)
class QuoteLine:
    sku: str = field(validator=validators.min_len(1))
    qty: int = field(validator=_qty_validator)
    unit_price: Decimal = field(
        converter=_to_decimal, validator=validators.gt(Decimal(0))
    )
    tags: list = field(factory=list)
    _api_token: str = field(default="", repr=False)

    @property
    def total(self) -> Decimal:
        return self.unit_price * self.qty

    def safe_dict(self) -> dict:
        d = asdict(self)
        d.pop("_api_token", None)
        d["unit_price"] = str(d["unit_price"])
        d["total"] = str(self.total)
        return d


def expect_raises(fn, kinds=(TypeError, ValueError)):
    try:
        fn()
    except kinds:
        return
    raise AssertionError("expected raise, got success")


def test_amount_guard():
    q = QuoteLine("SKU-1", 3, "12.50")
    assert q.total == Decimal("37.50")
    expect_raises(lambda: QuoteLine("SKU-1", 1, 0.1))        # float 拒
    expect_raises(lambda: QuoteLine("SKU-1", 1, "abc"))      # 坏字符串
    expect_raises(lambda: QuoteLine("SKU-1", 1, "-5"))       # 负价
    expect_raises(lambda: QuoteLine("SKU-1", True, "1"))     # bool qty
    expect_raises(lambda: QuoteLine("", 1, "1"))             # 空 sku


def test_factory_not_shared():
    a, b = QuoteLine("A", 1, "1"), QuoteLine("B", 1, "1")
    a.tags.append("vip")
    assert b.tags == [], "factory=list must not share"
    # 对照:可变默认 [] 在 attrs 里不报错且共享(实测),故禁用写法
    @define
    class Bad:
        xs: list = []
    x, y = Bad(), Bad()
    x.xs.append(1)
    assert y.xs == [1], "mutable default is shared - documented pitfall"


def test_frozen_and_evolve():
    q = QuoteLine("SKU-2", 2, "10")
    expect_raises(lambda: setattr(q, "qty", 5), kinds=(Exception,))
    q2 = evolve(q, qty=5)                      # evolve 走 __init__ 校验
    assert q2.total == Decimal("50") and q.qty == 2
    expect_raises(lambda: evolve(q, qty=0))    # evolve 不能绕校验
    expect_raises(lambda: evolve(q, unit_price=1.5))  # converter 同样护栏


def test_safe_dict_no_secret():
    # 下划线字段的 __init__ 参数名去下划线:api_token=,不是 _api_token=
    q = QuoteLine("SKU-3", 1, "9.99", api_token="s3cr3t")
    assert "s3cr3t" not in repr(q)
    assert asdict(q)["_api_token"] == "s3cr3t"  # asdict 会泄,故不用它落盘
    d = q.safe_dict()
    assert "_api_token" not in d and "s3cr3t" not in str(d)
    assert d["unit_price"] == "9.99" and d["total"] == "9.99"
    # slots:define 默认 slots,不能塞未声明属性
    expect_raises(lambda: setattr(q, "extra", 1), kinds=(Exception,))


if __name__ == "__main__":
    test_amount_guard()
    test_factory_not_shared()
    test_frozen_and_evolve()
    test_safe_dict_no_secret()
    print("attrs record guard practice: 4/4 passed")
