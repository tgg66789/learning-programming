# alvinlindstam/grapheme（用户感知字符/标题截断护栏）

- 仓库：https://github.com/alvinlindstam/grapheme ，117 stars，pip 实测 grapheme 0.6.0，Unicode 数据 13.0.0。按 UAX #29 extended grapheme clusters 处理字符串。
- len() 数码点：家族 emoji 👨‍👩‍👧‍👦=7、国旗=2、肤色👍🏽=2、é(组合)=2、1️⃣=3；grapheme.length() 全是 1（用户感知字符）。CRLF 算 1 簇。
- 实测坑：slice() 负索引抛 NotImplementedError；slice 越界只返已有部分不报错；contains/startswith/endswith 只认整簇（"👍🏽" 里搜 "👍" = False），做边界检查好用、做普通子串搜索会漏；0.6.0 没有 substr/index/safe_slice（旧文档提过 substr），用前先 dir() 核对；length(s, until) 可提前停，长串只数到上限。
- Unicode 13.0.0 是 2020 年数据：新单码点 emoji 没问题，新 ZWJ 组合可能被拆开，计数只能当护栏，不能冒充平台自己的字数规则（平台按码点还是按簇数要实测）。
- 练习 title_guard_practice.py：title_report 同时报感知字数+码点数、拒控制字符/换行；truncate_title 省略号占位、整簇截断不留半截 emoji、limit 太小大声拒绝。4/4 过。
- 用到 pp：小红书/TikTok 标题字数预检和安全截断（带 emoji 不截出乱码半截）、封面标题长度判断；与 slugify（文件名）、ftfy（乱码）分工。
