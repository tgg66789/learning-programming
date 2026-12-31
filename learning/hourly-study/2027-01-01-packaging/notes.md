# pypa/packaging 版本校验护栏（2027-01-01）

仓库：https://github.com/pypa/packaging ，本地实测 packaging 24.0。PEP 440 版本解析与 SpecifierSet 约束判断，pip 同款。

## 实测坑
- 字符串比较是错的："1.9" < "1.10" 字符串为 False，Version 比较为 True。任何版本判断不许用字符串。
- SpecifierSet 默认排除预发布：">=1.0" 不含 2.0a1，prereleases=True 才含。流水线静默跳过 beta 是好事，但必须接受 beta 时要显式声明。
- ~=1.4.5 = >=1.4.5 且 ==1.4.*（兼容发布）；==1.1.* / !=1.1.* 是前缀匹配。
- 无效版本（"latest"、""）抛 InvalidVersion，无效约束（"=>1.0"）抛 InvalidSpecifier；不许回退字符串比较冒充通过。
- epoch 压倒一切：1!1.0 > 2.0；本地标签 1.0+local > 1.0 但仍匹配 ==1.0；v1.2 == 1.2.0 归一相等；1.0-1 归一为 1.0.post1。

## 练习
version_guard_practice.py：护栏版 check_versions（坏约束/未装/不可解析/预发布/不满足聚合报错）+ newest（无效条目抛错不跳过），4/4 过。

## 用到 pp
视频/发布流水线启动前校验工具版本（yt-dlp/edge-tts 等）是否满足要求，防旧版静默产出坏结果；外贸站/小商城依赖升级前先过约束检查，不拿字符串比大小。
