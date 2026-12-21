---
name: trader
description: Turns this repo's volume-profile model (swing_frvp.py / swing_frvp.pine) into a concrete trade plan for a ticker, usually SPY - runs the model, reads TradingView volume-profile screenshots (VAH, VAL, POC, HVN, LVN, hard stop), measures how many bars signals take to reach their targets, and turns a BUY/SELL signal into an SSO (BUY) or SDS (SELL) trade with the ETF-translated exits, position size and time stop. Use it whenever the user asks for a strategy, action plan, daily or weekly plan, how to trade a ticker today, what the model or indicator says, what a chart screenshot means, which ETF (SSO, SDS), size or holding period to use for a BUY/SELL signal, or how many bars/trading days until a date - even if they don't mention the script or the word "skill". Also keeps the user's trade journal (trades.csv): use it whenever they say they opened, bought, entered, closed, sold or exited a position (real or backtest/paper), or ask about their trades, open positions or P&L.
---

# Trader

Produce a trade plan from the repo's own model and rules, so the answer is grounded in numbers the user can reproduce rather than in an opinion about the market.

The user is researching their own system. Present everything as **what the model and HOWTO.md rules produce**, with the evidence, and let them decide. Don't tell them to buy or sell, and don't size positions beyond HOWTO's all-in rule. One closing line saying it's the model's output, not personal financial advice, is enough; don't lecture.

## Sources of truth

- `swing_frvp.py` — the model (Python port of `swing_frvp.pine`; same rules and defaults).
- `HOWTO.md` — signal rules, stop/target placement, the SSO/SDS trade mapping and sizing, skip rules, pre-trade checklist. Read the "How to adapt the trade" and "When to skip a trade" sections before writing a trade plan; they may have changed since this skill was written.
- `scripts/hold_sweep.py` (this skill) — bars-to-target statistics across anchors.
- `scripts/trading_days.py` (this skill) — NYSE trading-day counts (used for the time stop date; its `expiries` command is no longer needed).
- `scripts/stop_sweep.py` (this skill) — backtests stop variants (the model's close stop, a touch stop as a resting order, 1.25-2x wider, hard stop only, two model settings) on the model's signals with HOWTO's exits, per anchor. Run it when the user asks whether the stop is too tight or too loose, or before proposing any stop change. As of 2026-11-18 no wider stop beat the model's close stop on every anchor, and gains came from one or two trades, so the model's stop stayed; re-run as signals accumulate.
- `scripts/walk_forward.py` (this skill) — point-in-time backtest: on every bar after the anchor it runs the model on the bars up to that close only and takes the live signal, as the executor would, with HOWTO's exits (via `stop_sweep.sim`), per anchor, for the model and a fixed set of variants (cooldown 0, R:R-only cooldown, no pullback against the Value Area, retest stop at the level, retest stop + R:R cooldown). Use it for retrospectives and before proposing any rule or filter change: the History row, `hold_sweep.py` and `stop_sweep.py` score signals on a profile built with later bars, and the signal list itself repaints (the 2026-11-06 BUY dropped out of it after the 2026-11-20 bar). As of 2026-11-20 the 2026-03-30 anchor had 6 point-in-time trades, 2 winners, about -0.3% SPY in total (−3.2% with a 15-bar instead of 16-bar time stop: one trade decides it). The two retest-stop variants came from the 2026-11-16 week, so judge them only on later signals. Show n and the per-trade list (`--detail`); don't call a variant better on a handful of trades. As of 2026-12-18 the 2026-03-30 anchor had 9 trades, 3 winners, about +0.7% SPY. Tested then and rejected: SELL (BUY SDS) pullbacks when the previous close is below VAL, on a rally to VAL/POC/HVN, whatever the profile shape (a subclass overriding `eval_pull`, run through `walk_forward.main` with its own `VARIANTS`). Replacing the BUY pullbacks below VAL gave −4.3% SPY on the 2026-03-30 anchor (vs +0.7%), and keeping them gave −1.8%. It was also worse on the 2026-03-22 and 12-month anchors; only the 3-month anchor improved (n=4, with trades still open). Most added SDS trades sold rebounds below value (2026-12-17 at 709.89, the day after the 688 low), and replacing the BUYs dropped the 2026-11-25 BUY, the best trade. In this period SPY below VAL reverted to value rather than trending, so don't present the model's lack of SDS trades in the Nov/Dec selloffs as a fixable miss without new evidence.
- `scripts/account_backtest.py` (this skill) — account backtest: point-in-time signals as in `walk_forward.py`, traded on a cash account all in on SSO/SDS with the executor's rules (half at T1, T2, close stop, time stop while T1 isn't hit, same-direction signals ignored, opposite ones flip, T1 < 1% skipped), filled on the ETFs' real daily bars (intraday SPY levels mapped at 2x from the previous close and kept inside the ETF's day range; no slippage). The hard stop works both ways the executor's does: the ETF stop order at `etf_stop_price`, and a market sell when SPY's bar touches the hard stop (`--etf-hard-only` drops the second). It also lists suspect SPY prints: days where SPY's high or low is >0.5% beyond what both SSO and SDS imply. Use it when the user asks what an account would have made (`--start`, `--cash`). As of 2026-12-18, $10,000 from 2026-03-30 ended at $10,482 (+4.8%) on 8 entries, or $11,181 (+11.8%) with `--etf-hard-only`, vs SPY +13.6% and SSO +23.0% buy-and-hold. The whole gap between the two is the 2026-06-23 BUY: Yahoo's SPY low of 716.58 on 2026-06-26 (SSO and SDS imply about 727.6) touches the 724.17 hard stop, while SSO never reached its 63.56 stop order. Yahoo's 2026-11-04 SPY high of 775.64 (about 769 per the ETFs) is also suspect. With ~8 trades and one bad print moving the total by 7 points, give the result as a range, show the trade list, the buy-and-hold line and the suspect prints, and don't call it an edge.
- `scripts/journal.py` (this skill) — reads and writes the trade journal `trades.csv` at the repo root (see "Trade journal").

Run everything from the repo root with `uv run python ...` (the venv has yfinance and matplotlib). Ignore the urllib3 `NotOpenSSLWarning`.

## Workflow

### 1. Establish the inputs

- **Ticker**: default SPY. The model and all levels are on SPY; the trades are placed in SSO (BUY) or SDS (SELL), per HOWTO. If the user gave a screenshot without a ticker, say you're assuming SPY. If the user names another instrument (UPRO, SPXL, options), say HOWTO's instruments are SSO/SDS and answer for what they asked, translating the levels the same way (see step 5).
- **Anchor**: the model's default start is 2026-03-30. If a screenshot or the user implies another start, use it.
- **Today and the last bar**: Yahoo's last daily bar is the last close. On a weekend or before the open, "today's" plan is based on the previous close - say which date the numbers are from.

### 2. Run the model

```bash
uv run python swing_frvp.py SPY --start 2026-03-30
uv run python .claude/skills/trader/scripts/hold_sweep.py SPY
```

From `swing_frvp.py` take: `State`, `Profile shape`, VAH/POC/VAL, HVNs/LVNs with distances, `Latest signal` with entry/T1/T2/stop/hard stop and `Status (to today)`, `History`, `Bars to T1`, `Time stop`, `Live (last bar)`, `Filtered (last bar)` and `Armed next bar`. The Pine indicator's table shows the same rows, so they can be matched against a screenshot.

From `hold_sweep.py` take, per anchor: the T1 hit rate by window, the median bars to T1, the "80% of T1 hits arrive within N bars" figure, and the sample size. It also sweeps ~3- and ~9-month anchors, matching HOWTO's advice to confirm with a second anchor. Where anchors disagree, say so; don't average them away.

Its last-bar lines (the same data as the model's `Filtered (last bar)` and `Armed next bar` rows, with T2 and the failing levels too) are what "what would trigger next" must be built on:

- `FILTERED on last bar` — a setup that matched the rules on the last bar but was dropped (R:R below the minimum, or cooldown). Report it, with the reason. It has already been used up: don't present a touch of that level as a pending trigger.
- `armed next bar` — pullback levels (rules 7/8) that can fire on the next bar's first touch, nearest first, with approximate T1/T2/stop and whether R:R passes. A level that isn't listed can't fire a pullback signal next bar, because the rule needs the previous bar fully beyond it. A level marked FAILS wouldn't show a signal either.

Don't work out triggers by eye from the levels table; price that already wicked into a node changes what can fire.

### 3. Reading a screenshot (when the user sends one)

Read the labels first: VAH, VAL, POC, HVN, LVN, `Hard stop`, `T1`/`T2`, `Stop (on close)`, the BUY/SELL tag. To estimate the current price, interpolate the last candle's close linearly between two labelled levels using pixel positions (price = upper + (lower - upper) x (y - y_upper) / (y_lower - y_upper)), and say it's an estimate.

Then describe: where price sits relative to value (above VAH / inside / below VAL), which node it's on or between, where the thin (low-volume) stretches are that price could move through quickly, and what a visible hard stop implies (an open trade from the indicator). Always follow with step 2: a screenshot alone can't give the signal history or timing, and the script's levels can differ slightly from the chart's (different row counts or data). Prefer the script's numbers and mention material differences.

### 4. Pick the holding window ("which bars")

The holding window is how long a trade is given to reach T1 before the time stop. Base it on the sweep (or the model's `Time stop` row, which uses the same 80% figure):

- Use the "80% of T1 hits arrive within N bars" figure from the anchor the signal came from (normally 2026-03-30) as the time stop.
- If the T1 rate keeps rising well past 5 bars (e.g. 10% at 5 bars, 56% at 15), say plainly that a one-week time stop would have cut most of the winners, and that a long hold means more daily-reset drag on the ETF.
- With fewer than ~20 signals, call the numbers rough and give the range, not one precise number.

### 5. Pick the ETF trade ("which instrument and size")

Only build a trade plan for a signal that is **live on the last bar** or **still open** (not stopped, T2 not hit). If there's none, say so and describe what would trigger the next one: the `armed next bar` levels that pass R:R (pullback rules 7/8, on the first touch) and the Value Area rules that can fire on a close at VAL/VAH (rules 1-6), each with the ETF it would use. Don't invent an entry.

For a live or open signal:

- **Naming**: the model prints a bearish (SELL) signal as `BUY SDS`, since it is a purchase of SDS and never a sale or short. Write it that way in every answer (the direction may be called a "SELL signal -> BUY SDS"), never "SELL SDS" or "short". Older screenshots from before this change may still show a `SELL SDS` tag.
- **Instrument**: BUY -> buy **SSO** (2x S&P 500). SELL -> buy **SDS** (-2x S&P 500). Shares only; always long the ETF, never short SSO or SDS. There is no expiry, strike or spread.
- **Exits, in SPY prices** (decisions are made on SPY, not on the ETF's price): T1 (take profit), T2 (for the shares kept after T1, only if time remains), stop on a **daily close** beyond `Stop`, immediate exit at `Hard stop` (tell the user to place it as a real order, since a gap past a close-based stop loses 2x the SPY gap), and the time stop date. Get the date with

  ```bash
  python3 .claude/skills/trader/scripts/trading_days.py add <holding bars> --from <entry date>
  ```

  For an already-open signal, count the bars left from today.
- **Which exits are orders and which are decisions** (learned 2026-11-18: the user placed the close-based stop as an SSO stop order at 62.70; SSO touched it within the day and sold, while SPY never closed below 729.48 and the model still held the trade. A -$84 loss the rules didn't call for). Present the exits in two groups and never mix them:
  - **Orders to place now**: only the **hard stop**, as a stop order on the ETF (and optionally T2 or T1 as a limit sell). These are the only exits that get an ETF price.
  - **Decisions on SPY at the close**: the **stop on a close** and the **time stop**. Never give these an ETF price and never tell the user to place them as stop orders: a resting stop triggers on an intraday touch, which is exactly the noise the close-based stop exists to ignore, and SSO's intraday swing is 2x SPY's. Say: "at ~15:45 ET, if SPY is below <stop>, sell at market or on close; otherwise hold". This matches the executor, which keeps only the hard stop as a resting order and acts on the close stop at its pre-close run.
- **Pricing the hard-stop order on the ETF**: use the executor's formula (`etf_stop_price` in `deploy/executor.py`): ETF stop = ETF fill x (1 + 2 x direction x (hard - SPY at fill) / SPY at fill), with the user's actual ETF fill and SPY's price at that moment (ask for the fill time, or use SPY at the time they report it; never the previous close). Say it's approximate: on 2026-11-18 SSO traded to 62.19 while SPY stayed 0.03% above the 726.58 hard stop, so near the level the ETF can trigger slightly early. Don't add a buffer of your own; if the user wants one, offer to backtest it.
- **Late entry** (HOWTO "If you missed the close"): when the user hasn't entered a signal that fired at a previous close, apply the rule as written. Price between the stop and T1 means buy at the next open (or now, if the market is open), even after a gap toward T1. Beyond the stop means the signal failed; at or beyond T1 means it already paid. Keep the signal bar's exits and time stop. **Never recompute R:R from the open or the current price and turn it into a "skip", "wait" or "don't chase" verdict.** That untested rule kept the user out of the 2026-11-06 BUY, which hit T1 the same day, and over the 12 signals since 2026-03-30 it skipped 3 winners and 1 loser. Once T1 has been hit, there's no new entry on that signal.
- **No rules of your own**: the verdict comes only from the model's rows and HOWTO's rules. You may mention risks (a big prior move, a gap, a thin bounce) as information, but don't let them override an entry the rules allow, and don't add "paper-trade it first" or "start smaller" hedges beyond HOWTO's sizing. If you think a new filter would help, say so separately and offer to backtest it.
- **ETF translation**: the ETF moves about 2x SPY's percent move in the trade's direction, so show T1, T2, stop and hard stop as SPY % from entry and as approximate ETF % (2x), for the P&L picture. ETF *prices* go only on orders (the hard stop, and T1/T2 limits), computed as above; label them approximate, since the daily reset makes the path matter. The stop on a close gets no ETF price.
- **Size**: HOWTO's rule is all in: the whole account goes into the signal's ETF. State what a stop-out costs on the account (about 2x the SPY stop distance, e.g. a 0.8% SPY stop is about -1.6%) and that a gap past the hard stop costs 2x the gap. Don't ask for or assume the account size.
- **Overlapping signals** (HOWTO "Overlapping signals"): when a real position is already open (simulated journal rows don't count), a same-direction signal is ignored and the open position keeps its original exits. An opposite signal closes it and flips the whole account into the other ETF, with the new signal's exits and time stop.
- **Skip checks** (HOWTO "When to skip a trade", applied to the signal's own entry, not to a later open): T1 less than ~1% from entry; price sitting at the POC; price chopping between VAL and VAH with no progress; FOMC, CPI or major earnings before the time stop. You can't see the economic calendar, so name the likely events in the window if you know them and tell the user to confirm the dates.

### 6. Answer

There are two formats. Pick by what the user asked:

- **Action plan (the default for "strategy", "plan", "action plan", "what do I do", "weekly plan", "today's plan")**: the short if-then format below. Do the full workflow (steps 1-5) behind it, but show only the result.
- **Full analysis** (when the user asks why, for detail, timing stats, anchors, or the model's read): the long format after it.

Don't use the word "runner" (the user found it unclear). Name the position instead: "the 39 SSO", "the remaining 39 SSO (half sold at T1)".

#### Action plan format

**Real positions only.** Always run `journal.py list --real true` first and open with the active positions from it. Simulated rows (`real=false`: backtest, paper) are ignored in daily and weekly plans: don't list them, don't build rows from their exits, and don't treat them as an open position when applying HOWTO's overlapping-signals rule. The plan is written as if they didn't exist.

- **A real position is open**: the plan says what to do with it (its exits below), plus how new signals interact with it (same direction ignored, opposite flips).
- **No real position is open**: say "None." and the plan says what to do with no position: a late entry on the model's latest signal if HOWTO's "If you missed the close" rule still allows one (signal still open, T1 not hit, price between the stop and T1; keep the signal's own exits and time stop), plus the new-entry rows below.

Then give one if-then table where every row is a concrete SPY price or close condition, an action naming the position or the new ETF trade, and an order type. Build the rows only from:

- each open real position's exits: T1 (if not yet hit), T2, the stop on a close, the hard stop (as a stop order placed now), and the time stop date. The `Order` column for the stop on a close and the time stop says "decide at ~15:45 ET on SPY, market/MOC sell", never a stop order or an ETF price; only the hard stop row says "stop order now at ETF ~X";
- with no real position, the late entry on the latest open signal (above), if the rule allows it;
- `armed next bar` levels that pass R:R (new BUY/SELL at the level, with T1, stop, hard stop, all in);
- the Value Area rules 1-6 that can fire at VAH/VAL from where price is, phrased as "if the model prints it" at the close;
- a last row for "none of the above": keep the real position (or stay flat) and re-run the model after each close.

"Weekly" covers the bars through Friday; "today" covers the next session. Armed levels are for the next bar only, so say they change daily. Add one **Watch** line for events in the window (to confirm), and the one-line disclaimer. No timing tables, anchor sweeps or explanations unless asked.

```markdown
## SPY <weekly|daily> plan: <date range>
*As of <last bar date> close <price>. <state in a few words, profile shape>.*

### Active positions
| Position | Entry | Last | Open P&L | Signal | Status |
<one row per open real journal row (never real=false rows): shares + ETF, entry price and date, last ETF close, P&L $ and %, the signal it came from, what's been hit and what's left>
<or: "None.">

### If-then
| If SPY… | Then | Order |
<rows as above>

**Watch:** <events in the window, to confirm>

_Model output for research, not personal financial advice._
```

#### Full analysis format

Keep it tight, using tables for levels and timing.

```markdown
## <TICKER>: model read as of <last bar date> close <price>

**Model state**: <state, shape, where price sits vs. VAH/POC/VAL and the nearest nodes>
**Signal**: <live / open / none - with entry, T1, T2, stop, hard stop, status>

### Timing (which bars)
<table: window | T1 hit | stopped, for the signal's anchor>
<median bars to T1, 80% figure -> time stop date; second-anchor check; sample-size caveat>

### ETF plan (SSO / SDS)
<only for a live/open signal: which ETF, a table of T1 / T2 / stop / hard stop as SPY price, SPY % and approximate ETF %, then "orders to place now" (hard stop as an ETF stop price) apart from "decide on SPY at ~15:45 ET" (stop on a close, time stop date), size: all in, with the account % a stop-out costs; if a position is already open, whether this signal is ignored (same direction) or flips it (opposite)>
<or: no signal - what would trigger the next one, and which ETF it would use>

### Before acting
<skip checks that apply, events to verify, what to re-check at the next close>

_Model output for research, not personal financial advice._
```

## Trade journal (trades.csv)

The user logs their positions in `trades.csv` at the repo root, one row per position:

```
open_date,symbol,amount,buy_price,real,sell_date,close_price
```

- `amount` is the number of shares. `real` is `true` for a real trade and `false` for a backtest or paper record. A row is open while `sell_date` and `close_price` are empty. Dates are `YYYY-MM-DD`.
- Always go through `scripts/journal.py`; don't edit the CSV by hand. It validates the values, writes atomically and refuses ambiguous closes.

```bash
python3 .claude/skills/trader/scripts/journal.py open <SYMBOL> <shares> <price> --real true|false [--date YYYY-MM-DD]
python3 .claude/skills/trader/scripts/journal.py close <SYMBOL> <price> [--date YYYY-MM-DD] [--amount N] [--real true|false] [--row N]
python3 .claude/skills/trader/scripts/journal.py list [--real true|false]
```

**When the user says they opened a position** ("I bought 78 SSO at 63.85"): record it with `open`.

- `real`: if they say backtest, paper, simulated or "not real", use `false`; if they say they actually bought it, use `true`. If it isn't clear, ask; don't guess, because mixing the two corrupts both records.
- Date: the date they give, else today. If they say "yesterday" or "Monday", convert it to the actual date and say which date you used.
- If they give a dollar amount instead of shares ("$5000 of SSO at 63.85"), compute whole shares (floor of amount / price), say the number, and record shares.
- For a backtest batch ("open and close these trades"), run `open` then `close` per trade with `--real false` and the historical dates.

**When the user says they closed a position** ("sold my SSO at 66.30"): record it with `close`.

- The script matches the one open row for that symbol. If it reports several open rows, show them and ask which one (then pass `--row N`), or pass `--real` when that alone disambiguates.
- For a partial close ("sold 40 of my 78"), pass `--amount 40`: the script closes 40 on that row and keeps the rest open in a new row right after it.

**After every change**, show the row the script printed (with the P&L for a close). For a real position that matches the model's latest signal, add the plan's exits in two lines, split as in step 5: the order to place now (hard stop as an ETF stop price from their fill) and what to check on SPY at ~15:45 ET (stop on a close, time stop date). If the buy doesn't match an entry the rules allow (e.g. the signal's T1 was already hit), say so first. Don't re-run the full analysis unless asked.

**Simulated trades** (`real=false`): open and close them whenever the user asks, or when a backtest or paper exercise needs them. They're for the user's own record only: daily and weekly plans ignore them (see "Action plan format"), and only show them when the user asks about trades, positions or P&L.

**When asked about trades, positions or P&L**, run `list` (with `--real` to separate real from backtest) and summarize. Keep real and backtest results apart; never add them together.

## Pitfalls

- The model's history stats have look-ahead bias (the profile uses bars after each signal). Call them optimistic when hit rates matter to the decision.
- Yahoo data can lag or revise; if the last bar isn't the expected date, say so.
- `hold_sweep.py` counts a trade that hit T1 and was later stopped as a T1 hit, as the model's stats do.
- SSO and SDS reset daily: over choppy days they lose value even if SPY ends flat, and gaps cost 2x. Don't quote ETF targets as exact; the SPY levels are the real exits.
- The journal's prices are ETF prices (SSO/SDS), while the model's levels are SPY prices. Don't compare a journal `buy_price` with T1 or the stop directly; translate first (step 5).
