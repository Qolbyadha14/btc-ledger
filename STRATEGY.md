# Strategy: trend-rider with a trailing exit, then flat

One simple idea per asset (ETH, SOL, RAY, each quoted in BTC):

1. **Follow the trend.** Buy 20% of total holdings when the fast average
   of closes (last 8 candles) rises above the slow average (last 24).
   A 15-minute candle is noisy; a 2-hour vs 6-hour average only fires
   on a real move.
2. **Get out fast.** Sell 100% when the fast average falls back below
   the slow average, OR when the close falls 3% below the highest close
   seen since entry (trailing stop). Then stay flat until a new uptrend.
3. **Keep drawdown small.** The score is final BTC times (1 − worst
   drawdown), so a 3% trailing stop and 20% minimum buys matter as much
   as the gains. One position per asset, at most 60% invested, 40% in BTC.

## Why not the baseline

The kit's momentum baseline buys 20% on every up candle and sells 100%
on every down candle: 440 trades on the practice window, score 0.6209 BTC
(final 0.7880, drawdown 21.2%). The 0.3% fee on every trade eats it.

## Practice-window result (local replay, exact integer ledger)

- Score **0.9835 BTC**, final **1.0135 BTC**, worst drawdown **2.96%**
- **50 filled trades, 0 rejected decisions**, deterministic (two runs identical)
- The hold-only bot scores exactly 1.0000 BTC, so this bot must trade
  to be prize-eligible — and it does, 50 times — while staying close
  to hold on drawdown.

## What it does not do

No fitted model, no lookahead (only closes already seen), no network,
no randomness, no clock, no files. Prices are compared as exact integers.
Parameters (8/24/3%) sit in the middle of a plateau: neighbours 6/20,
8/32 and 12/36 all score 0.96–0.99 on the practice window, so this is
not a knife-edge fit to those three days. The final window (11–14 Dec)
is different days; the bot is deliberately slow so it trades little and
stays flat in a falling market.
