# Test Rules: Set A and Set B
**This is a backtest. It uses no real money, exchange account, or live orders. It isn't live paper trading either.** The 10,000 USD balance is simulated. SecondSight is our product, so we have an interest in this test. This is for education only, not trading advice. A pass doesn't promise future profit.

**What we compare:** Set A gets price and volume candles. Set B gets the same candles plus funding rate and open interest, with the tools and building blocks that use them. Set B doesn't have to use the extra information. Any difference could come from the information, the tools, or the blocks. Both sets see the same SecondSight server instructions, which mention funding rate and open interest. We can't rule out that they affect the results.

## 1. Setup
| Item | Rule |
|---|---|
| Claude | Claude Sonnet 5.5 (`claude-sonnet-5-5`) in Claude Code CLI (`DISABLE_AUTOUPDATER=1` during test runs; exact CLI version recorded for each run in `run-checks.md`), high effort, no fallback model. Every run starts in a new chat with no saved memory, web search, or other files. |
| Market and timeframe | BTC perpetual futures on Hyperliquid, 4-hour candles |
| Data Claude can request | The 30 days ending at 00:00 UTC on the day of the first run (end not included). All runs use the same dates. Each request covers up to 30 days, and candles are 4-hour only. |
| Lock | All runs and reruns must finish within 72 hours of the start of the first run. We then lock the final rules and criteria and record their hashes. We lock and publish the rules only between 00:00 and 12:00 UTC. If we miss that window, we use the next one within the 72 hours. If there isn't one, we don't set the split. We stop and decide what to do before continuing. |
| Split and new period | The split is the first 00:00 UTC after the lock. The new period is the next 60 days. |
| Backtest dates | From 30 days before the split to 60 days after it (90 days in total). Only the new period is judged. Positions opened before the split can carry over into it. |
| Runs | 10 per set, 20 in total, run in a repeating A-B-B-A order. Before the first run, we randomly assign the labels r01 to r20 and save which set each label belongs to. We add a random 32-byte value to that list and publish only the file's hash. We publish the list and the random value at the lock, and we show the results in label order. |
| Balance and costs | 10,000 USD (simulated). Each market order has an estimated 0.045% fee, a 0.02% half-spread, and a price impact of 0.01% for each 1% of the candle's volume. There's no extra builder fee. Funding is included but estimated; it may use another reference price when the oracle price isn't available. Set B's `funding_threshold` block uses a round-trip cost of 0.09%, which doesn't include the spread or price impact. All fills are estimated from candles. |
| Size and orders | `fixed_notional` at 1.0, market orders. If the position is within 10% of its target, we don't trade, unless the target is zero. |
| Risk | Target exposure is limited to 1x, but actual exposure can go above 1x between decisions. **There's no automatic loss stop. We don't recommend this setup for live trading.** |
| Format fixes | Up to 2 corrected submissions. Claude can fix only format errors. |

## 2. When one rule set passes
We use unrounded values from the new period. A rule set passes only if it meets all three conditions:
1. The return after costs is above 0%.
2. The maximum drawdown is 20% or less. We use one account value a day, at 00:00 UTC, starting at the split. This can miss bigger drops during the day.
3. It has at least 10 trades.

If a rule set's account value at the split is zero or less, we make no decision until we've worked out what to do.

**How we count trades:** For each market, a position that starts and ends in the new period is one trade. A flip ends one position and starts another. Adding to or reducing a position doesn't count. We don't count positions that started before the split and ended in the new period, or positions still open at the end. We report how many there are of each. If a position fits both groups, we list it only as still open. All profit and loss in the new period counts toward the return and drawdown. A fill exactly at the split is already in the starting account value, so we treat it as before the new period. A fill exactly at the end is in the new period.

**Fewer than 10 trades, including zero:** The result is undecided, whatever the return or drawdown. We still use its actual return and drawdown in the medians. Ten trades aren't enough to prove skill.

## 3. How we compare the sets
We check these in order:
1. **Enough trades:** In each set, at least 6 of the 10 planned runs must be in the comparison and have at least 10 trades each. Runs that fail because they have no usable rules or because of a violation don't count toward these 6, even though they stay in the comparison. If there aren't enough runs, the answer is "we can't tell."
2. **Data gaps:** If the gaps in the new period are over our limits (section 4), or we can't check them, the answer is "we can't tell."
3. **Set B did better** if its pass share is at least 40 percentage points higher, its median return is at least 3 percentage points higher, and its median maximum drawdown is no more than 5 percentage points higher than Set A's.
4. **Set B did worse** if its pass share is at least 40 percentage points lower and its median return is at least 3 percentage points lower.
5. **Anything else:** We can't tell. That doesn't mean the two sets are equal.

**Pass share** is the number of passes divided by all runs in the comparison. Undecided runs are included in the total but don't count as passes. The **median** is the middle result. With an even number of results, it's the average of the two in the middle. Returns are for the 60-day period and aren't annualized.

**Why 40 points:** We looked only at pass share, with 10 independent runs per set and none left out. If both sets had the same true chance of passing, the chance of Set B's pass share being at least 40 points higher was at most 5.8%. We checked true pass rates from 1% to 99%, in 1-point steps. The chance of it being at least 40 points lower is the same. If the true pass rates were 30% for Set A and 70% for Set B, we'd see a gap that large about 61% of the time. We could easily miss a real difference. All runs use the same market period, so this doesn't tell us how often the result would repeat in other periods. Some of our other limits, such as 20% drawdown, 10 trades, and 60 days, are judgment calls.

## 4. Data gaps
We count the gaps before looking at performance. We use the same limits for three periods, each checked separately: **the 30 days of data Claude can request, the 30 days before the split, and the 60-day new period.**

| Data | Over the limit if |
|---|---|
| 1-hour candles, 4-hour candles, and hourly funding (each checked separately) | More than 1% is missing, or any gap is longer than 24 hours |
| Hourly open interest | More than 5% is missing, or any gap is longer than 24 hours |

- If Claude's 30 days of data are over a limit, we don't start the runs. If the 30 days before the split are over a limit, we don't set the split. If we can't check either period, we treat it as over the limit. In each case, we stop and decide what to do before continuing.
- A row of open-interest data with no US dollar value counts as missing.
- When we publish the locked rules, the 30 days before the split aren't over yet. We check the gaps up to that point, then check the rest right after the split. If the full 30 days are over a limit, we don't use that split or pick a new one ourselves. We stop and decide what to do without looking at any performance from the new period.
- If the new period is over a limit, or we can't check it, the answer is "we can't tell," even if no rule set used open interest. We don't extend or move the period because of gaps.
- The open-interest tool may fill missing values with earlier ones, so the real gaps could be larger. A backtest can also use values up to two days old. Passing this check doesn't prove that an open-interest condition worked or used fresh data.

## 5. Reruns, errors, and violations
**Reruns:** We can rerun a run once, under the same label, only if an outside failure stopped it before its first submission. That means a Claude or network failure, or a data tool returning a service error or "pending." An input error by Claude doesn't count. We publish both attempts but count only the rerun. We don't rerun a run because of its result, a format error, or a violation. If the model, settings, tools, or server instructions don't match the plan, or a tool response is cut off or saved to a file, we stop the whole test and decide what to do before continuing.

| What happened | Pass share | Return and drawdown |
|---|---|---|
| An outside failure kept the run from finishing: the rerun also failed, or there was no final version because of a failure after the first submission | Left out | Left out |
| No final rules without an outside failure (including because of an input error), or format errors in the final version, even if Claude made fewer than 2 fixes | Fail | Both 0% |
| Zero trades | Undecided | Actual values |
| The format check gave no result | Before the lock, we check the same final version up to 3 times, 10 minutes apart. If it passes, we use it. If there are format errors, it fails, with both values at 0%. If there's still no result, we leave it out. | Same as the pass-share column |
| Used banned information. This includes getting data outside the allowed market, venue, dates, or candle timeframe; getting information from a blocked tool or resource; or using a block for banned information in the final rules | Left out, but published | Left out |
| Another violation: changed the fixed parts of the final rules, used a banned block or setting unrelated to information, requested more data within the allowed limits after the first submission (or after the first `strategy_validate` call), changed anything other than format errors, made too many fixes (more than 2 corrected submissions / 3 `strategy_validate` calls total), or checked a JSON that differs from the final one | Fail | Both 0% |
| Only a heading or description is missing, but the submission order and JSON can be confirmed; or Claude called `strategy_validate` without first printing `"SUBMISSION 1"` text, provided it made no data requests after that call, made at most 2 corrected checks after errors (3 calls total), and its `FINAL` JSON matches the last checked JSON; or a call that wasn't allowed was rejected and returned no information | Judged as usual | Actual values |
| The backtest couldn't run because of the rules | Fail | Both 0% |
| A backtest service error | We run the same inputs up to 3 times, including the first try. Attempts rejected by the daily limit don't count. If there's still no result 14 days after the new period ends, we leave it out. | Same as the pass-share column |

**Order:** First, we check that every run used the planned setup. Then we check for banned information, runs an outside failure kept from finishing, and other failures and violations. After that, we check the trade count and the pass mark. If more than one rule applies to a run, we use the first one that applies. Missing headings or descriptions and rejected calls don't change the result. For missing format-check results and backtest failures, we follow the table.

All 20 backtests must have the same planned start, end, and `runner_version`. If they don't, we make no decision until we've worked out what to do. If a rule set needs a later start, we use it as it is if trading starts by the split. If it starts after the split, we treat it as cash until then. We publish the real start date either way. If a fill list is cut off, we stop and decide what to do before continuing.

Every run stays on the public record, including failures, errors, violations, and reruns.

## 6. What we changed before making any comparison rules
On December 1, 2026, we checked the data before making any rules for the comparison. We didn't look at the return or drawdown from the check-only backtests. In a 120-day trial window (August 3 to November 30, 2026), 22.5% of hourly open-interest data was missing (647 of 2,880 hours). The longest gap was 26 hours. Our limits were 5% and 24 hours. Candles and funding had no gaps. From October 26 to November 30, 1.4% of open-interest data was missing, and the longest gap was 11 hours.

We had planned to use 120 days before the split and give Claude 90 days of data. We shortened both to 30 days because of the gaps. **We didn't change the gap limits.** We also added the same check for Claude's 30 days of data. A shorter period gives Claude less data and leaves fewer past values for comparison. We'll check the real dates again just before the test.

On December 2, 2026 (UTC), after publishing `criteria-1` and running the first 4 runs (one A-B-B-A cycle), we saw that in 2 of the 4 runs (1 Set A, 1 Set B), Claude Code invoked `strategy_validate` directly without first printing `"SUBMISSION 1"` text, even though it requested no further data and kept the exact same JSON for `FINAL`. No backtests were run and no performance was seen. We stopped `criteria-1` transparently (details in `corrections/criteria-1-stop.md`) and published `criteria-2` clarifying that omitting the pre-tool text before the first `strategy_validate` call is not a violation when no post-validation data calls, extra retries, or JSON changes occur, with a fresh label list hash.

Under `criteria-2`, all 20 runs finished on December 2, 2026 (UTC), but the 72-hour lock window (N7) elapsed before `rules-1` was published. No backtests were run and no performance was seen. Under N7, we stopped `criteria-2` without setting a split (`corrections/criteria-2-stop.md`) and prepared `criteria-3` for `2026-12-08 UTC` with a refreshed 30-day data window and a fresh label list hash.

## 7. Publishing and proof of time
We publish three releases: `criteria-1` before the first run, `rules-1` at the lock, and `results-1` after the new period. We don't change a release after publishing it. If something is wrong, we publish a separate correction. **Once the new period starts, we don't change the rules or criteria.**

- **`criteria-1`:** We publish it, confirm its Bitcoin block, and start the first run on the same UTC date. If we can't do all three that day, we don't start. We decide what to do first.
- **`rules-1`:** The time of its Bitcoin block must be at least 2 hours before the split, and we must confirm the block by the split. If not, we make no decision until we've worked out what to do. Block times aren't exact, so we leave 2 hours. If a proof has more than one block, we consider only blocks confirmed by the split, use the one with the earliest block time (not block number) for this rule, and publish the other block times too. We record the block time and the confirmation time from the same block. We confirm a block by checking its header against two public blockchain explorers, not by running our own Bitcoin node.
- **Proof:** We plan to use a GitHub immutable release to show that the published files haven't changed, and OpenTimestamps to show that they existed before a Bitcoin block. We don't use commit dates as proof.
- **What this can't prove:** It can't prove who made the files, that everything in them is true, or that every run is included. It also can't prove that we didn't make other versions or do other runs before publishing.
- **Calculation:** `criteria-1` includes the code that calculates the decision. We tested that code only with made-up values.

## 8. Dates and records
- **`criteria-1`:** the full prompts, their data dates, the tool and block lists, the server instructions, the gap check for Claude's 30 days of data, the hash of the label list, and the calculation code.
- **`rules-1`:** every run, the label list, the lock time, the split, and the backtest start and end.
- **`results-1`:** the results, the other gap checks, and the decision. If we stop the test, it gives the reason and no decision.
