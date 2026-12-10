"""BTC Ledger v4 entry for make.fun Pilot 2 ("ride the winners", round 2).

Strategy: per-asset FAST/SLOW crossover entry, buy on the crossover, exit
only via a 5% trailing stop (no MA-reversal exit — v2 showed the reversal
exit cuts winners and pays whipsaw fees). Cash-aware sizing with per-asset
weights: the bot tracks its own cash, quantities and latest closes with the
ledger's exact integer arithmetic, sizes each buy as a weight of total
equity capped by cash actually available, and never issues a buy the ledger
would reject. SOL weight is 0: in this window SOL dilutes the ETH/RAY
winners and its trigger used to steal RAY's cash slot (fill lottery).

Parameters (verified on the exact-integer local replay of the practice
window, walk-forward cold start per slice):
  ETH fast 3 / slow 18, weight 50
  SOL fast 4 / slow 24, weight 0 (never buys)
  RAY fast 6 / slow 12, weight 50
  buy 50% of equity, trailing stop 5%, confirm 1 step, no new entry at
  step >= 287.
Practice: score 1.0764 BTC (final 1.1031, drawdown 2.42%, 2 trades,
0 rejects) vs v3's 1.0711; beats v3 on 6 of 6 walk-forward slices
(1st 0.9909, 2nd 1.0597, t1 0.9800, t2 0.9744, t3 1.0685). The edge is
small (+0.005) and honest: top-10 practice (~1.3) is not reachable by
any causal bot tested — the hindsight DP bound is 1.3184 and the 1.43
leaders are schedule replays that would trade blind in the final window.

Round 2 evidence (all on the same exact-integer replay): partial exit
failed the walk-forward gate (best full 1.0742, only 1/6 slices better);
dip-buy never fired (the bot never exits mid-window, so the branch is
unreachable); ATR-adaptive stop whipsawed (1.0519, 8 trades); buy < 50%
dilutes (33% with all three assets in: 1.0631). What survived: per-asset
FAST/SLOW (coordinate descent, additive across assets, plateau 1.074–
1.077 not a knife-edge) plus cash-aware SOL-blocked sizing, which removes
the fill lottery — in the 2nd-half slice it scores 1.0597 where v3's
SOL-steals-RAY-slot path scores 1.0550.
"""

import json
import sys

STEP_MS = 15 * 60_000
HOLD = {"action": "hold"}
PBTC = 1_000_000_000_000


def after_fee(x):
    return (x * 9970) // 10000


def _validate_decision(d):
    """The ledger accepts exactly {"action": "hold"} or {"action":
    "buy"|"sell", "pct": whole 20..100} with no extra keys; anything else
    counts as hold. Validate every outgoing decision so a bug can never
    emit a malformed line."""
    if not isinstance(d, dict):
        raise ValueError("decision must be a dict")
    if d.get("action") == "hold":
        if set(d) != {"action"}:
            raise ValueError("hold must carry no other keys")
        return
    if d.get("action") not in ("buy", "sell") or set(d) != {"action", "pct"}:
        raise ValueError("trade decision needs exactly action + pct")
    pct = d["pct"]
    if type(pct) is not int or not 20 <= pct <= 100:
        raise ValueError("pct must be a whole number 20..100")


class Tracker:
    """The bot's own books: cash, per-asset qty, latest closes, pending
    orders. Mirrors the ledger's arithmetic exactly (same fee formula, same
    equity definition, same per-asset latest-close staleness inside a step),
    so equity/cash estimates match the ledger whenever every buy the bot
    issued actually filled — which cash-aware sizing guarantees by
    construction (it never reserves more cash than it has)."""

    def __init__(self):
        self.btc = PBTC
        self.qty = {"ETH": 0, "SOL": 0, "RAY": 0}
        self.latest = {}
        self.pending_buys = 0
        self.pending_sells = {"ETH": 0, "SOL": 0, "RAY": 0}

    def equity(self):
        e = self.btc
        for a, q in self.qty.items():
            if q > 0 and a in self.latest:
                e += (q * self.latest[a]) // PBTC
        return e


PER_ASSET = {
    "ETH": {"fast": 3, "slow": 18, "weight": 50},
    "SOL": {"fast": 4, "slow": 24, "weight": 0},
    "RAY": {"fast": 6, "slow": 12, "weight": 50},
}
STOP_PERMILLE = 50
NO_NEW_AFTER = 287


class Asset:
    def __init__(self, asset, tracker):
        self.p = PER_ASSET[asset]
        self.asset = asset
        self.tracker = tracker
        self.closes = []
        self.held = False
        self.pending = None  # ("buy"|"sell", t, amount_or_qty)
        self.peak = 0
        self.entry = 0
        self.up_streak = 0
        self.last_exit_step = -10 ** 9

    def _settle(self, t, open_, close, step):
        if self.pending is not None and t == self.pending[1] + STEP_MS:
            if self.pending[0] == "buy":
                self.held = True
                self.entry = open_
                self.peak = open_ if open_ > close else close
                amount = self.pending[2]
                tr = self.tracker
                tr.qty[self.asset] += after_fee(amount) * PBTC // open_
                tr.btc -= amount
                tr.pending_buys -= amount
            else:
                self.held = False
                self.last_exit_step = step
                q = self.pending[2]
                tr = self.tracker
                tr.btc += after_fee(q * open_ // PBTC)
                tr.qty[self.asset] -= q
                tr.pending_sells[self.asset] -= q
        self.pending = None

    def _buy(self, t):
        """Issue a buy sized by this asset's weight of equity, capped by
        cash actually available. Returns the decision dict, or None if the
        buy cannot be expressed (weight 0, or too small for the protocol's
        20% minimum)."""
        tr = self.tracker
        eq = tr.equity()
        weight = self.p["weight"]
        target = eq * weight // 100
        avail = tr.btc - tr.pending_buys
        amount = min(target, avail)
        if amount <= 0:
            return None
        pct = amount * 100 // eq
        if pct < 20 or pct > 100:
            return None
        tr.pending_buys += amount
        self.pending = ("buy", t, amount)
        return {"action": "buy", "pct": pct}

    def _sell(self, t, close):
        """Issue a full sell (100% of equity). Also computes the exact qty
        (mirroring the ledger) for the books."""
        tr = self.tracker
        eq = tr.equity()
        want = eq
        q = (want * PBTC) // close
        q = min(q, tr.qty[self.asset] - tr.pending_sells[self.asset])
        if q <= 0:
            return None
        tr.pending_sells[self.asset] += q
        self.pending = ("sell", t, q)
        return {"action": "sell", "pct": 100}

    def decide(self, t, open_, close, step):
        self._settle(t, open_, close, step)
        self.closes.append(close)
        if len(self.closes) > 64:
            self.closes = self.closes[-64:]
        if self.held and close > self.peak:
            self.peak = close
        p = self.p
        slow_n = p["slow"]
        if len(self.closes) < slow_n:
            return HOLD
        fast = sum(self.closes[-p["fast"]:]) // p["fast"]
        slow = sum(self.closes[-slow_n:]) // slow_n
        up = fast >= slow
        self.up_streak = self.up_streak + 1 if up else 0
        if not self.held and up and self.up_streak >= 1:
            d = self._buy(t)
            return d if d is not None else HOLD
        if self.held:
            stop_hit = self.peak and close * 1000 <= self.peak * (1000 - STOP_PERMILLE)
            if stop_hit:
                d = self._sell(t, close)
                return d if d is not None else HOLD
        return HOLD


class Bot:
    def __init__(self):
        self.views = {}
        self.t0 = None
        self.tracker = Tracker()

    def decide_line(self, line):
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
        if asset not in PER_ASSET:
            return HOLD
        if self.t0 is None:
            self.t0 = t
        step = (t - self.t0) // STEP_MS
        if step >= NO_NEW_AFTER:
            return HOLD
        view = self.views.get(asset)
        if view is None:
            view = Asset(asset, self.tracker)
            self.views[asset] = view
        self.tracker.latest[asset] = int(close)
        return view.decide(t, int(open_), int(close), step)


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        decision = bot.decide_line(line)
        _validate_decision(decision)
        out.write(json.dumps(decision, separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
