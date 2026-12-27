# 2026-12-28 每小时学习：ccxt/ccxt（统一交易所 API）

仓库：https://github.com/ccxt/ccxt ，45,395 stars / 9,078 forks，MIT，
100+ 交易所（含 Gate、WEEX），JS/TS/Python/C#/PHP/Go/Java/Rust 同一套统一 API，
REST + WebSocket，公开行情与私有接口都有。本轮只学公开行情，不碰下单/密钥。

## 核心机制
- 统一 API：各所原始字段不同（Gate `BTC_USDT/highest_bid`，WEEX `BTCUSDT/bidPrice`），
  CCXT 归一成同一结构：symbol `BTC/USDT`（永续 `BTC/USDT:USDT`）、last/bid/ask、
  OHLCV 数组、fundingRate。换所只换类名，业务代码不变。
- 能力探测：先查 `exchange.has['fetchFundingRate']` 再调用，不是每所每方法都有。
- 限速：默认 leaky bucket（漏桶），请求排队匀速放行、突发被抹平；
  可切 `rateLimiterAlgorithm: 'rollingWindow'` + `rollingWindowSize`。
  构造时开 `enableRateLimit: True`（Gate 默认 rateLimit=50ms，实测）。
- 精度是 tick size 不是小数位数：precision amount=1e-6 时
  `amount_to_precision(0.123456789)='0.123456'`（截断），
  `price_to_precision(123456.789)='123456.79'`（按 0.01 取整）。写成 6 会报错（实测踩坑）。
- 还有官方 MCP server（ccxt-mcp，本地 stdio，密钥不进模型，交易/提现默认关、需确认+限额+审计）
  和 CLI（ccxt-cli）。给 AI agent 接行情时优先 MCP 的只读档，别直接给交易权限。

## 实测（本机 venv，ccxt 4.5.99）
- `ccxt.exchanges` 含 `gate`、`gateeu`、`weex`；Gate has: fetchTicker/fetchOHLCV/
  fetchFundingRate/fetchOrderBook 全 True。
- 直连公开行情失败：Gate `api.gateio.ws`、WEEX `api-spot.weex.com` 均 NetworkError
  （本 VM 出口拦交易所域名）。所以本轮不声称拿到实时价；练习改离线验证。
- 练习 `unified_market_data.py` 5/5 测试过：两所原始 ticker 归一一致（价差 2.0 bps）、
  坏盘口拦截、资金费年化（0.01%/8h = 10.95% APR，1h 结算则 ×8）、
  漏桶排队 [0,50,100,150,200]ms、ccxt 离线精度/能力检查。

## 用到 pp 哪件事
- 币圈科普取数：做《资金费率怎么算》《标记价/指数价》这类视频时，
  用 fetchFundingRate/fetchTicker 拿 Gate+WEEX 同一口径的真实数做演示，
  前提是先解决出口（换能直连交易所 API 的机器/代理），且只读公开数据、不带单不预测。
- 模拟盘：后续小时模拟可统一用 CCXT 结构存 OHLCV，换数据源不改策略代码。
- 风险：统一 API 不等于统一规则——最小下单、精度、资金费结算周期各所不同，
  科普里讲数字必须注明是哪所、什么周期，不能混着讲。

## 下一步
在能直连的网络上跑通 fetch_ticker + fetch_funding_rate（Gate/WEEX 各一），
把真实返回结构和本笔记的归一假设对一遍，再决定是否接进视频数据卡。
