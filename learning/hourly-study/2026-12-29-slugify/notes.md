# un33k/python-slugify（标题转安全文件名/URL）
- 仓库：https://github.com/un33k/python-slugify ，pip 实测 10.0.1。Unicode 转写成 ASCII slug：Café Über->cafe-uber，影師嗎->ying-shi-ma；allow_unicode=True 保留原文。
- 坑：slug 是可读标签不是唯一键——"BTC/USDT 止损!" 和 "BTC USDT 止损" 都变 btc-usdt-zhi-sun，会撞名覆盖；纯符号标题变空串。必须查空+撞名加哈希/日期后缀。
- 截断：max_length+word_boundary 时默认会跳过装不下的词、用后面短词填（one two three four 限12 -> one-two-four，顺序乱），save_order=True 才保序（one-two）。
- stopwords 去 the/and，HTML 实体 &amp; 自动解。转写不是翻译，多音字拼音可能不对，文件名可接受、对外文案别用。
- 练习：slug_practice.py 安全文件名生成器（查空/撞名哈希/保序截断），4/4 过。
- 用到 pp：视频/封面/报价单文件自动命名（日期+slug，防中文空格符号导致上传失败和同名覆盖）；外贸产品页 URL 同理。
