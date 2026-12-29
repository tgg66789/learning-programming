# daviddrysdale/python-phonenumbers 学习笔记 (2026-12-29 16:49)

- 仓库: https://github.com/daviddrysdale/python-phonenumbers , 3,789 stars / 463 forks, Google libphonenumber 的 Python 移植, pip 实测 9.0.46。
- 用途: 解析/校验/格式化全球电话号码, 判断国家与类型(手机/固话), 输出 E164。

## 实测要点
- parse() 成功 != 有效: 短号 "123"(US)、少一位的 +1 415-555-267 都能 parse, 必须再查 is_valid_number()。
- is_possible_number() 只查长度: +86 123 4567 8901 长度可能(True)但号段不存在(valid=False)。入库/发消息前以 valid 为准。
- 没有 + 国际前缀必须给 default_region: parse("4155552671", None) 抛 NumberParseException; 本地格式 0412 345 678 + region AU -> +61412345678。
- 不存在的国码 +999 直接抛 NumberParseException。
- E164 格式不带分机号: +1 415-555-2671 ext. 123 -> E164 +14155552671, extension 单独存 "123", 否则丢分机。
- number_type: MOBILE/FIXED_LINE/FIXED_LINE_OR_MOBILE(美国号常见)等; region_code_for_number 给国家码。

## 练习
phone_lead_practice.py: 外贸客户电话清洗 normalize_lead_phone(), 输出 e164/whatsapp_digits(wa.me 纯数字)/region/type/extension, 无效抛 ValueError。4/4 测试过(国际+本地格式、possible 但 invalid 拦截、无国家/假国码拦截、分机保留)。

## 用到 pp
外贸询盘/客户名单入库前清洗电话: 统一 E164 防重复客户, whatsapp_digits 直接拼 wa.me 链接, 假号/错号提前拦, 不浪费跟进。注意 valid 只证明号段存在, 不证明号码有人用/是本人。
