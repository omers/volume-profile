"""Account backtest of swing_frvp: a cash account traded all in on SSO/SDS, as the executor would.

On every bar after the anchor (plus a warm-up) the model is run on the bars up to that close only and
the live signal is taken (point-in-time, like walk_forward.py). Trades follow HOWTO and deploy/executor.py:
all in (whole shares), BUY -> SSO, SELL -> SDS. The hard stop works as in the executor, two ways: a
resting stop order on the ETF at etf_stop_price (from the ETF fill and SPY at entry), filled at that
price or at the ETF's open if it gapped past, and a market sell when SPY's bar touches the hard stop
(the executor's 15-minute check; --etf-hard-only leaves this out). The other exits are decided on SPY:
half sold at T1, the rest at T2, the stop on a daily close, and the time stop
(t1_within(t1_bars, 0.8) at the signal, only while T1 isn't hit); a same-direction signal is ignored,
an opposite one flips at its entry; a signal whose T1 is less than 1% away is skipped.

Fills use the ETF's real daily bars: its open or close when the SPY price is the open or close, otherwise
the SPY level mapped to the ETF at 2x the move from the previous close (approximate: daily reset), kept
inside the ETF's range for the day. No slippage or commission. Days where SPY's high or low is more than
0.5% beyond what both SSO and SDS imply are listed at the end: those SPY prints are suspect, and they
can trigger the SPY-side hard stop and change the profile. With --csv the ETF bars are synthesized from SPY at 2x daily.

    uv run python .claude/skills/trader/scripts/account_backtest.py SPY
    uv run python .claude/skills/trader/scripts/account_backtest.py SPY --start 2026-03-30 --cash 10000
"""
from __future__ import annotations

import argparse
import math
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))   # repo root, for swing_frvp
from swing_frvp import CACHE_DIR, ETF_BUY, ETF_SELL, Bar, Config, SwingFRVP, load_csv, load_yf, t1_within  # noqa: E402

LEVERAGE = 2


def synth_etf(spy: List[Bar], d: int) -> List[Bar]:
    """2x (d=1) or -2x (d=-1) daily-reset bars from SPY, starting at 100."""
    out, prev = [], 100.0
    for i, b in enumerate(spy):
        if i == 0:
            out.append(Bar(b.time, prev, prev, prev, prev, 0))
            continue
        pc = spy[i - 1].close
        f = [prev * (1 + LEVERAGE * d * (x / pc - 1)) for x in (b.open, b.high, b.low, b.close)]
        out.append(Bar(b.time, f[0], max(f), min(f), f[3], 0))
        prev = f[3]
    return out


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="All-in SSO/SDS account backtest of swing_frvp signals (point-in-time)")
    ap.add_argument("ticker")
    ap.add_argument("--start", default="2026-03-30", help="profile anchor and first day of the account")
    ap.add_argument("--cash", type=float, default=10000.0)
    ap.add_argument("--warmup", type=int, default=20, help="bars after the anchor before signals count (the profile needs some)")
    ap.add_argument("--csv", help="SPY bars from a CSV; the ETF bars are then synthesized at 2x daily")
    ap.add_argument("--etf-hard-only", action="store_true",
                    help="hard stop only as the ETF stop order (no market sell on a SPY touch)")
    ap.add_argument("--refresh", action="store_true", help="ignore the Yahoo cache and download everything again")
    a = ap.parse_args(argv)

    anchor = datetime.strptime(a.start, "%Y-%m-%d")
    cfg = Config(start=anchor)
    name = {1: ETF_BUY, -1: ETF_SELL}
    if a.csv:
        spy = load_csv(a.csv)
        etf_bars = {d: synth_etf(spy, d) for d in (1, -1)}
    else:
        spy = load_yf(a.ticker, anchor, cache_dir=CACHE_DIR, refresh=a.refresh)
        etf_bars = {d: load_yf(name[d], anchor, cache_dir=CACHE_DIR, refresh=a.refresh) for d in (1, -1)}
    etf: Dict[int, dict] = {d: {b.time.date(): b for b in bs} for d, bs in etf_bars.items()}
    idx = [i for i, b in enumerate(spy) if b.time >= anchor]
    if len(idx) <= a.warmup:
        sys.exit("not enough bars after the anchor")

    def etf_px(d: int, i: int, spy_px: float, kind: Optional[str] = None) -> float:
        e, day = etf[d], spy[i].time.date()
        if kind == "open":
            return e[day].open
        if kind == "close":
            return e[day].close
        pe, ps = e[spy[i - 1].time.date()].close, spy[i - 1].close
        return min(max(pe * (1 + LEVERAGE * d * (spy_px / ps - 1)), e[day].low), e[day].high)

    cash, pos, log = a.cash, None, []

    def sell(i: int, qty: int, px: float, why: str) -> None:
        nonlocal cash
        cash += qty * px
        log.append((spy[i].time.date(), f"SELL {qty} {name[pos['d']]} @ {px:.2f}", why, (px - pos["fill"]) * qty))

    for i in idx[a.warmup:]:
        b = spy[i]
        if pos and i > pos["i"]:                       # exits of the held position on this bar
            d, p = pos["d"], pos
            eb = etf[d][b.time.date()]
            spy_gap = (b.open <= p["hard"]) if d == 1 else (b.open >= p["hard"])
            spy_hit = (b.low <= p["hard"]) if d == 1 else (b.high >= p["hard"])
            close_stop = (b.close < p["stop"]) if d == 1 else (b.close > p["stop"])
            if eb.open <= p["etf_stop"]:
                sell(i, p["qty"], eb.open, f"{name[d]} stop order {p['etf_stop']:.2f} (gap, at the open)")
                pos = None
            elif eb.low <= p["etf_stop"]:
                sell(i, p["qty"], p["etf_stop"], f"{name[d]} stop order {p['etf_stop']:.2f}")
                pos = None
            elif not a.etf_hard_only and spy_gap:
                sell(i, p["qty"], eb.open, f"SPY opened beyond hard stop {p['hard']:.2f}")
                pos = None
            elif not a.etf_hard_only and spy_hit:
                sell(i, p["qty"], etf_px(d, i, p["hard"]), f"SPY touched hard stop {p['hard']:.2f} (market sell)")
                pos = None
            else:
                if not p["t1hit"] and ((b.high >= p["t1"]) if d == 1 else (b.low <= p["t1"])):
                    q = p["qty"] // 2
                    sell(i, q, etf_px(d, i, p["t1"]), f"T1 {p['t1']:.2f} (half)")
                    p["qty"] -= q
                    p["t1hit"] = True
                if (b.high >= p["t2"]) if d == 1 else (b.low <= p["t2"]):
                    sell(i, p["qty"], etf_px(d, i, p["t2"]), f"T2 {p['t2']:.2f}")
                    pos = None
                elif close_stop:
                    sell(i, p["qty"], etf_px(d, i, b.close, "close"), f"close {b.close:.2f} beyond stop {p['stop']:.2f}")
                    pos = None
                elif not p["t1hit"] and p["k"] and i - p["i"] >= p["k"]:
                    sell(i, p["qty"], etf_px(d, i, b.close, "close"), f"time stop ({p['k']} bars)")
                    pos = None

        r = SwingFRVP(cfg).run(spy[: i + 1])          # the live signal at this close, point-in-time
        if not r.live_dir:
            continue
        d, e = r.live_dir, r.live_entry
        sig = f"{'BUY' if d == 1 else 'SELL'} ({r.live_why}) SPY {e:.2f}"
        if pos and pos["d"] == d:
            log.append((b.time.date(), "ignored (same direction)", sig, 0.0))
            continue
        if abs(r.live_t1 - e) / e < 0.01:
            log.append((b.time.date(), "skipped (T1 < 1%)", sig, 0.0))
            continue
        kind = "close" if abs(e - b.close) < 1e-9 else ("open" if abs(e - b.open) < 1e-9 else None)
        if pos:
            sell(i, pos["qty"], etf_px(pos["d"], i, e, kind), "flip")
            pos = None
        fill = etf_px(d, i, e, kind)
        qty = math.floor(cash / fill)
        cash -= qty * fill
        hard = e + (r.live_stop - e) * cfg.hard_mult
        etf_stop = round(fill * (1 + LEVERAGE * d * (hard - e) / e), 2)   # deploy/executor.py etf_stop_price
        pos = dict(d=d, i=i, qty=qty, fill=fill, t1=r.live_t1, t2=r.live_t2, stop=r.live_stop, hard=hard, etf_stop=etf_stop,
                   k=t1_within(r.t1_bars, 0.8) or 0, t1hit=False)
        log.append((b.time.date(), f"BUY {qty} {name[d]} @ {fill:.2f}",
                    sig + f" | T1 {r.live_t1:.2f} T2 {r.live_t2:.2f} stop {r.live_stop:.2f} hard {hard:.2f} "
                    f"time stop {pos['k'] or '-'} | {name[d]} stop order {etf_stop:.2f}", 0.0))

    last, first = spy[-1], spy[idx[0]]
    print(f"{a.ticker} account backtest from {first.time.date()} to {last.time.date()}, "
          f"{a.cash:,.0f} all in, point-in-time signals after {a.warmup} warm-up bars\n")
    for dt, act, why, pnl in log:
        print(f"{dt}  {act:28s} {('%+9.2f' % pnl) if pnl else ' ' * 9}  {why}")
    held = pos["qty"] * etf[pos["d"]][last.time.date()].close if pos else 0.0
    eq = cash + held
    closed = [x[3] for x in log if x[1].startswith("SELL")]
    print(f"\nOpen at {last.time.date()}: " + (f"{pos['qty']} {name[pos['d']]} @ {pos['fill']:.2f}, "
                                                f"last {etf[pos['d']][last.time.date()].close:.2f}" if pos else "none"))
    print(f"Equity {eq:,.2f}  ({(eq / a.cash - 1) * 100:+.2f}%)   entries {sum(1 for x in log if x[1].startswith('BUY'))}, "
          f"closing fills {len(closed)} ({sum(1 for x in closed if x > 0)} with a gain)")
    so = etf[1]
    print(f"Buy & hold {a.ticker} {(last.close / first.open - 1) * 100:+.2f}%,  {ETF_BUY} "
          f"{(so[last.time.date()].close / so[first.time.date()].open - 1) * 100:+.2f}%  (from the first open)")
    print("Fills off the open/close are approximate (2x from the previous close); no slippage or commission.")
    bad = []
    for j in idx[1:]:
        b, pb = spy[j], spy[j - 1]
        day, pday = b.time.date(), pb.time.date()
        if any(day not in etf[k] or pday not in etf[k] for k in (1, -1)):
            continue
        for what, x in (("low", b.low), ("high", b.high)):
            imp = []
            for k in (1, -1):
                eb, ep = etf[k][day], etf[k][pday].close
                ex = (eb.low if what == "low" else eb.high) if k == 1 else (eb.high if what == "low" else eb.low)
                imp.append(pb.close * (1 + (ex / ep - 1) / (LEVERAGE * k)))
            if all(abs(x / y - 1) > 0.005 for y in imp):
                bad.append(f"  {day} {a.ticker} {what} {x:.2f}: {ETF_BUY} implies {imp[0]:.2f}, {ETF_SELL} {imp[1]:.2f}")
    if bad:
        print(f"\nSuspect {a.ticker} prints (beyond what both ETFs imply by > 0.5%):")
        print("\n".join(bad))


if __name__ == "__main__":
    main()
