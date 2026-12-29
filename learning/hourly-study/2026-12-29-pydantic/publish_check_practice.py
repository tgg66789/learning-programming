"""Pydantic v2 practice: validate a video publish ticket before posting.

Lessons encoded:
- BaseModel + Field constraints reject missing/extra/out-of-range in ONE
  ValidationError listing every problem (fix all at once, not one by one).
- model_validator(mode='after') does cross-field rules a single field
  cannot: Xiaohongshu posts must not carry rebate/exchange links.
- Lax mode coerces "67" -> 67 (handy for JSON, dangerous for money/counts
  where a string means upstream data is broken); strict=True rejects it.
- extra='forbid' catches typo'd keys instead of silently dropping them.
"""
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator


class Platform(str, Enum):
    xiaohongshu = "xiaohongshu"
    telegram = "telegram"
    tiktok = "tiktok"


class PublishTicket(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=4, max_length=60)
    platform: Platform
    duration_s: int = Field(gt=0, le=600)
    topics: list[str] = Field(min_length=1, max_length=5)
    caption: str = Field(default="", max_length=1000)
    ai_labelled: bool = True

    @field_validator("topics")
    @classmethod
    def topics_unique_no_hash(cls, v: list[str]) -> list[str]:
        cleaned = [t.lstrip("#").strip() for t in v]
        if any(not t for t in cleaned):
            raise ValueError("empty topic")
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("duplicate topics")
        return cleaned

    @model_validator(mode="after")
    def platform_red_lines(self) -> "PublishTicket":
        text = (self.title + " " + self.caption).lower()
        if self.platform is Platform.xiaohongshu and any(
            k in text for k in ("weex", "gate.io", "返佣", "注册链接")
        ):
            raise ValueError("xiaohongshu ticket must not contain rebate/exchange links")
        if not self.ai_labelled:
            raise ValueError("ai_labelled must be True before publishing")
        return self


class StrictTicket(PublishTicket):
    model_config = ConfigDict(extra="forbid", strict=True)


def expect_error(fn, needle: str) -> list:
    try:
        fn()
    except ValidationError as e:
        assert needle in str(e), f"{needle!r} not in {e}"
        return e.errors()
    raise AssertionError(f"expected ValidationError containing {needle!r}")


def main() -> None:
    # 1. Valid ticket: lax coercion "67"->67, topics cleaned, JSON dump.
    ok = PublishTicket(title="仓位怎么算？先算这3个数", platform="xiaohongshu",
                       duration_s="67", topics=["#交易学习", "风险管理"],
                       caption="开仓前先算保证金、止损距离、最大亏损。")
    assert ok.duration_s == 67 and ok.topics == ["交易学习", "风险管理"]
    assert '"duration_s":67' in ok.model_dump_json()
    print("test1 valid+coerce+clean OK")

    # 2. One error object lists ALL problems: missing title, bad duration,
    #    too many topics, typo'd extra key.
    errs = expect_error(lambda: PublishTicket(
        platform="telegram", duration_s=0,
        topics=["a", "b", "c", "d", "e", "f"], titel="typo key"), "titel")
    fields = {e["loc"][0] for e in errs}
    assert {"title", "duration_s", "topics", "titel"} <= fields, fields
    print(f"test2 aggregated errors OK ({len(errs)} errors at once)")

    # 3. Cross-field red line: same caption passes on Telegram, fails on XHS;
    #    unlabelled AI content fails everywhere.
    PublishTicket(title="频道更新说明", platform="telegram", duration_s=30,
                  topics=["公告"], caption="WEEX 注册链接见置顶")
    expect_error(lambda: PublishTicket(
        title="频道更新说明", platform="xiaohongshu", duration_s=30,
        topics=["公告"], caption="WEEX 注册链接见置顶"), "must not contain")
    expect_error(lambda: PublishTicket(
        title="正常标题啊", platform="tiktok", duration_s=30,
        topics=["公告"], ai_labelled=False), "ai_labelled")
    print("test3 cross-field red lines OK")

    # 4. Strict trap: strict=True rejects the string duration lax accepted.
    expect_error(lambda: StrictTicket(
        title="仓位怎么算？先算这3个数", platform="telegram",
        duration_s="67", topics=["风险管理"]), "duration_s")
    print("test4 strict vs lax OK")

    print("ALL 4 TESTS PASSED")


if __name__ == "__main__":
    main()
