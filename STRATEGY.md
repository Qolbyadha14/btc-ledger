# Strategy: ride the winners — enter on the crossover, exit only on the trailing stop

One simple idea per asset (ETH, SOL, RAY, each quoted in BTC):

1. **Enter on the trend.** Buy 50% of total holdings when the fast
   average of closes (last 4 candles) rises above the slow average
   (last 24). A 15-minute candle is noisy; a 1-hour vs 6-hour average
   only fires on a real move.
2. **Never exit on a reversal.** The only exit is the trailing stop:
   sell 100% when the close falls 5% below the highest close seen
   since entry. A moving-average reversal is NOT an exit.
3. **Size the bet, keep drawdown small.** The score is final BTC times
   (1 − worst drawdown). One position per asset; simultaneous 50%
   buys are naturally capped by the BTC balance (a second same-step buy
   the balance cannot cover is simply rejected and counts as hold).

## Why v3, and why not the DP schedule

v2 (FAST=6/SLOW=36, exit on reversal or 5% stop) scored 1.0207 BTC
(final 1.0564, drawdown 3.38%, 18 trades). Its MA-reversal exit cut
winners early: most of its 18 trades were whipsaw exits and
re-entries, each paying the 0.3% fee.

A hindsight DP on the practice window (per asset: ETH 1.1553, SOL
1.1965, RAY 1.3801; joint greedy sequential 1.3184) showed the money
is in a few long legs — the late-window rally, +4–7% per asset — not
in many small ones. But a DP schedule is hindsight: practice scores do
not count toward the places, and every entry is graded on the unseen
final window (11–14 Dec), where a memorised timetable would trade
blind. A causal breakout scalper distilled from the DP legs was also
tried and failed (best 0.9961): confirmation lag plus the 0.6%
round-trip fee eats legs of +0.6–2.5%.

So v3 keeps v2's entry and removes its exit: ride the winners. The
neighbourhood is stable (FAST/SLOW 4/24, 5/30, 6/24, 6/36 all score
1.066–1.071), so this is a mechanism, not a single fitted point.

## Practice-window result (local replay, exact integer ledger)

v3 (FAST=4, SLOW=24, BUY=50%, STOP=5%, trailing-stop exit only):

- Score **1.0711 BTC**, final **1.0982 BTC**, worst drawdown **2.46%**
- **2 filled trades**, deterministic (two runs identical,
  score_pBTC 1071135614681)
- Walk-forward (cold start per slice): first half 0.9854, second half
  1.0550, last third 1.0630 — ahead of v2 in five of six slices.

History: v1 (8/24/3%, 20% buys) 0.9835, below hold-only's 1.0000.
v2 (6/36/5%, 50% buys) 1.0207. Kit momentum baseline 0.6209 (440
trades, drawdown 21.2%).

## Honest caveat

Only 2 trades carry the v3 score, so the edge is concentrated in
catching a rally; in a flat final window it scores near hold. The 5%
trailing stop is the only guard. The v3 parameters are tuned on the
practice window and carry that overfitting risk openly — but the
mechanism (let winners run, exit only on the stop) beats v2 on nearly
every slice, which a pure fit would not.

## What it does not do

No fitted model, no lookahead (only closes already seen), no network,
no randomness, no clock, no files. Prices are compared as exact integers.
