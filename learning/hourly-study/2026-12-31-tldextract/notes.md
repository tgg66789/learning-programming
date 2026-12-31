# john-kurkowski/tldextract 学习笔记 (2026-12-31 11:19轮)
仓库: https://github.com/john-kurkowski/tldextract , 2036 stars / 233 forks, pip 实测 5.4.0
用途: 用 Public Suffix List (PSL) 准确拆 URL 的 subdomain/domain/suffix, 不是按点切。

## 核心
- TLDExtract(suffix_list_urls=(), cache_dir=None) 离线用包内 PSL 快照, cron 可复现不联网。
- r.top_domain_under_public_suffix = 可注册域 (bbc.co.uk); registered_domain 已弃用。
- include_psl_private_domains=True 才把 github.io/blogspot.com 当公共后缀。

## 实测坑
- 默认私有后缀关: foo.github.io 拆成 github.io, foo/bar 两用户误判同站; 判同站/防钓鱼必须开。
- IP/localhost/假后缀/纯后缀 co.uk: 不报错, fqdn/top 静默为空串; 垃圾串 "not a url" 也照单全收。必须查 suffix+domain 非空。
- 大小写不归一: EXAMPLE.COM 原样返回, 去重/比对前自己 lower + 去尾点。
- 钓鱼子域 example.com.evil.com 正确拆 top=evil.com (按点切会误判), 这是 PSL 的价值。
- PSL 快照会过期: 新后缀/私有域变更要定期更新包或联网拉取, 离线快照别当永久真理。

## 练习
domain_guard_practice.py 护栏版 canonical_domain/same_site, 4/4 过
(多级后缀、钓鱼子域+归一、私有后缀、坏输入聚合拒绝)。

## 用到 pp
外贸客户官网域名清洗去重 (www/大小写/尾点归一)、收到客户/平台链接先验 registrable
防仿冒子域、热点来源站点归类; 与 email-validator/phonenumbers/pycountry 拼客户名单清洗。
