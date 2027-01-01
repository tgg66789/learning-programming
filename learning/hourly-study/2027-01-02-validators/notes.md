# python-validators/validators（2027-01-02 05:19 小时学习）

- 仓库：https://github.com/python-validators/validators ，1,139 stars / 265 forks，pip 实测 0.36.0。无 schema 的单值校验：url/domain/email/ip/uuid/iban/btc_address/cron/slug 等。源码核对 src/validators/url.py（scheme 白名单含 file/ftp/ssh/telnet 等）。
- 返回值陷阱：成功返 True，失败返 ValidationError 对象，永远不返 False。bool(err)=False 所以 if 能用，但 err==False 为 False、对象不可 JSON 序列化。护栏一律 `result is True`。
- url() 默认太宽（实测）：ftp://、https://user:pass@host（嵌凭据）、http://127.0.0.1/admin、http://[::1]/ 全放行——拿它校验后去抓取就是 SSRF。护栏：validate_scheme 只留 https、private=False 拒私网/回环、consider_tld=True 拒假 TLD、urlsplit 先查 username/password。
- domain()：尾点 example.com. 被拒（先 rstrip('.')+lower 归一）；假 TLD example.zzzqqq 默认放行，consider_tld=True 才拦；大写/Unicode IDN 域名可过。
- iban()：带空格的人类格式被拒，先去空格+大写再验；校验位错（DE88…）正确拦截。外贸收款账号入库前用它挡手抄错位，但有效≠账户存在/属于对方。
- 参数名陷阱：length/between 的 kwargs 是 min_val/max_val，写 min=/max= 不抛 TypeError、静默返 ValidationError——代码看起来对、永远判失败。between(True) 放行（bool 是 int），护栏先拒 bool/NaN。
- 可选功能要装 extra：eth_address() 没装 validators[crypto-eth-addresses] 直接抛 ImportError，不是返 ValidationError。btc_address 基础版可用（bech32 实测过）。
- 练习：link_guard_practice.py 护栏版 clean_customer_link/clean_domain/clean_iban/check_ratio，4/4 过（https 归一+ftp/凭据/回环/假TLD 拦截、域名尾点归一、IBAN 空格归一+校验位、返回值陷阱+bool/NaN 拦截）。
- 用到 pp：外贸客户官网/产品链接入库前清洗（防嵌凭据链接和内网地址混进抓取队列）、客户域名去重归一、IBAN 收款信息防手抄错；与 tldextract（拆可注册域）、email-validator/phonenumbers（联系方式清洗）拼客户名单流水线。它只验格式，不验真实性。
