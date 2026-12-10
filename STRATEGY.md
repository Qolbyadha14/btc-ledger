# Strategy v4: ride the winners, per asset — plus cash-aware sizing that removes the fill lottery

One simple idea per asset (ETH, SOL, RAY, each quoted in BTC):

1. **Enter on the trend, per asset.** Buy when the fast average of closes
   rises to or above the slow average — ETH fast 3 / slow 18, SOL fast 4 /
   slow 24, RAY fast 6 / slow 12. A 15-minute candle is noisy; a 45-min
   vs 4.5-hour average only fires on a real move. The per-asset windows
   come from coordinate descent on the practice window: each asset's best
   window was found alone, then combined — the effect is additive and the
   plateau (1.074–1.077) is stable, not a knife-edge.
2. **Never exit on a reversal.** The only exit is the trailing stop:
   sell 100% when the close falls 5% below the highest close seen
   since entry. A moving-average reversal is NOT an exit.
3. **Cash-aware sizing, SOL blocked.** The bot tracks its own cash,
   quantities and latest closes with the ledger's exact integer
   arithmetic (same 0.3% fee, same equity definition). Each buy is sized
   as a weight of total equity — ETH 50, SOL 0, RAY 50 — capped by cash
   actually available, so the ledger never rejects a buy. SOL weight is
   0 on purpose: in this window SOL dilutes the ETH/RAY winners, and in
   v3 its trigger stole RAY's cash slot (fill lottery — who gets the
   cash is decided by trigger order, not signal quality). Blocking SOL
   removes that source of variance for the unseen final window.

## Why v4, and why not the DP schedule

v2 (FAST=6/SLOW=36, exit on reversal or 5% stop) scored 1.0207 BTC
(final 1.0564, drawdown 3.38%, 18 trades). Its MA-reversal exit cut
winners early: most of its 18 trades were whipsaw exits and
re-entries, each paying the 0.3% fee.

v3 (FAST=4/SLOW=24, trailing-stop exit only) scored 1.0711 BTC (final
1.0982, drawdown 2.46%, 2 trades). Diagnosis showed its 2 trades were
2 buys only — ETH at step 23, RAY at step 41 — both held to the end;
the trailing stop never fired, and SOL never entered (buy rejected,
cash exhausted). So v3 was effectively buy-early-crossover plus hold
to the end.

A hindsight DP on the practice window (per asset: ETH 1.1553, SOL
1.1965, RAY 1.3801; joint greedy sequential 1.3184) showed the money
is in a few long legs — the late-window rally, +4–7% per asset — not
in many small ones. But a DP schedule is hindsight: practice scores do
not count toward the places, and every entry is graded on the unseen
final window (11–14 Dec), where a memorised timetable would trade
blind. A causal breakout scalper distilled from the DP legs was also
tried and failed (best 0.9961): confirmation lag plus the 0.6%
round-trip fee eats legs of +0.6–2.5%.

Round 2 (600-combo grid, then new mechanisms) also showed: parameter
tuning of the trend family is exhausted (plateau 1.0729); partial exit
fails the walk-forward gate (best full 1.0742, only 1/6 slices better);
dip-buy never fires (the bot never exits mid-window); ATR-adaptive
stop whipsaws (1.0519, 8 trades); buy < 50% dilutes (33% with all
three assets in: 1.0631). What survived is per-asset windows plus
cash-aware SOL-blocked sizing.

## Practice-window result (local replay, exact integer ledger)

v4 (ETH 3/18, SOL 4/24, RAY 6/12; buy 50% weights ETH 50 / SOL 0 /
RAY 50, cash-aware, trailing-stop exit only):

- Score **1.0764 BTC**, final **1.1031 BTC**, worst drawdown **2.42%**
- **2 filled trades, 0 rejects**, deterministic (two runs identical,
  score_pBTC 1076366213453)
- Walk-forward (cold start per slice): first half 0.9909, second half
  1.0597, thirds 0.9800 / 0.9744 / 1.0685 — ahead of v3 on 6 of 6
  slices (v3: 0.9854 / 1.0550 / 0.9744 / 0.9641 / 1.0630). Margin over
  v3 is +0.0052 on the full window.

History: v1 (8/24/3%, 20% buys) 0.9835, below hold-only's 1.0000.
v2 (6/36/5%, 50% buys) 1.0207. v3 (4/24/5%, 50% buys) 1.0711.
Kit momentum baseline 0.6209 (440 trades, drawdown 21.2%).

## Honest caveat

Only 2 trades carry the v4 score, so the edge is concentrated in
catching a rally; in a flat final window it scores near hold. The 5%
trailing stop is the only guard, and it never fired in the practice
window. The edge over v3 is small (+0.005) — real across all six
walk-forward slices, but small. Top-10 practice (~1.3) is not
reachable by any causal bot tested; the hindsight DP bound is 1.3184
and the 1.43 leaders are schedule replays. This entry optimises for a
robust causal edge in the final window, not for the practice board.

## What it does not do

No fitted model, no lookahead (only closes already seen), no network,
no randomness, no clock, no files. Prices are compared as exact integers.
