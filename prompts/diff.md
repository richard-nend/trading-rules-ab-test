# How the two prompts differ

- Both sets use the same `system-prompt.txt`.
- `set-a.txt` and `set-b.txt` are the same except for the lines below. Set B has two more data tools and more building blocks. Claude doesn't see the names "Set A" or "Set B."
- Both prompts use the same data start and end.
- `[RUN ID]` appears twice in each prompt. In each run, we replace both with the same label, from `r01` to `r20`. That's the only text we change between runs of the same set.
- We send each file exactly as it is, apart from `[RUN ID]`. The files don't end with a line break.

Lines that start with `-` are only in Set A. Lines that start with `+` are only in Set B. The empty `-` line is the empty space where Set B's extra blocks go.

```diff
--- set-a.txt
+++ set-b.txt
@@ -17,0 +18,2 @@
+- Funding rate history. Tool: derivs_funding. Set "venues" to ["hyperliquid"].
+- Open interest history. Tool: derivs_open_interest. Set "venues" to ["hyperliquid"]. It gives open interest in coins and in US dollars (coins x mark price).
@@ -44 +46,3 @@
-
+- indicator_signal also allows kind funding_apr {n}: average funding rate over the last n days, shown as a yearly rate (0.05 = 5% a year).
+- funding_threshold {lookback_h, hold_days} -> ok, expected, f_avg. f_avg is the average funding rate over lookback_h hours. expected is the total funding over hold_days if that average continues. ok is 1 if expected is higher than the round-trip cost used by the test; otherwise it's 0. All three are 0 without enough history.
+- funding_oi_crowding {funding_pctl_max, oi_change_pctl_max, avg_h, window_days} -> ok, pctl, oi_pctl. Don't set oi_series. At each decision, the funding check compares average funding over avg_h hours with values from earlier decisions. pctl is its percentile. The funding check is always on, but a funding_pctl_max of 100 never blocks. The open-interest check is on only if you set oi_change_pctl_max. It uses open interest in US dollars (coins x mark price), so the value can change when only the price changes. It compares the percentage change in that dollar value over avg_h hours with changes at earlier decisions. oi_pctl is its percentile. Each check compares against at most the last window_days saved values. ok is 1 if no active check blocks; otherwise it's 0. A check can't block if its current value is missing or it has fewer than 30 earlier values.
```
