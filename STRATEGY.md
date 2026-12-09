# Strategy: trend-rider with a trailing exit, then flat

One simple idea per asset (ETH, SOL, RAY, each quoted in BTC):

1. **Follow the trend.** Buy 50% of total holdings when the fast average
   of closes (last 6 candles) rises above the slow average (last 36).
   A 15-minute candle is noisy; a 1.5-hour vs 9-hour average only fires
   on a real move.
2. **Get out fast.** Sell 100% when the fast average falls back below
   the slow average, OR when the close falls 5% below the highest close
   seen since entry (trailing stop). Then stay flat until a new uptrend.
3. **Size the bet, keep drawdown small.** The score is final BTC times
   (1 − worst drawdown). v1's 20% buys with a 3% stop scored 0.9835 BTC
   — below hold-only's 1.0000 — so the practice window pays for
   conviction, not caution. One position per asset; simultaneous 50%
   buys are naturally capped by the BTC balance (a second same-step buy
   the balance cannot cover is simply rejected and counts as hold).

## Why not the baseline

The kit's momentum baseline buys 20% on every up candle and sells 100%
on every down candle: 440 trades on the practice window, score 0.6209 BTC
(final 0.7880, drawdown 21.2%). The 0.3% fee on every trade eats it.

## Practice-window result (local replay, exact integer ledger)

v2 (FAST=6, SLOW=36, BUY=50%, STOP=5%):

- Score **1.0207 BTC**, final **1.0564 BTC**, worst drawdown **3.38%**
- **18 filled trades, 13 rejected decisions** (simultaneous 50% buys the
  balance cannot cover — they count as hold), deterministic (two runs identical)
- v1 (8/24/3%, 20% buys) scored 0.9835 BTC, below hold-only's 1.0000.

The v2 numbers come from a 480-combination sweep plus neighbourhood
checks. The mechanism is robust — 50% buys with a loose (5%+) stop
score 1.00–1.02 across many FAST/SLOW pairs, while 20% buys with a 3%
stop score 0.96–0.99 — but the exact peak is practice-fitted: FAST is
the sensitive knob (7/8 collapse to ~0.95–0.97 on these three days).
Top dev-board scores are 1.0520 / 1.0341 / 1.0144 BTC, so v2 closes
most of the gap without claiming to beat them.

## What it does not do

No fitted model, no lookahead (only closes already seen), no network,
no randomness, no clock, no files. Prices are compared as exact integers.
The final window (11–14 Dec) is different days; the bot trades little
(18 trades) and stays flat in a falling market, but the v2 parameters
are tuned on the practice window and carry that overfitting risk openly.
