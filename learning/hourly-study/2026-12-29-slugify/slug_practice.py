"""Safe slug filenames: slugify is a label, not a unique key."""
import hashlib
from slugify import slugify

def make_filename(title: str, date: str, taken: set[str], ext="mp4") -> str:
    slug = slugify(title, max_length=60, word_boundary=True, save_order=True)
    if not slug:
        raise ValueError("title produces empty slug; rename it")
    base = f"{date}-{slug}"
    name = f"{base}.{ext}"
    if name not in taken:
        return name
    # Collision: different titles can slugify identically -> hash suffix
    suffix = hashlib.sha1(title.encode()).hexdigest()[:6]
    return f"{base}-{suffix}.{ext}"

def test_all():
    # 1 transliteration + unicode choice
    assert slugify("Café Über") == "cafe-uber"
    assert slugify("影師嗎") == "ying-shi-ma"
    assert slugify("影師嗎", allow_unicode=True) == "影師嗎"
    # 2 empty + collision guard
    try:
        make_filename("!!! ???", "2026-12-29", set()); assert False
    except ValueError: pass
    taken = {"2026-12-29-btc-usdt-zhi-sun.mp4"}
    name = make_filename("BTC/USDT 止损!", "2026-12-29", taken)
    assert name not in taken and name.endswith(".mp4"), name
    # 3 truncation: save_order keeps order, without it later short word fills
    assert slugify("one two three four", max_length=12, word_boundary=True) == "one-two-four"
    assert slugify("one two three four", max_length=12, word_boundary=True, save_order=True) == "one-two"
    # 4 stopwords + entity
    assert slugify("The BTC and ETH", stopwords=["the","and"]) == "btc-eth"
    assert slugify("Tom &amp; Jerry") == "tom-jerry"
    print("4/4 passed")

if __name__ == "__main__":
    test_all()
