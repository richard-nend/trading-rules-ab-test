# Tools, Blocks, and Claude Settings

## Tools and blocks
| | Set A | Set B |
|---|---|---|
| **Information** | Price and volume candles | The same, plus funding rate and open interest |
| **Tools** | `market_candles`, `strategy_validate` | The same, plus `derivs_funding` and `derivs_open_interest` |
| **Data requests** | BTC on Hyperliquid, only within the dates in the prompt. Up to 30 days per request, with `detail` set to `raw`. Candles are 4-hour only | The same |
| **Blocks** | `donchian_breakout_ensemble`, `ma_cross`, `indicator_signal` (only the kinds listed in the prompt), `event_trigger`, `fixed_hold_exit` | The same, plus `indicator_signal` kind `funding_apr`, `funding_threshold`, and `funding_oi_crowding` (without `oi_series`) |
| **Claude chooses** | Signals, direction, and target | The same |
| **We set** | Market, schedule, sizing, execution, and risk | The same |

**Not allowed in either set:**
- **Tools:** everything not listed above, including `history`, `market`, `ideas`, `strategies`, `guide`, every backtest tool, `strategy_signal_stats`, and `job_status`.
- **Resources and built-in prompts:** all of them.
- **Blocks and settings:** everything not listed above or in the prompt. This includes `external_series_input`, `venue_input`, `future_basis`, blocks that compare markets, `ml_forecast`, `session_window`, the indicator setting `beta`, `position.hold`, and `legs`.
- **Risk settings:** everything except `max_leverage: 1`. We don't use `funding_flip_exit`, `funding_alert`, `event_pause`, or `event_scale`. We don't use a loss stop either.

`strategy_validate` doesn't check these Set A and Set B limits. Rules with a block that isn't allowed can still pass the format check, so we check every final rule set against this list ourselves. Error messages and warnings may also name blocks that aren't allowed.

## Fixed parts of the strategy file
```json
{
  "universe": {"venue": "hyperliquid", "symbols": ["BTC"]},
  "schedule": {"evaluate": "4h@:00Z"},
  "sizing": {"block": "fixed_notional", "params": {"fraction": 1.0}},
  "execution": {"order": "market", "params": {}, "rebalance_band": 0.10},
  "risk": {"max_leverage": 1}
}
```

## Claude settings
Each run uses Claude Code CLI (`claude -p`) with a subscription login (`DISABLE_AUTOUPDATER=1` during test runs; exact CLI version recorded for each run in `run-checks.md`). It starts as a new chat in an empty folder. Set A and Set B use the same settings, except for the list of allowed tools.

| Setting | Value |
|---|---|
| Model and effort | `--model claude-sonnet-5-5 --effort high`, no fallback model |
| System prompt | `--system-prompt` with the text in `prompts/system-prompt.txt` |
| Outside settings and connections | `--setting-sources ""`, `--strict-mcp-config`, and `--mcp-config` with only the SecondSight connection. It's named `ss`, so Claude sees tool names such as `mcp__ss__market_candles` |
| Built-in tools and commands | `--tools ""`, `--disable-slash-commands`, `--no-chrome` |
| Permissions | `--permission-mode dontAsk`. `--allowedTools` lists only the set's tools. `--disallowedTools` lists every other SecondSight tool, plus `ListMcpResourcesTool`, `ReadMcpResourceTool`, `ReadMcpResourceDirTool`, and `ToolSearch` |
| Saved chats and turn limit | `--no-session-persistence`, `--max-turns 25` |
| Output | `--output-format stream-json --verbose` |
| Memory, advisor, tool search, and updates | `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`, `ENABLE_TOOL_SEARCH=false`, `DISABLE_AUTOUPDATER=1` |
| Local request records | `CLAUDE_CODE_ENABLE_TELEMETRY=1`, `OTEL_LOGS_EXPORTER=console`, and `OTEL_LOG_RAW_API_BODIES` set to a local folder. Other `OTEL_` settings are removed. We don't publish these raw records |

Even with these settings, Claude can still see account details, the date, and the working folder. We remove account details and folder paths before publishing. Claude Code's startup record may still list built-in prompts, but Claude has no tool to run them, and we don't run them.

## What we check in every run
The startup record doesn't show everything, so we check the requests that were actually sent:
1. Every request uses the planned model and effort.
2. The first request has only the allowed tools: 2 for Set A and 4 for Set B. Its server instructions match `server-instructions.txt` exactly.
3. Later requests don't add tools or system text. Each request's previous-message ID matches the response just before it.
4. Every tool response is in the chat in full. It hasn't been cut off or saved to a file.

If any check fails or can't be completed, we stop the whole test and decide what to do before continuing.

We also check each tool call, the order of submissions, every change, and the final JSON. We publish each call's name, inputs, time, and status, but not the market data it returned. For each set and tool, we also publish the number of errors and `pending` responses.

## Server instructions
Both sets see the same SecondSight server instructions, saved in `server-instructions.txt`. They mention funding rate, open interest, and tools that aren't allowed in this test. Our settings didn't hide them. If the instructions don't match our prompt, the prompt tells Claude to follow the prompt. **We can't rule out that they affect the results.** Set A could see that this information exists, but it didn't get the data, or the tools and blocks that use it.

The SHA256 hash of `server-instructions.txt` is `1d6cd1e3c21118e24a1f1aad44d48f90713a2455f23a77ba2d35f687d56e6ce4`.
