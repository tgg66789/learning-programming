# 2027-01-01 16:19 pyotp（TOTP 双因素/防重放护栏）

仓库：https://github.com/pyauth/pyotp ，pip 实测 2.12.5。RFC 4226 HOTP / RFC 6238 TOTP 服务端实现，`random_base32()` 生成密钥，`provisioning_uri()` 给 otpauth:// 二维码内容（配 segno 出图）。

## 实测坑
- `verify()` 无状态：同一验证码在有效窗内可反复通过（重放）。必须用 `verify_and_get_timecode()` 拿到匹配的时间片序号，持久化每个凭据的 last_timecode，拒绝 <= last；检查+更新要原子（共享 DB），多 worker 各存内存等于没防。
- `valid_window=1` 容忍时钟偏差（前后各一个 30s 片都收），但扩大重放面，靠 timecode 护栏才安全。
- 验证码是字符串：转 int 丢前导零直接验不过；带空格分组（123 456）默认 False，要自己 strip 空格/连字符再验。
- 短密钥只警告不拦截：80 位（16 字符）抛 InsecureSecretWarning 仍可用；<80 位才 ValueError。护栏要求 >=32 字符 base32（160 位，random_base32 默认）。
- 坏密钥字符抛 binascii.Error（非 ValueError 子类路径），配置期校验别只 catch ValueError。
- 防爆破靠自己限次：库不做 throttle，连续失败锁定要应用层做（配 limits）。

## 练习
`totp_guard_practice.py` 护栏版 TotpGuard（密钥长度门槛、格式归一、timecode 防重放、5 次失败锁定），4/4 过。内存存储仅练习，生产换共享 DB 原子更新。

## 用到 pp
- 币圈科普选题现成：交易所 2FA 为什么验证码 30 秒一变、为什么不能把验证码告诉任何人（重放/钓鱼原理），新手向有信息增量。
- 小商城/外贸站后台加 TOTP 二次验证时直接用护栏版；密钥存 Secure Vault/受控 DB，不进日志（structlog 脱敏）和台账。
