# 2026-12-31 12:19 本轮：tiran/defusedxml（安全解析外部 XML）

- 仓库：https://github.com/tiran/defusedxml ，563 stars / 68 forks，pip 实测 0.7.1。标准库 XML 解析器的安全门面：ElementTree/minidom/sax 等同名替换，拦 billion laughs 实体膨胀、XXE 外部实体（读本地文件/SSRF）、DTD 攻击。
- 实测坑（探针验证）：`forbid_entities/forbid_external` 默认 True，但 `forbid_dtd` 默认 **False**——`<!DOCTYPE r SYSTEM "http://127.0.0.1:9/x.dtd">` 默认直接放行（expat 不抓取，但声明进了门）。解析不可信 XML 必须显式 `forbid_dtd=True`，这时 DTDForbidden 先于 EntitiesForbidden 触发。
- 预定义实体 `&amp;` 不受影响，正常 sitemap/RSS 照常解析；拦的只是声明式实体。异常都是 `DefusedXmlException` 子类，一个 except 全接。
- defusedxml 不管体积/深度炸弹：护栏自己加字节上限（2MB）+ 元素数上限，超限解析前/后拒绝。
- 练习：`safe_xml_practice.py` 护栏版 `parse_untrusted` + sitemap URL 提取（命名空间剥离、只收 http/https loc），5/5 过（正常 sitemap+&amp;、实体膨胀、XXE 读文件、外部 DTD 默认放行对照、超大拒绝）。
- 用到 pp：抓竞品/供应商 sitemap、RSS 热点源、客户给的 XML 报价/产品 feed 时安全解析，防对方文件里藏实体膨胀打爆内存或 XXE 读服务器文件；与 feedparser 分工是 feedparser 管格式容错、defusedxml 管不可信 XML 入口。
