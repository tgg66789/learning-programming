# 2027-01-02 PyJWT 登录令牌护栏

仓库：https://github.com/jpadilla/pyjwt （5,742 stars / 900 forks，pip 实测 2.15.1）
RFC 7519 JSON Web Token 的 Python 实现，`jwt.encode/decode`，HS256 对称签名零重依赖。

## 实测坑
- payload 只是 base64 明文，不是加密：不用密钥就能解出 role=admin。敏感字段绝不能进令牌。
- 没 exp 的令牌默认能正常解出、永不过期：验签必须 `options={"require":["exp","iat","sub","iss","aud"]}`。
- `algorithms` 不传直接 DecodeError（好事）；白名单写死 `["HS256"]` 挡 alg=none，绝不从 header 读 alg。
- 令牌带 aud 时 decode 不传 audience 直接 InvalidAudienceError；iss/aud 都要传并核对，防别的系统令牌串用。
- HS256 密钥 <32 字节只发 InsecureKeyLengthWarning 不拦截，护栏自己拒短密钥。
- 过期抛 ExpiredSignatureError；leeway 只容忍小额时钟偏差（护栏 30 秒）。
- `options={"verify_signature": False}` 能读任意令牌，只许调试，生产代码出现即事故。

## 练习
`token_guard_practice.py` 护栏版 issue/verify：敏感字段拒签、ttl 上限 24h、短密钥拒、
篡改/none/aud 不符/过期/缺 exp 全拦。4/4 过。

## 用到 pp 哪件事
小商城/外贸站后台登录令牌直接用护栏版（密钥进环境变量不进仓库）；
币圈科普选题：为什么验证码/令牌不能发给任何人——payload 明文、签名防篡改不防偷看。
与 itsdangerous 分工：itsdangerous 签名链接给客户下载报价，JWT 给登录会话。
