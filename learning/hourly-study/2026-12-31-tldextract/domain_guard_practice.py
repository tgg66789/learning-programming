"""护栏版域名归一: 用 tldextract(PSL) 拆子域/注册域/公共后缀, 坏输入大声报错。
离线: suffix_list_urls=() 用包内快照, 不联网拉 PSL (cron 环境可复现)。
"""
import ipaddress, re
import tldextract

_extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None,
                                 include_psl_private_domains=True)

def canonical_domain(raw: str) -> dict:
    if not raw or any(c.isspace() for c in raw):
        raise ValueError(f"bad input: {raw!r}")
    r = _extract(raw.strip().lower().rstrip("."))
    if not r.suffix or not r.domain:
        raise ValueError(f"no registrable domain: {raw!r} -> {r}")
    try:
        ipaddress.ip_address(r.domain)
        raise ValueError(f"IP not domain: {raw!r}")
    except ValueError as e:
        if "IP not domain" in str(e):
            raise
    if not re.fullmatch(r"[a-z0-9.-]+", r.fqdn):
        raise ValueError(f"bad chars (IDNA-encode first): {raw!r}")
    return {"fqdn": r.fqdn, "registrable": r.top_domain_under_public_suffix,
            "subdomain": r.subdomain, "suffix": r.suffix, "is_private_suffix": r.is_private}

def same_site(a: str, b: str) -> bool:
    return canonical_domain(a)["registrable"] == canonical_domain(b)["registrable"]

if __name__ == "__main__":
    # 1 多级后缀 co.uk 不能按最后一个点切
    d = canonical_domain("https://forums.bbc.co.uk/news")
    assert d["registrable"] == "bbc.co.uk" and d["subdomain"] == "forums", d
    # 2 钓鱼子域 + 大小写/尾点归一: example.com.evil.com 不是 example.com
    assert not same_site("https://example.com.evil.com/", "https://example.com/")
    assert same_site("https://WWW.Example.COM./a", "https://example.com/b")
    # 3 私有后缀: github.io 下每个用户是独立站点 (默认关会误判同站)
    assert not same_site("https://foo.github.io/", "https://bar.github.io/")
    assert canonical_domain("https://foo.github.io/")["is_private_suffix"]
    # 4 坏输入大声报错: IP/localhost/假后缀/纯后缀/垃圾串 (原库静默给空 fqdn)
    for bad in ["https://192.168.1.1/", "https://localhost:8000/",
                "https://example.invalidtldxyz/", "https://co.uk/", "not a url", ""]:
        try:
            canonical_domain(bad); raise AssertionError(f"should reject {bad!r}")
        except ValueError:
            pass
    print("4/4 passed")
