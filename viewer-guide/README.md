# Viewer Prompt, Strategy Card, and Verification Checklist

> **License:** CC BY 4.0 (you may copy, adapt, and share with attribution).  
> **Disclosure:** SecondSight is our product, so we have an interest in it.  
> **Disclaimer:** Education only — facts, not advice. Not financial advice. Backtest fills are estimated from candles. Passing does not promise future profit. Nothing here connects to live or automated trading.

---

## 1. Prompts

### Prompt 1: Build the rules
Copy and paste this prompt into Claude after connecting SecondSight. Replace the `<...>` placeholders with your own choices.

```text
Help me turn market information into trading rules that I can test. This is for education. Don't tell me to buy or sell, and don't promise or predict profit.

My choices:
- Market: <market>
- How often to check the rules: <timeframe>
- Information to use: <information>
- Why I chose it: <reason>
- Directions allowed: <long only, or long and short>
- Most risk I'll allow: <position size, leverage, and loss limits>

First, read SecondSight's strategy format guide. If you can't read it, say so and stop. Don't guess the names of blocks or settings. If the format can't use my information, name what's missing and stop. Don't swap in something else.

Write rules that cover all five of these:
1. Information to use: what each value is, how it's calculated, and when it's known.
2. When to get in: exact conditions, using only information known at that time.
3. When to get out: exact conditions, including any time limit.
4. How much risk to allow: the exact position size, leverage, and loss limits. Stay within my limits.
5. When not to trade: exact conditions, including what to do when data is missing or there isn't enough history. If the format would still let a trade through, say so clearly.

Use as few settings as you can. Two people following the rules should make the same trades. If one of my choices is blank or unclear, ask me about it before writing the rules.

Then give me:
A. The five rules in plain English.
B. The same rules as a complete SecondSight strategy file.
C. Anything in A that the file can't do exactly.

Don't run the format check yet. Don't run a backtest, start paper trading, save anything to my account, or place an order.
```

### Prompt 2: Make unclear rules clearer (only if needed)

```text
Two people could follow this rule and make different trades: <rule>
Make only this rule clearer, and don't change its purpose. Show the old rule, the new rule, and the updated strategy file. Don't run any checks or tests yet.
```

### Prompt 3: Run the format check

```text
Use SecondSight to run only the format check on this exact strategy file: <strategy file>
Show me the full result, including any warnings. If there are format errors, show each one with the smallest change that would fix it. Don't make a change until I agree. Tell me if a change would affect what the rules do. Don't run a backtest, start paper trading, save anything to my account, or place an order.
```

**Passing only means the tool can read the rules. It does not mean the rules are good.**

---

## 2. Episode 1 Demo Record (Separate Chat — Not Part of the A/B Comparison)

Recorded on **2026-12-09 UTC**, after locking `rules-1` (`2026-12-09T01:49:04Z`, Bitcoin block `#979360`).

### Exact Prompt 1 sent (only `<...>` blanks filled)
```text
Help me turn market information into trading rules that I can test. This is for education. Don't tell me to buy or sell, and don't promise or predict profit.

My choices:
- Market: ETH perpetual futures on Hyperliquid (ETH)
- How often to check the rules: 4 hours (4h)
- Information to use: ETH 4-hour price and volume candles (close price moving-average trend and volume ratio)
- Why I chose it: Price trend confirmed by above-average volume is simple to explain in plain English, and every input comes directly from standard candles.
- Directions allowed: Long only (long_flat)
- Most risk I'll allow: Maximum 1x target exposure, 15% maximum drawdown stop, no leverage above 1x.

First, read SecondSight's strategy format guide. If you can't read it, say so and stop. Don't guess the names of blocks or settings. If the format can't use my information, name what's missing and stop. Don't swap in something else.

Write rules that cover all five of these:
1. Information to use: what each value is, how it's calculated, and when it's known.
2. When to get in: exact conditions, using only information known at that time.
3. When to get out: exact conditions, including any time limit.
4. How much risk to allow: the exact position size, leverage, and loss limits. Stay within my limits.
5. When not to trade: exact conditions, including what to do when data is missing or there isn't enough history. If the format would still let a trade through, say so clearly.

Use as few settings as you can. Two people following the rules should make the same trades. If one of my choices is blank or unclear, ask me about it before writing the rules.

Then give me:
A. The five rules in plain English.
B. The same rules as a complete SecondSight strategy file.
C. Anything in A that the file can't do exactly.

Don't run the format check yet. Don't run a backtest, start paper trading, save anything to my account, or place an order.
```

### Every follow-up message sent in that demo chat (in order)
1. **Answering Claude's 6 clarifying questions** (Claude paused before writing the rules because moving-average lengths, volume threshold, time limit, and daily loss stop were not yet specified):
   > 1. Moving averages: SMA, fast = 20, slow = 50 (in 4h bars).  
   > 2. Volume ratio: n = 20 prior 4h bars, threshold > 1.2, checked at entry only.  
   > 3. Exit and time limit: exit when fast SMA drops below slow SMA, OR after a maximum hold time of 120 hours (30 bars), whichever comes first. No separate take-profit or per-trade stop-loss.  
   > 4. Daily loss stop: 5% (0.05).  
   > 5. `min_liq_distance`: 0.5 (50%); leave `funding_flip_exit` off.  
   > 6. Sizing: `fixed_notional` with `fraction = 1.0` (1x equity while signal is on).
2. **Prompt 3 (Format check):** Found 1 format error (`id` required `'owner/name'` format) and 0 warnings.
3. **Smallest-fix approval & re-check:** Changed only `id` from `eth-4h-sma-trend-volume-long` to `demo/eth-4h-sma-trend-volume-long` (no change to trading logic) and re-ran format check only → **`valid: true`, 0 errors, 0 warnings** (`decides at every 4h bar open; warm-up 50 4h bars, about 8.3 days`). No backtest, paper trade, save, or order was run.

---

## 3. One-Page Strategy Card

Fill in the first six rows as you build. Fill in the test rows **before** you see any backtest results.

| Item | Your Answer |
|---|---|
| Market and timeframe | `<fill in>` |
| Information, and why you chose it | `<fill in>` |
| When to get in | `<fill in>` |
| When to get out | `<fill in>` |
| How much risk to allow | `<fill in>` |
| When not to trade | `<fill in>` |
| **Test:** lowest return after costs that passes | `<fill in>` |
| **Test:** largest drawdown allowed (one account value a day at 00:00 UTC, starting from the value at the split) | `<fill in>` |
| **Test:** minimum trades (positions that start and end in the new period), and what happens if there are fewer (pass, fail, or undecided) | `<fill in>` |
| **Test:** starting balance and costs | `<fill in>` |
| **Test:** how the start will be set, how long the new period will last, and when you'll test | `<fill in>` |
| **Test:** how much missing data is too much, and what happens then | `<fill in>` |
| Lock time (UTC) | `<fill in>` |
| Status | `Not locked` / `Locked, not yet checked` / `Checked` |

---

## 4. Six-Step Verification Checklist

1. **Save your rules and prompt.** Save the plain-English rules, the exact strategy file, every prompt and follow-up message, and the Claude model and settings you used.
2. **Before you see any results, finish the test rows on your card.** Choose your pass mark and new-data period. Decide what happens if there are too few trades or if data is missing.
3. **Record the lock time in UTC.** Save a copy with a date and time you can verify later. Set the start of the new period no earlier than the lock time.
4. **Wait for new data, and don't change anything.** Don't look at results along the way. If you change the rules or the test, lock the new version and start a new period. Keep the old version.
5. **When the period ends, test once.** If your rules need past values, start the backtest early enough before the lock time and request `detail: "full"`. Separate the new period using `equity_daily` (starting from the `00:00 UTC` equity value on your split date, not the day before) to compute net return and maximum drawdown, and count closed positions from `fill_list` that both open and close inside the new period (verify `fill_list_truncated` is `false`). Do not use the full-period total. SecondSight also reports the last 30% of days separately, which may not match your split date — check the split date first.
6. **Keep the result, pass or fail.** Save the full result, trade count, any missing data, and the backtest start, split, and end times. If you can't calculate or confirm something, write that down.

### Important Details to Keep in Mind
- **Product disclosure:** SecondSight is our product, so we have an interest in it.
- **Carry-over state:** Open positions and loss-limit state can carry over from before the split. If `max_drawdown_stop` triggers before the new period, the strategy stays flat during the new period.
- **Counting trades:** For each coin, count a trade when a position both starts and ends inside the new period (`flip` ends one position and starts another; ignore `add` and `reduce`). Report positions that started earlier or remain open at the end separately. Include all new-period PnL in return and drawdown.
- **Daily drawdown:** Maximum drawdown uses one value per day at `00:00 UTC` starting at the split, so it can miss larger intraday drops.
- **Open-interest history rule:** In SecondSight's `funding_oi_crowding` block, the open-interest condition does not block trades when data is missing or history is insufficient. Never claim open interest filtered trades unless you confirm it operated.
- **Free limits (checked 2026-12-09 UTC):** Free tier includes market/derivatives data, format validation, and **5 backtest runs per day over the last 365 days** (`30` API calls/min). Backtests can take a while — allow time for them.
- **Simulation disclaimer:** Backtest fills are estimated from candles. A pass does not promise future profit. Nothing here connects to live or automated trading.

---

## 5. Try Different Information

1. Change one kind of information. Keep the market, timeframe, risk limits, costs, and pass mark the same.
2. Write your test rules before you build or run anything. Then build new rules in a new chat.
3. Lock the new rules. Use only data created after the new lock time, and never reuse an earlier test period as new data.
4. To compare two approaches, set comparison rules first and test both on the same new period. Remember that tools and blocks may differ alongside data, and one strategy per setup is not enough to prove which information is better.
