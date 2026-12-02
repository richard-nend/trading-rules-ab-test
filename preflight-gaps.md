# Preflight Data Gap Check (Claude 30-Day Window)

- **Market and venue:** BTC perpetual futures on Hyperliquid
- **Window checked:** `2026-11-02T00:00:00Z` to `2026-12-02T00:00:00Z` (end not included, 30 days)
- **Checked at (UTC):** `2026-12-02T12:10:07Z`
- **Result:** All four datasets are within the N20 limits.

## Summary

| Dataset | Expected rows | Missing rows | Missing share | Longest consecutive gap | Limit | Result |
|---|---:|---:|---:|---:|---:|:---:|
| `candles_1h` | 720 | 0 | 0.00% | 0 hours | <= 1%, <= 24 hours | Pass |
| `candles_4h` | 180 | 0 | 0.00% | 0 hours | <= 1%, <= 24 hours | Pass |
| `funding_1h` | 720 | 0 | 0.00% | 0 hours | <= 1%, <= 24 hours | Pass |
| `open_interest_1h` | 720 | 12 | 1.67% | 11 hours | <= 5%, <= 24 hours | Pass |

- Rows of `open_interest_1h` with no US dollar value: `0` (counted as missing under J3).
- Longest gap in `open_interest_1h`: 11 consecutive hours starting at `2026-11-16T16:00:00Z`.

## Missing timestamps (`open_interest_1h`)

No timestamps were missing for `candles_1h`, `candles_4h`, or `funding_1h`.

For `open_interest_1h` (12 missing hours, UTC):
- `2026-11-06T08:00:00Z` (`1793952000000`)
- `2026-11-16T16:00:00Z` (`1794844800000`)
- `2026-11-16T17:00:00Z` (`1794848400000`)
- `2026-11-16T18:00:00Z` (`1794852000000`)
- `2026-11-16T19:00:00Z` (`1794855600000`)
- `2026-11-16T20:00:00Z` (`1794859200000`)
- `2026-11-16T21:00:00Z` (`1794862800000`)
- `2026-11-16T22:00:00Z` (`1794866400000`)
- `2026-11-16T23:00:00Z` (`1794870000000`)
- `2026-11-17T00:00:00Z` (`1794873600000`)
- `2026-11-17T01:00:00Z` (`1794877200000`)
- `2026-11-17T02:00:00Z` (`1794880800000`)

## Limits of this check

- The open-interest tool may fill missing values with earlier ones, so real gaps could be larger.
- This check covers only the 30 days of data Claude can request (`claude_data`). The 30 days before the split (`before_split`) and the 60-day new period (`new_period`) are checked at their scheduled stages.
