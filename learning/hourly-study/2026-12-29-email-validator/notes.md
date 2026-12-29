# 2026-12-29 17:49 本轮：JoshData/python-email-validator（客户邮箱校验）

- 仓库：https://github.com/JoshData/python-email-validator ，pip 实测 2.4.0，Python 3.10+，依赖 dnspython+idna。语法校验+可选 MX 可达性校验+规范化。
- 核心用法：`validate_email(email, check_deliverability=False)` 返回 ValidatedEmail（normalized/local_part/domain/ascii_email）；入库和查库都用 normalized，不要用原始输入。
- 实测坑：不帮 strip 首尾空格，带空格直接报 SPACE 错误，入库前自己 strip；默认拒绝引号 local（`"quoted string"@…`）、localhost/无点域名等特殊用途域名，是 opinionated 库，不追求 RFC 全兼容。
- 国际域名：normalized 保留 Unicode（test@münchen.de），ascii_email 给 IDNA 编码（test@xn--mnchen-3ya.de），发信系统不支持 SMTPUTF8 时用 ascii 版或 allow_smtputf8=False 提前拦。
- check_deliverability=True 查域名 MX 记录，慢且依赖 DNS：批量清洗先关（只验语法），新客户首次发信前再开；登录/查库场景关掉。语法有效 != 邮箱存在、有人看。
- allow_display_name=True 可解析 `Buyer Name <buyer@example.com>` 并拆出 display_name，处理邮件头粘贴的地址时有用，默认关。
- 练习：email_lead_practice.py 客户邮箱清洗（strip/normalized/ascii/角色邮箱标记/批量去重坏邮箱不中断），4/4 过。
- 用到 pp：外贸客户名单入库前清洗去重（接上一轮 phonenumbers 电话清洗，邮箱+电话两道关），info@/sales@ 角色邮箱标记出来判断是不是决策人；报价邮件发前语法拦截，少退信。注意别拿校验通过当客户真实存在。
