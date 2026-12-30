# messense/nh3（HTML 清洗，bleach 继任者）— 2026-12-30 17:19

- 仓库：https://github.com/messense/nh3 ，415 stars / 18 forks，MIT，pip 实测 0.3.8。Rust Ammonia 的 Python 绑定；mozilla/bleach 已归档（archived=true），nh3 是现行替代，官方基准约快 20 倍。
- 用法：`nh3.clean(html, tags=, attributes=, url_schemes=, link_rel=, strip_comments=True)` 白名单清洗；另有 `escape()`（纯文本转义）、`clean_text()`、`Cleaner` 类复用配置。
- 默认值偏宽（实测）：默认允许 img/table 等标签，URL scheme 含 bitcoin/magnet/ssh/tel 等一堆；用户评论/产品描述必须自己收窄 tags+attributes+url_schemes（如只留 b/i/a/p、https+mailto）。
- 实测行为：script/style/iframe 连内容一起删；未知标签（如 marquee）只去标签留文字；javascript: href、onerror/onclick 被剥；链接默认加 rel="noopener noreferrer"（别关）；注释默认删；data: 图片 src 被剥。
- 坑（实测）：allowed_classes 与 attributes={'p':{'class'}} 同时给会触发 Rust 层 PanicException；正确用法是只给 allowed_classes 过滤 class 值。escape() 连 '/' 都编码成 &#47;，安全但不美观。清洗≠转义：纯文本字段用 escape，别用 clean 放行标签。
- 练习：sanitize_practice.py 护栏版 clean_comment（窄标签/https+mailto/剥 XSS），4/4 过。
- 用到 pp：小商城/外贸站用户评论、产品描述、客户留言入库前清洗防 XSS；抓来的竞品 HTML 片段展示前清洗。与 Jinja autoescape 分工：模板转义管自己输出，nh3 管别人输入的富文本。
