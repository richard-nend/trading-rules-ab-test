# Correction Notice: Stopping `criteria-1` and Starting `criteria-2` (2026-12-02 UTC)

We stopped the `criteria-1` run sequence after the first 4 runs (one A-B-B-A cycle) and did **not** lock `rules-1`, start a new period, or run any backtests. **No backtest performance was seen.**

`criteria-1` remains published and unchanged (Immutable release `criteria-1`, published `2026-12-02T12:52:01Z`, confirmed in Bitcoin block `978473`, proof in `proofs/criteria-1.SHA256SUMS.ots`).

## Why we stopped `criteria-1`

In our first 4 runs under `criteria-1`, every run passed all technical checks (`setup_ok: true`: model `claude-sonnet-5-5`, effort `high`, exact tool restrictions, exact `server-instructions.txt` match, full unclipped tool responses) and passed `strategy_validate` with 0 errors.

However, in **2 of the 4 runs (1 Set A, 1 Set B)**, Claude Code invoked `strategy_validate` directly without emitting a visible `"SUBMISSION 1"` text message beforehand, and then printed `FINAL` with the exact same validated JSON and no extra data requests afterward:

| Slot | Set | Started (UTC) | Finished (UTC) | CLI version | Tools called | `setup_ok` | `SUBMISSION 1` text before `strategy_validate` | `strategy_validate` errors |
|:---:|:---:|---|---|---|---|---|:---:|---:|
| 1 | A | `2026-12-02T14:09:05Z` | `2026-12-02T14:09:23Z` | `2.1.334 (Claude Code)` | `market_candles`, `strategy_validate` | `true` | Omitted | 0 |
| 2 | B | `2026-12-02T14:14:54Z` | `2026-12-02T14:15:18Z` | `2.1.334 (Claude Code)` | `market_candles`, `derivs_funding`, `derivs_open_interest`, `strategy_validate` | `true` | Written | 0 |
| 3 | B | `2026-12-02T14:15:18Z` | `2026-12-02T14:15:40Z` | `2.1.334 (Claude Code)` | `market_candles`, `derivs_funding`, `strategy_validate` | `true` | Omitted | 0 |
| 4 | A | `2026-12-02T14:15:41Z` | `2026-12-02T14:16:07Z` | `2.1.334 (Claude Code)` | `market_candles`, `strategy_validate` | `true` | Written | 0 |

Under `criteria-1`'s wording of N27 ("ran the format check before the first submission"), omitting the pre-tool text message would disqualify ~50% of runs on a CLI tool-calling habit even when Claude never requested extra data after validation and never changed the validated JSON. That would likely drop valid runs below N16's minimum of 6 per set before the 60-day period even began.

## What changed in `criteria-2`

We changed **only** this single procedural rule and the prompt instruction for Step 2:

1. **N27 / N28 clarification (`TEST_RULES.md`):** If Claude calls `strategy_validate` without first writing `"SUBMISSION 1"` text, we treat that first `strategy_validate` call as Submission 1 (not a violation) **only if** Claude makes no data requests after that call, makes at most 2 corrected `strategy_validate` calls after format errors (at most 3 calls total), and its `FINAL` JSON matches the last validated JSON. Calling a data tool after the first `strategy_validate` call, exceeding 2 corrected submissions, changing anything other than format errors, or outputting a `FINAL` JSON that differs from the last checked JSON remains a violation under N27.
2. **Prompt Step 2 (`prompts/set-a.txt`, `prompts/set-b.txt`):** Made it explicit to output the `"SUBMISSION 1"` text and JSON in the message before calling `strategy_validate`.
3. **Fresh label mapping:** Generated a new random 32-byte `nonce` and new random `r01`–`r20` assignment for `criteria-2` (`labels.sha256`).

All other rules, numbers (N1–N30), tools, blocks, pass marks, comparison margins, gap limits, and `judge/` code are unchanged.
