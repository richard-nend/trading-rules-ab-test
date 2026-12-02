# How the Decision Is Calculated

`judge.py` applies [TEST_RULES.md](../TEST_RULES.md) to the published results. It needs Python 3.9 or later and nothing else. **Its tests use only made-up values, and we haven't run the full decision on real results.** It doesn't connect to the internet or change any files.

## Run it
From the main folder:

```sh
python3 -m unittest discover -s judge
python3 judge/judge.py results/input.json labels.json labels.sha256
```

`results/input.json` comes with `results-1`, and `labels.json` comes with `rules-1`. If the input is wrong or incomplete, the code shows an error and doesn't make a decision. If the rules say to stop, it shows only the reasons and any gap checks it has done. It doesn't show returns, drawdowns, or a winner.

The code compares exact fractions. The output shows each exact value, along with a percentage rounded for reading. Differences between sets are in percentage points.

**The code can't check whether the input is true.** People record things such as times, violations, and whether the setup matched. You can compare them with the published records. The raw request records and market data aren't public, so you can't check everything from the start.

## How we convert the results
`convert.py` turns one saved backtest response into the `result` part of `results/input.json`. We run it once for each run that has a result:

```sh
python3 judge/convert.py saved-response.json 2030-01-01 new-result.json
```

The date is the start date we asked for. The response doesn't include it, so we take it from our request record. The saved file is the full JSON text of a `backtest_result` response, requested with `detail` set to `raw`.

- **It copies only the fields listed under "Input."** Sizes, prices, and everything else are left out. It keeps every fill in the response in its original order, and keeps `fill_list_truncated`.
- **It doesn't calculate or round anything.** Numbers are copied exactly as written, and no results are shown. It writes one new file and never replaces an existing one.
- **It shows an error** if the response isn't finished, or if a field it needs is missing or has the wrong format. It also shows an error if the response says the backtest dates were limited (`window_limited`) or the backtest used `stress` or `risk_override`. These can change the test, and `judge.py` can't see them.
- **It doesn't fill in anything else.** People record the timeline, gaps, violations, and the time and status of each backtest attempt. They also add each new file's text to `results/input.json` without changing it. `judge.py` does the other checks, such as the dates, the starting balance, and the order of the fills.

**You can't check this step yourself** because we don't publish the saved responses. You can read and test the code, but you can't confirm that a published result matches its response. The tests use only made-up responses based on SecondSight's code.

**We also checked one real response on December 1, 2026.** It came from a check-only strategy that isn't part of the comparison. It converted without errors, and the account values matched the response exactly. It also passed `judge.py`'s checks of the format, daily dates, and order of fills. Those checks calculate the return, drawdown, and trade count, but we didn't show or save them. We deleted the response afterward. It had only `open` and `close` fills, and its list wasn't cut off. **We haven't checked `add`, `reduce`, or `flip` fills or a cut-off list in a real response with this code.**

## Rule codes
| Code | Rule |
|---|---|
| N4–N7 | 60-day new period, 30 days before the split, 30 days of data for Claude, and a lock within 72 hours |
| N9 | 10,000 USD simulated balance and no extra builder fee |
| N13, N14 | Pass mark, and fewer than 10 trades means undecided |
| N15, N16 | Undecided runs stay in the pass-share total. Each set needs at least 6 runs with at least 10 trades |
| N17, N18, N19 | Limits for pass share (40 points), median return (3 points), and median maximum drawdown (5 points) |
| N20 | Data gaps |
| N21, N22 | One rerun, and runs an outside failure kept from finishing |
| N23, N27 | No usable rules, and other violations. Both fail with a return and drawdown of 0% |
| N25, N29 | No format-check result, and backtest problems |
| N26 | Banned information |

Missing headings or descriptions, and rejected calls that returned no information, don't change the calculation. They stay in the run records.

## How the code applies the rules
- **Order:** N26 → N22 (including runs with no result under N25 or N29) → N23 and N27 → N14 → N13. The first match is used. A run with usable rules needs its backtest record even if it has a violation, unless it's left out first.
- **Daily values:** Each `equity_daily` value is from 00:00 UTC, at the start of that date. The first value used is on the split date, and the last is on the end date. SecondSight rounds these values to the nearest cent. The code doesn't round them again.
- **Fills exactly at 00:00 UTC:** The backtest records the account value after any fills at that time. A fill exactly at the split is already in the starting value, so we treat it as before the new period. A fill exactly at the end is in the new period.
- **Enough trades:** Runs that fail under N23 or N27 have no trade count. They stay in the comparison but don't count as having at least 10 trades.
- **Format errors:** If the final version still has format errors, the run fails under N23, even if Claude made fewer than 2 fixes.
- **Gaps:** We use `missing_times` to list the missing times. Each row's time is rounded down to the start of its hour or 4-hour candle. An open-interest row with no US dollar value counts as missing. The period's end time isn't included. Each missing 4-hour candle counts as 4 hours. If we couldn't check the data for either period before the split, the code stops, just as it does when the gaps are over a limit.
- **No money left at the split:** The rules don't cover this, so the code stops.

## Input
Times look like `2030-01-01T00:00:00Z`, and dates look like `2030-01-01`. Missing times and fill times are in milliseconds since 1970, in UTC. Every field below is required. Extra fields cause an error.

**`labels.json`:** `nonce` is the random 32-byte value, written as 64 lowercase hex characters. `labels` maps `r01` to `r20` to `A` or `B`, with 10 labels for each set. The SHA256 hash of the whole file must match `labels.sha256`.

**`results/input.json`:**
- **`timeline`:** `criteria_published_at`, `criteria_block_confirmed_at`, `first_run_at`, `last_run_finished_at`, `locked_at`, `rules_published_at`, `rules_block_time`, `rules_block_confirmed_at`, `judged_at`. A block value is `null` if we couldn't confirm it. When a `rules-1` proof has more than one block, `rules_block_time` and `rules_block_confirmed_at` must come from the same block: among blocks confirmed by the split, the one with the earliest block time (not block number). `judge.py` cannot check whether those two fields came from the same block. Confirmation means matching the block header against two public blockchain explorers, not running a Bitcoin node. The code calculates the split from the lock time.
- **`gaps`:** `claude_data`, `before_split`, and `new_period`. Each one has `candles_1h`, `candles_4h`, `funding_1h`, and `open_interest_1h`. Each value is a list of missing times, or `null` if we couldn't check it. An empty list means nothing was missing.
- **`runs`:** `r01` to `r20`. Each one has `attempts` and `backtest`.

Each item in **`attempts`** (one, or two if there was a rerun) has:
| Field | Value |
|---|---|
| `setup_ok` | `true` only if every check in `tools-and-blocks.md` under "What we check in every run" was completed and passed |
| `outside_failure` | `null`, `"before_submission"`, or `"after_submission"` |
| `final` | `true` if Claude gave final rules |
| `format_check` | Claude's last format check: `"pass"`, `"errors"`, or `"none"` if there was no result. Use `null` if there are no final rules |
| `rechecks` | Our checks of the same final version, in order, when `format_check` is `"none"`. Use up to 3 and stop at the first result. Otherwise, use an empty list |
| `banned_information`, `other_violation` | `true` or `false` |

**`backtest`** is `null` if the run didn't have one. Otherwise, it has:
- **`attempts`:** a list with the time (`at`) and `status` of each attempt. The status is `"ok"`, `"service_error"`, `"rules_error"`, or `"daily_limit"`.
- **`result`:** `null` unless the last attempt is `"ok"`. Otherwise, it has `requested_start`, `trade_start`, `end`, `runner_version`, `initial_cash`, `builder_fee_bps`, `equity_daily` (a list of `[date, value]`), `fill_list_truncated`, and `fill_list`.

Each fill in **`fill_list`** has `ts_ms`, `instrument`, and `action` (`open`, `add`, `reduce`, `close`, or `flip`). Keep the full list in its original order, including fills before the split. **Sizes and prices aren't allowed.** The code doesn't need them to count trades. Without sizes, you can check whether the order of actions makes sense, but not whether each action matches its size.
