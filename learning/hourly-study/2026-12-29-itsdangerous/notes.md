# pallets/itsdangerous（签名防篡改链接）

- 仓库：https://github.com/pallets/itsdangerous ，3,148 stars / 360 forks，pip 实测 2.2.0。把数据签名后传给不可信环境（浏览器/客户链接），回来验签确认没被篡改；可带时间戳自动验过期。
- 用法：`URLSafeTimedSerializer(secret, salt="用途").dumps({...})` 生成 URL 安全 token，`loads(token, max_age=秒)` 验签+验过期。salt 按用途隔离（报价链接 vs 管理动作），同密钥不同 salt 互不通（实测拦截）。
- 最大坑：签名 ≠ 加密。payload 是 base64 明文，任何人能解出内容（实测解出 quote_id）。只放 ID/用途，不放密钥、底价等要保密的东西；要保密得另加密或只存服务端。
- 实测坑 2：密钥轮换列表顺序反直觉——列表最后一个密钥签新 token，前面的只作旧 token 验签兜底。写成 `[new, old]` 实际还在用 old 签。
- 实测坑 3：时间戳是整秒，过期判断 age > max_age；测试里 sleep 1.1 秒、max_age=1 没过期，2.2 秒才抛 SignatureExpired。短时效链接要留余量。
- 异常分开接：BadSignature（篡改/错盐/错密钥）、SignatureExpired（过期，是 BadSignature 子类，要先接它才能给用户不同提示）。
- 练习：signed_link_practice.py，3/3 过（往返+payload 明文实证、篡改+跨 salt 拦截、过期+密钥轮换）。
- 用到 pp：外贸报价单/发票下载链接带签名过期 token，不用建账号不用存 token 表，客户改不了 quote_id 偷看别人报价；小商城订单确认/找回链接同理。密钥放环境变量/保险柜，不进代码仓库。
