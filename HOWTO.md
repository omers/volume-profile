# Trading SPY Signals with SSO and SDS

How to use the **Swing Fixed Range Volume Profile** Pine Script ([swing_frvp.pine](swing_frvp.pine): BUY/SELL signals, Target 1 / Target 2, stop and history stats) to trade swings in the S&P 500. The signals are read on the **SPY** chart, and the trades are placed in two ProShares ETFs:

| Signal | Trade this | What it is |
|---|---|---|
| **BUY** | **SSO** (buy shares) | Ultra S&P 500: 2× the daily move of the S&P 500 |
| **SELL** | **SDS** (buy shares) | UltraShort S&P 500: −2× the daily move of the S&P 500 |

You are always **long** one of the two. A SELL signal means buying SDS, not shorting SSO, and never short SDS. No options, no margin and no shorting are needed. Levels, stops and the time stop are all measured on SPY; the ETF is only how you hold the trade.

To install it: in TradingView open the **Pine Editor**, replace its contents with `swing_frvp.pine`, click **Save**, then **Add to chart** and click the bar where the profile should start. Keep only one copy of the indicator on the chart; an older copy keeps running the old code.

Defaults are set for this plan: start 30 Mar 2026, min reward:risk 1.5, 15 bars per trade for the History stats, each signal followed for up to 40 bars for the `Bars to T1` row, a 3-bar cooldown against opposite signals, table at the bottom left. Stops, targets and the pullback signal follow the book *Volume Profile: The Insider's Guide to Trading* (page numbers below refer to it).

> This is general education, not personal financial advice. SSO and SDS are leveraged, reset daily and lose value in choppy markets; a gap past your stop loses 2× what SPY lost.

## Reading the chart

| On the chart | What it is | What it means |
|---|---|---|
| Histogram next to the price axis (teal = up volume, red = down volume) | Volume traded at each price since the start bar | Long bars = prices the market accepted; short bars = prices it passed through quickly |
| **Thick yellow line**, label `POC` | Point of Control: the price with the most volume | The "fair price". Price is pulled back to it; no edge while sitting on it |
| **Solid blue lines**, labels `VAH` / `VAL`, with light blue shading between | Value Area High / Low: the range holding 70% of the volume | The edges of value. All signals fire at these two lines |
| **Orange dashed lines**, label `HVN` | High-volume nodes: volume peaks | Support/resistance and the usual targets |
| **Gray dotted lines**, label `LVN` | Low-volume nodes inside the Value Area | Thin spots price tends to move through fast |
| Green `BUY SSO` tag under a candle / red `BUY SDS` tag above a candle | A signal on that candle's close, with the ETF to buy (the table's `Latest signal`, `Filtered` and `Armed next bar` rows and the alerts name it too) | Hover over it for the reason, entry, T1, T2, stop, R:R and its result |
| Green zone with `T1` (thick green) and `T2` (dashed green) lines | Reward zone of the latest signal | Where to take profit. Drawn slightly in front of the level, since price often turns just before it |
| Red zone with `Stop (on close)` (thick red) line | Risk zone of the latest signal | Exit if a **daily candle closes** beyond it |
| Dotted red line, `Hard stop` | 1.5× the normal stop distance | Exit **immediately** if price touches it, even mid-day |
| Table, `State` row | Where price is relative to the Value Area | Sets the bias (see below) |
| Table, `Profile shape` row | The histogram's shape: D, P, b or thin | Sets which signals to expect (see below) |
| Table, `Bars to T1` row | How many bars past signals took to reach T1: the median, and the bar by which 80% of the T1 hits had arrived | How long a trade needs. The 80% figure is the time stop |
| Table, `Time stop` row | The 80% figure applied to the latest signal: which bar it's on and how many are left | Exit if T1 isn't reached by then |
| Table, `Filtered (last bar)` row | A setup that matched the rules on the last bar but was dropped (R:R below the minimum, or cooldown) | No trade. The setup is used up: touching the same level next bar does not fire it again |
| Table, `Armed next bar` row | Pullback levels (signals 7–8) the next bar can fire on at the first touch, nearest first, with T1 and R:R | The only levels a pullback signal can come from next bar. A level that isn't listed can't fire one, because the rule needs the previous candle fully beyond it |

### Bias from the `State` row

| State | Price location | Bias | Signals to favor |
|---|---|---|---|
| Above value (teal) | Close above VAH | Uptrend: value is moving up | BUY on a retest of VAH that holds |
| Inside value (gray) | Close between VAL and VAH | Range: price rotates between the edges | BUY near VAL, SELL near VAH, target the POC |
| Below value (red) | Close below VAL | Downtrend: value is moving down | SELL on a retest of VAL that fails |

### Profile shape (book pp. 54–58)

| Shape | How the script detects it | What it means | Signals it allows |
|---|---|---|---|
| **D** (gray) | POC in the middle 20% of the range | Balance: buyers and sellers agree on price | Value Area signals 1–6 only. Buy near VAL, sell near VAH, the POC is the target |
| **P** (teal) | POC in the top 40% of the range | Aggressive buyers, then rotation at the top | Signals 1–6, plus **pullback BUYs** at the POC / HVNs |
| **b** (red) | POC in the bottom 40% of the range | Aggressive sellers, then rotation at the bottom | Signals 1–6, plus **pullback SELLs** at the POC / HVNs |
| **Thin** (teal or red) | The POC row holds less than 2× an average row: no big volume area | A strong trend; the HVNs are the clusters where the trend paused | Signals 1–6, plus pullback signals in the trend's direction |

## Buy and sell rules

Signals 1–6 are checked on the **closed** daily candle and enter at the close. Signals 7–8 enter **at the level, on the first touch**, with no confirmation candle (book pp. 64, 69). When several match, the first one in the table wins.

| # | Signal | Rule (on the signal candle) | How it looks on the chart | Target 1 / Target 2 | Trade |
|---|---|---|---|---|---|
| 1 | **BUY**: Failed breakdown | Previous close was **below VAL**, this candle closes **back above VAL** and is green | A dip under the lower blue line that is reclaimed the next day; green `BUY` tag just above VAL | Next two levels above entry: usually an HVN, then the POC | Buy SSO |
| 2 | **BUY**: Bounce off VAL | The low **touches or pierces VAL**, the close is **above VAL**, green candle | A wick into the lower blue line with the body above it | Next two levels above: HVN, then POC | Buy SSO |
| 3 | **BUY**: Retest of VAH holds | Previous close was **above VAH**, the low **dips to VAH**, the close **stays above VAH**, green candle | After a breakout over the upper blue line, price pulls back to it and bounces; the `State` row shows "Above value" | Next two levels above; if none, 2×ATR and 4×ATR | Buy SSO |
| 4 | **SELL**: Failed breakout | Previous close was **above VAH**, this candle closes **back below VAH** (any color) | A poke over the upper blue line that fails the next day; red `SELL` tag at VAH | Next two levels below: POC or an HVN, then the next HVN | Buy SDS |
| 5 | **SELL**: Rejection at VAH | The high **touches or pierces VAH**, the close is **below VAH**, red candle | An upper wick into the upper blue line with the body below it | Next two levels below: POC / HVN | Buy SDS |
| 6 | **SELL**: Retest of VAL fails | Previous close was **below VAL**, the high **rises to VAL**, the close **stays below VAL**, red candle | After a breakdown under the lower blue line, price rallies back to it and is rejected; the `State` row shows "Below value" | Next two levels below; if none, 2×ATR and 4×ATR | Buy SDS |
| 7 | **BUY**: Pullback to POC / HVN | `Profile shape` is **P or thin uptrend**; the previous candle was fully above the level, and this candle's low **touches** it | Price drops back onto the yellow POC or an orange HVN line from above; `BUY` tag at the touch | Next two levels above | Buy SSO |
| 8 | **SELL**: Pullback to POC / HVN | `Profile shape` is **b or thin downtrend**; the previous candle was fully below the level, and this candle's high **touches** it | Price rallies up into the POC or an HVN from below; `SELL` tag at the touch | Next two levels below | Buy SDS |

Signals 3 and 6 are the book's "support becomes resistance" and "reversal trade" setups (pp. 23, 76). Signals 7 and 8 are its volume accumulation and trend setups (pp. 62–69).

### Stops and targets (book pp. 81, 113–118)

| Item | Rule | On the chart |
|---|---|---|
| **Stop** | Behind the volume zone around the signal's level: walk away from the level until a row has less than 50% of an average Value Area row, then add 0.25×ATR. If the signal candle's low/high is further, use that instead. At least 0.5×ATR from the entry | Thick red `Stop (on close)` line below a BUY / above a SELL |
| **Stop rule** | Exit only when a **daily candle closes** beyond the stop. This avoids stop hunts that wick through and reverse | Watch the candle close, not the wick |
| **Hard stop** | 1.5× the stop distance. Exit at once if touched | Dotted red `Hard stop` line |
| **Targets** | The next volume levels, placed 0.1×ATR **in front of** each level | `T1` / `T2` green lines just before an HVN, POC, VAH or VAL |

To go back to the old behavior, set `Stop placement` to "Signal bar" and `Stop rule` to "Touch".

### Filters applied to every signal

| Filter | Default | Effect |
|---|---|---|
| Target distance | 0.5×ATR | A level closer than this to the entry is skipped as a target (e.g. the POC right next to VAH) |
| Min reward:risk to T1 | 1.5 | The signal is hidden when T1 is less than 1.5× as far as the stop. The book prefers about 1:1 (p. 124); 1.5 leaves room for slippage and spread |
| Cooldown | 3 bars | The signal is hidden when the opposite setup fired in the previous 3 bars (price chopping at a line) |

### Matching a live signal on the chart, step by step

1. Wait for the daily candle to **close**. A tag on an unfinished candle can still disappear.
2. Check the tag's location: a `BUY` should sit at the **lower blue line (VAL)** or just above the **upper blue line (VAH)** after a breakout; a `SELL` at the **upper blue line (VAH)** or just under the lower one after a breakdown.
3. Check the `State` and `Profile shape` rows agree with the signal (see the bias and shape tables). A BUY while "Below value", or a SELL while "Above value", goes against the trend: skip it or size down.
4. Read the plan from the table: `Entry`, `Target 1`, `Target 2`, `Stop` (with its hard stop), `R:R to T1`. The same levels are drawn as the green and red zones.
5. Check T1 is at least ~1% from the entry (see "When to skip a trade").
6. Place the trade (BUY: SSO, SELL: SDS) and write down the exits as **SPY prices**: T1, Stop, Hard stop, and the time stop from the `Time stop` row.
7. Follow it with the `Status (to today)` row: "T1 hit after N bars", "Stopped after N bars", or "Open".

## The main problem: time

SSO and SDS have no expiry, so a slow trade can't expire worthless. Time still costs you in two ways: your money sits in a trade that isn't working, and a daily-reset leveraged ETF loses value in a choppy, sideways market even when SPY ends flat. Being right about the direction isn't enough; the move has to come in a reasonable time.

Many signals take longer than a week to reach their target. On SPY anchored 30 Mar 2026 (10 signals), only 1 in 10 reached T1 within 5 bars, but 6 in 10 did within 15. The winners took a median of 12 bars, and 80% of them arrived within 13. Losing trades were stopped within 3–5 bars. These numbers come from a small, optimistic sample, but the pattern is clear: a trade that survives its first week usually needs 2–3 weeks to pay. The `Time stop` row gives the date to leave if it hasn't.

So first test how long the signals take.

## 1. Check it with the script first

1. Use a **daily** SPY chart, anchored over the last **2–3 months**, with a second copy anchored over 6–12 months for confirmation.
2. **"Max bars per trade (for stats)" is 15** by default, so the History row shows how often T1 was hit **within three weeks**. The `Bars to T1` row shows how long the winners actually took.
3. **"Min reward:risk to Target 1" is 1.5** by default: closer to the book's 1:1 for a higher hit rate, with some room for costs and slippage.
4. Set it to 5 to compare with one week. If T1 is hit often within 15 bars but rarely within 5, expect to hold 2–3 weeks, and plan for the daily-reset drag below.
5. Also try a **4H chart**. Its signals and targets are shorter-term, so they're more likely to resolve within a week and suffer less drag.

The history stats are optimistic, because the profile levels are built from the whole range, including bars that came after each signal. Look for a clear margin, not a borderline result.

## 2. How to adapt the trade

| Item | Suggestion | Why |
|---|---|---|
| **Instrument** | BUY signal: buy **SSO**. SELL signal: buy **SDS**. Shares only | Both are long positions, so there is no short-selling or margin, and no expiry to manage |
| **Entry** | Enter after the signal candle closes (signals 7–8: at the level on the first touch) | The signal is only valid at the close |
| **Late entry** | If you couldn't buy at the signal close, buy at the **next open**, whatever the gap, unless the open is already beyond the stop or at/beyond T1 (see "If you missed the close") | Since 30 Mar 2026, entering at the next open gave up little, while skipping gaps dropped more winners than losers |
| **Exit on target** | Take profit when SPY reaches **T1**. Hold part of the position for T2 only if there's enough time left | The ETF's drag grows while you wait, so don't wait for perfect |
| **Exit on stop** | Exit when a **SPY daily candle closes** beyond the script's stop, or SPY touches the hard stop. Decide on SPY's price, not the ETF's | SPY's price is the actual signal, and the ETF's price is noisy |
| **Time stop** | Exit if SPY hasn't reached T1 by the bar in the `Time stop` row (80% of past T1 hits arrived by then; 13 bars on SPY now) | Past that point most winners would already have paid, and the drag keeps growing |
| **Size** | **All in**: put the whole account into the signal's ETF. A stop-out then costs about 2× the SPY stop distance on the whole account (a 0.8% SPY stop is about −1.6%), and a gap past the hard stop costs 2× the gap | Only one direction is held at a time, so there's no second position to split the account with |
| **Overlapping signals** | Same-direction signal while in a trade: **ignore it**. Keep the position and its original exits (T1, T2, stop, hard stop, time stop). Opposite signal while in a trade: **close the position and flip**. Sell the ETF at that signal's entry, put everything into the other ETF, and use the new signal's exits and time stop | You're already all in that direction, and an opposite signal means the old trade's reason is gone |

### Reading the ETF from SPY

- **Targets and stops in ETF terms:** the ETF moves about 2× SPY's percentage move, in your direction for SSO on a BUY and for SDS on a SELL. T1 at +1.9% in SPY is about +3.8% on the ETF; a stop 0.8% away is about −1.6%. The exact figure differs, because each day resets and the moves compound.
- **Choppy markets cost money:** over several sideways days the ETF falls even if SPY ends where it started. This is the reason for the time stop, and for preferring 4H or shorter holds when you can.
- **Gaps:** the stop works on a daily close, so a gap past it loses 2× the SPY gap. The hard stop is your only protection within the day, so place it as a real order.
- **Only the hard stop is an order:** never place the close-based stop as a stop order on the ETF. A resting stop sells on any intraday touch, and the ETF swings 2× SPY within the day, so it fires on dips that close back above the stop (on 18 Nov 2026 an SSO stop at the close-stop level sold while SPY never closed below it). Check SPY ~15 minutes before the close and sell at market or on close only if it's beyond the stop. For the hard-stop order, convert the SPY level from your actual fill: ETF stop ≈ ETF fill × (1 + 2 × (hard stop − SPY at fill) / SPY at fill) for SSO (minus sign inside for SDS).
- **After a big move:** these ETFs can have wide spreads at the open after a large gap. Use limit orders.
- **SDS and SSO are not the same size:** their prices differ, so compute the share count from the ETF's price, not from SPY's.

### If you missed the close

Value Area signals (1–6) exist only once the daily candle closes, which is late evening outside the US. When you can't buy at the close (market-on-close order or after-hours limit order), apply this rule mechanically at the next session's open:

| SPY at the next open | Action |
|---|---|
| Between the stop and T1 | **Buy at the open**, even if it gapped toward T1 and R:R from the open is below 1.5 |
| Beyond the stop (below it on a BUY, above it on a SELL) | No trade: the signal has failed |
| At or beyond T1 | No trade: the signal has already paid |

- Keep the signal's own exits: T1, T2, stop and hard stop stay the SPY levels from the signal bar, and the time stop is still counted from the signal bar.
- Don't recompute R:R from the open, and don't wait for a pullback that the model hasn't armed. The 1.5 R:R filter applies to the signal bar only.
- **Why:** on the 12 SPY signals since 30 Mar 2026 (same exits, 13-bar time stop), entry at the signal close summed to +13.8% SPY and entry at the next open to +12.7%. Skipping whenever R:R from the open was below 1.5 summed to +10.3%: it skipped four trades, and three of them (09-22, 10-14, 11-06) reached T1. The sample is small and has look-ahead bias, so re-check it as signals accumulate.
- The faster fix is to not miss the close: set the `BUY signal` / `SELL signal` alerts to *Once per bar close* with phone push, or check the live bar ~15 minutes before the close and use a market-on-close order if the setup is already showing.

## 3. When to skip a trade

- **Major events before the time stop:** FOMC meetings, CPI reports and big earnings weeks can cause gaps that skip right past your stop, and the ETF doubles the loss.
- **A chop pattern:** price oscillating between VAL and VAH with no progress for several bars. The daily-reset drag eats a trade that goes nowhere.
- **SPY sitting at the POC:** the price is in balance, with no edge in either direction.
- **T1 less than about 1% from entry:** on a 2× ETF that's about 2%, which is too little to cover slippage and spread.

These checks apply to the signal itself (its entry, T1 and stop). A gap at the next open is **not** a reason to skip; follow "If you missed the close".

## 4. A realistic approach

1. Run the script on SPY for a few weeks and write down each signal. Track whether **SPY reached T1 within the time stop**, and what SSO or SDS would have done over the same days.
2. If the numbers hold up, trade it all in (see **Size**), one position at a time.
3. Re-check the results after 20–30 real trades.

## 5. Automated trading (Alpaca on AWS Lambda)

[deploy/executor.py](deploy/executor.py) trades these rules on an Alpaca account. It runs as an AWS Lambda function, deployed with Terraform: the module in [deploy/terraform](deploy/terraform), called from [deploy/prod/main.tf](deploy/prod/main.tf), which sets the region and the settings. It runs every 15 minutes from 9:30 to 15:45 New York time on weekdays (the last run, 15:45, is the pre-close run). Each run follows the model on the SPY chart and does the following:

| When | What it does |
|---|---|
| Every run, holding a position | Exits on SPY's price: **hard stop** touched → sell all. **T1** touched → sell half (`T1_FRACTION`) and keep the rest for T2. **T2** touched → sell the rest. A GTC stop order on the ETF, translated from the SPY hard stop (2× SPY's % move), protects the position between runs |
| The run just before the close (within 20 minutes) | **Stop on close**: SPY beyond the stop → sell all. **Time stop**: T1 not reached by the `Time stop` bar → sell all. **Value Area signals 1–6** showing on the day's bar → enter |
| Every run | **Pullback signals 7–8**: the day's bar touched an armed level → enter. **Late entry**: the latest closed-bar signal wasn't entered and is still open → buy if SPY is between its stop and T1 (see "If you missed the close"). A daily close beyond the stop that the pre-close run missed → sell at the next run |

- **Entries** are all in (`ALLOCATION` of the cash, 98% by default) in SSO for a BUY or SDS for a SELL, at market. The executor skips a signal whose T1 is less than 1% from its entry. A same-direction signal is ignored while in a trade; an opposite one closes the position and flips, if it is newer than the held trade's signal. The other skip checks (events, chop, SPY at the POC) and the State/Profile-shape check are not automated: pause the schedule (`enabled = false` in `deploy/prod/main.tf`) around events you want to sit out.
- **State**: the Alpaca account is the only record. Every order the executor sends is tagged `frvp-<signal date>-<B|S>`, and the entry order also stores the signal's SPY exits, so a signal is entered once and keeps the exits it had at entry. A position in SSO/SDS that the executor didn't open is left alone, and no new trade starts while it's held. That includes a position bought after the executor's own trade in that ETF was closed, or one larger than its entry. On its first run the executor may enter the latest signal if it's still open and SPY is between its stop and T1. The executor doesn't write `trades.csv`.
- **Setup**: `deploy/build.sh`, then put the Alpaca keys in the environment (`export TF_VAR_alpaca_api_key_id=...`, `export TF_VAR_alpaca_secret_key=...`) and run `terraform -chdir=deploy/prod init` and `terraform -chdir=deploy/prod apply`. The keys reach the function as environment variables. They are also kept in the Terraform state file, so keep that file private. `dry_run` and `alpaca_paper` are true by default: watch the logs (and `notify_email`) on the paper account before turning off `dry_run` in `deploy/prod/main.tf`, and then before switching to live keys. CloudWatch alarms also email `notify_email` when the function fails in a way it can't report itself (timeout, out of memory, crash, throttle) or doesn't run for a whole market hour. Logs are kept for 7 days.
- **Data**: the bars come from Yahoo, the same as the script. If Yahoo fails or is late, the run fails or uses Alpaca's last SPY trade for the day.

**Every change to the trading logic** (signal rules, filters, targets, stops, the time stop, or the trade rules in this guide) **must also be made in `deploy/executor.py`**, so the automated trades keep following this guide.

## Pre-trade checklist

- [ ] Daily (or 4H) SPY chart, profiles anchored at 2–3 months and 6–12 months
- [ ] Signal confirmed on a closed candle
- [ ] Missed the close? Buy at the next open unless it's beyond the stop or at/beyond T1 (no R:R recheck)
- [ ] R:R to T1 is at least 1.5
- [ ] `Profile shape` agrees with the signal's direction (or is D)
- [ ] T1 is at least ~1% from entry
- [ ] No FOMC / CPI / major event before the time stop
- [ ] Right ETF: BUY → SSO, SELL → SDS (never short either)
- [ ] Already in a trade? Same direction: ignore the signal. Opposite: close it and flip into the other ETF
- [ ] Whole account in the ETF (all in); know that a stop-out costs about 2× the SPY stop distance
- [ ] Exits written down: T1 (SPY price), stop on daily close (SPY price), hard stop (SPY price, placed as an order), time stop (the `Time stop` row)
