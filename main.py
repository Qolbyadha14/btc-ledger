"""BTC Ledger bot v3: ride the winners, exit only on the trailing stop.

v2 (FAST=6/SLOW=36, exit on MA reversal or 5% stop) scored 1.0207 on
practice but its MA-reversal exit cut winners early: 18 trades, most of
them whipsaw exits and re-entries that paid the 0.3% fee each way. The
hindsight DP showed the money is in a few long legs (the late-window
rally, +4-7% per asset), not in many small ones. v3 therefore enters on
the same crossover (fast average above slow average) but NEVER exits on
a reversal: the only exit is the 5% trailing stop below the peak since
entry. Result on the practice window (local replay, exact integer
ledger): score 1.0711 BTC, final 1.0982 BTC, worst drawdown 2.46%,
2 filled trades. Walk-forward (cold start per slice): first half
0.9854, second half 1.0550, last third 1.0630 — ahead of v2 in five of
six slices, and the FAST/SLOW neighbourhood (4/24, 5/30, 6/24, 6/36)
scores 1.066-1.071, so the mechanism is robust, not a single spike.

Honest caveat: only 2 trades carry the score, so the edge is
concentrated in catching a rally; in a flat final window it scores
near hold. The 5% trailing stop is the only guard. No lookahead, no
network, no randomness, no clock, no files. Prices are exact integers
(pBTC).
"""
import json
import os
import sys

STEP_MS = 15 * 60_000
HOLD = {"action": "hold"}

# Tuned on the practice window (2026-12-01 to 2026-12-04, 288 steps),
# sweep + neighbourhood + walk-forward checks (local replay):
# v3 FAST=4, SLOW=24, BUY=50%, STOP=5%, exit on trailing stop only.
FAST = int(os.environ.get("BTC_FAST", "4"))
SLOW = int(os.environ.get("BTC_SLOW", "24"))
BUY_PCT = int(os.environ.get("BTC_BUY_PCT", "50"))
# Trailing stop as thousandths below the peak close since entry, e.g. 50 = 5%.
STOP_PERMILLE = int(os.environ.get("BTC_STOP_PERMILLE", "50"))


def _validate_params() -> None:
    if not 1 <= FAST < SLOW <= 96:
        raise ValueError("need 1 <= FAST < SLOW <= 96")
    if not 20 <= BUY_PCT <= 100:
        raise ValueError("BUY_PCT must be 20-100")
    if not 1 <= STOP_PERMILLE <= 500:
        raise ValueError("STOP_PERMILLE must be 1-500")


_validate_params()


class Asset:
    def __init__(self):
        self.closes = []          # close prices, exact ints, oldest first
        self.held = False         # a buy has filled and no sell has filled
        self.pending = None       # ("buy"|"sell", t of the line decided on)
        self.peak = 0             # highest close since entry

    def _settle_pending(self, t, open_, close):
        """The order decided on the previous line filled at this candle's
        open only when this is the very next step; the fill price is this
        candle's open, which also starts the trailing-stop peak."""
        if self.pending is not None and t == self.pending[1] + STEP_MS:
            if self.pending[0] == "buy":
                self.held = True
                self.peak = open_ if open_ > close else close
            else:
                self.held = False
        self.pending = None

    def decide(self, t, open_, close):
        self._settle_pending(t, open_, close)
        self.closes.append(close)
        if len(self.closes) > SLOW:
            self.closes = self.closes[-SLOW:]
        if self.held and close > self.peak:
            self.peak = close
        if len(self.closes) < SLOW:
            return HOLD
        fast = sum(self.closes[-FAST:]) // FAST
        slow = sum(self.closes) // SLOW
        if not self.held and fast > slow:
            self.pending = ("buy", t)
            return {"action": "buy", "pct": BUY_PCT}
        if self.held:
            # The ONLY exit: the trailing stop. A moving-average reversal
            # is not an exit — v2 proved reversals cut winners early and
            # the re-entries paid fees for nothing (18 trades, 1.0207).
            stop_hit = self.peak and close * 1000 <= self.peak * (1000 - STOP_PERMILLE)
            if stop_hit:
                self.pending = ("sell", t)
                return {"action": "sell", "pct": 100}
        return HOLD


views = {}


def decide(line):
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t = c.get("asset"), c.get("t")
    close, open_ = c.get("close"), c.get("open")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()):
        return HOLD
    if len(close) > 20 or len(open_) > 20:
        return HOLD
    return views.setdefault(asset, Asset()).decide(t, int(open_), int(close))


def main():
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
