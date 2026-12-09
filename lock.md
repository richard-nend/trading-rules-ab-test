# Lock Record (`rules-1`)

- **Lock time (`locked_at`, UTC):** `2026-12-09T01:49:04Z` (within the `00:00`–`12:00 UTC` window under P4)
- **Split (`split`, UTC):** `2026-12-10T00:00:00Z` (first `00:00 UTC` after lock, under N7)
- **Backtest window (90 days):** `2026-11-10` to `2027-02-08`
  - **Before split (30 days):** `2026-11-10` to `2026-12-10`
  - **New period (60 days):** `2026-12-10` to `2027-02-08`
- **First run started (`first_run_at`, UTC):** `2026-12-08T08:33:15Z`
- **Last run finished (`last_run_finished_at`, UTC):** `2026-12-08T08:42:31Z` (elapsed < 10 minutes; within 72-hour N7 window)

## `criteria-3` Reference Hashes

- **`criteria-3` `bundle.zip` SHA-256:** `70d0650e4e66afc53b284359a7482350c7418122fd158ea923111162379a367b`
- **`criteria-3` `SHA256SUMS` SHA-256:** `522925ab86383e0d9ef84fb06b5b5ba3363a70299ecc32a7880e5876452ae5d9`
- **`labels.sha256`:** `8700cbcdfb21f9c727ebd49e5aec89d99dcb4e06b35bb7c98e30969431771378` (verified against `labels.json`)
- **`criteria-3` Bitcoin block:** `979246` (`2026-12-08T05:53:13Z`, confirmed `2026-12-08T08:32:31Z`)

## Partial `before_split` Data Gap Check (Up to Lock)

Checked `2026-11-10T00:00:00Z` to `2026-12-09T00:00:00Z` (29 days) at `2026-12-09T01:48:28Z`. The remaining 24 hours (`2026-12-09T00:00:00Z` to `2026-12-10T00:00:00Z`) will be checked right after the split (`results-1`).

| Dataset | Expected (29d) | Missing | Full-30d N20 max | Longest gap | Within N20 budget |
|---|---:|---:|---:|---:|:---:|
| `candles_1h` | 696 | 0 | 7 (1%) | 0h | `True` |
| `candles_4h` | 174 | 0 | 1 (1%) | 0h | `True` |
| `funding_1h` | 696 | 0 | 7 (1%) | 0h | `True` |
| `open_interest_1h` | 696 | 11 | 36 (5%) | 11h | `True` |
