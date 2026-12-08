# Correction Notice: Stopping `criteria-2` and Starting `criteria-3` (2026-12-08 UTC)

We stopped the `criteria-2` run sequence without locking `rules-1` or starting a new period. **No backtests were run and no backtest performance was seen.**

`criteria-2` remains published and unchanged (Immutable release `criteria-2`, published `2026-12-02T14:40:05Z`, confirmed in Bitcoin block `978485`, proof in `proofs/criteria-2.SHA256SUMS.ots`).

## Why we stopped `criteria-2`

Under `criteria-2`, all 20 rule-generation runs (`r01`–`r20`) finished between `2026-12-02T16:06:02Z` and `2026-12-02T16:14:11Z` with `setup_ok: true` (20/20), `strategy_validate` pass (20/20), and 0 violations under N26/N27.

However, due to a multi-day schedule gap before locking, the 72-hour lock window (N7, ending `2026-12-05T16:06:02Z`) elapsed without publishing `rules-1` or setting a split. Under N7 (*"If there isn't one, we don't set the split. We stop and decide what to do before continuing"*), we did not lock `criteria-2` late and instead restarted cleanly under `criteria-3`.

## What changed in `criteria-3`

All test rules, N1–N30 numbers, P1–P9, J1–J7, tools, blocks, and `judge/` code are **unchanged**. Only the run-date-dependent items were updated for `2026-12-08 UTC`:

1. **Prompt data window (`prompts/set-a.txt`, `prompts/set-b.txt`):** Updated to `2026-11-08T00:00:00Z` to `2026-12-08T00:00:00Z`.
2. **Preflight gap check (`preflight-gaps.md`):** Re-checked all four datasets for `2026-11-08T00:00:00Z` to `2026-12-08T00:00:00Z`; all four passed N20 limits.
3. **Fresh label mapping (`labels.sha256`):** Generated a new random 32-byte `nonce` and new random `r01`–`r20` assignment for `criteria-3`.
