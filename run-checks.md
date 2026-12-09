# Per-Run Verification Checks (`rules-1`)

All 20 runs (`r01`–`r20`) were checked using `OTEL_LOG_RAW_API_BODIES` against the rules in `tools-and-blocks.md`. Every run passed `setup_ok: true` (20/20), `strategy_validate` on the first submission with 0 errors (20/20), and had 0 violations under N26 and N27.

## Per-Run Setup Checks

| Run | Set | Slot | CLI version | Model / effort | First-req tools | Server instructions match | ID chain & later reqs | Full tool responses | `setup_ok` |
|---|:---:|---:|---|---|---:|:---:|:---:|:---:|:---:|
| `r01` | `B` | 02 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r02` | `B` | 03 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r03` | `B` | 06 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r04` | `A` | 01 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r05` | `B` | 07 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r06` | `B` | 10 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r07` | `A` | 04 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r08` | `B` | 11 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r09` | `A` | 05 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r10` | `A` | 08 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r11` | `B` | 14 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r12` | `B` | 15 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r13` | `A` | 09 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r14` | `A` | 12 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r15` | `A` | 13 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r16` | `A` | 16 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r17` | `B` | 18 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |
| `r18` | `A` | 17 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r19` | `A` | 20 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 2 | `True` | `True` | `True` | `True` |
| `r20` | `B` | 19 | `2.1.339 (Claude Code)` | `claude-sonnet-5-5` / `high` | 4 | `True` | `True` | `True` | `True` |

## Tool Error and `pending` Summary

| Set | Tool | Calls | Errors | `pending` |
|:---:|---|---:|---:|---:|
| `A` | `market_candles` | 10 | 0 | 0 |
| `A` | `strategy_validate` | 10 | 0 | 0 |
| `B` | `derivs_funding` | 10 | 0 | 0 |
| `B` | `derivs_open_interest` | 10 | 0 | 0 |
| `B` | `market_candles` | 10 | 0 | 0 |
| `B` | `strategy_validate` | 10 | 0 | 0 |
