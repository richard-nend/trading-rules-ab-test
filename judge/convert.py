"""Copy only the fields judge.py needs from one saved backtest response. See README.md in this folder.

Uses only the Python standard library. It doesn't calculate anything. Numbers are copied exactly as written,
and error messages never include values from the response.
"""
import json
import sys
from datetime import date
from pathlib import Path

from judge import load_json, need


class Exact(str):
    """A JSON number with a decimal point or exponent, kept exactly as written."""


def pick(value, names, what):
    names = names.split()
    need(isinstance(value, dict) and set(names) <= set(value), f"{what} must have: {' '.join(names)}")
    return [value[name] for name in names]


def text(value, name):
    need(type(value) is str and value, f"{name} must be text")
    return value


def day(value, name):
    try:
        ok = str(date.fromisoformat(value)) == value
    except (TypeError, ValueError):
        ok = False
    need(ok, f"{name} must be a date like 2030-01-01")
    return value


def number(value, name):
    need(type(value) in (int, Exact), f"{name} must be a number")
    return value


def equity_row(row):
    need(isinstance(row, list) and len(row) == 2, "equity_daily must be a list of [date, value]")
    return [day(row[0], "an equity_daily date"), number(row[1], "an equity_daily value")]


def fill(value):
    at, instrument, action = pick(value, "ts_ms instrument action", "a fill")
    need(type(at) is int, "ts_ms must be a whole number")
    need(action in ("open", "add", "reduce", "close", "flip"), "a fill has an unknown action")
    return {"ts_ms": at, "instrument": text(instrument, "instrument"), "action": action}


def to_json(value):
    """json.dumps would turn an Exact into text or round it as a float, so write it directly."""
    if isinstance(value, Exact):
        return str(value)
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(key)}: {to_json(item)}" for key, item in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(map(to_json, value)) + "]"
    return json.dumps(value)


def convert(raw, requested_start):
    """Return runs.<run>.backtest.result as JSON. The response doesn't include the start date we asked for."""
    status, data = pick(load_json(raw, parse_float=Exact), "status data", "the response")
    need(status == "ok", "the response status must be ok")
    metrics, meta, limited, truncated, fills = pick(
        data, "metrics meta window_limited fill_list_truncated fill_list", "data")
    [equity], [backtest] = pick(metrics, "equity_daily", "data.metrics"), pick(meta, "backtest", "data.meta")
    # These can change the dates or conditions of the backtest, and judge.py can't see them.
    need(limited is None, "window_limited must be null")
    for name in ("stress", "risk_override"):
        need(meta.get(name) is None, f"the backtest must not use {name}")
    version, start, end, cash, fee = pick(
        backtest, "runner_version trade_start end initial_cash builder_fee_bps", "data.meta.backtest")
    need(isinstance(equity, list) and equity, "equity_daily must be a list of [date, value]")
    need(type(truncated) is bool, "fill_list_truncated must be true or false")
    need(isinstance(fills, list), "fill_list must be a list of fills")
    return to_json({
        "requested_start": day(requested_start, "requested_start"), "trade_start": day(start, "trade_start"),
        "end": day(end, "end"), "runner_version": text(version, "runner_version"),
        "initial_cash": number(cash, "initial_cash"), "builder_fee_bps": number(fee, "builder_fee_bps"),
        "equity_daily": [equity_row(row) for row in equity],
        "fill_list_truncated": truncated, "fill_list": [fill(f) for f in fills]})


def main(args):
    if len(args) != 3:
        print("Usage: python3 convert.py saved-response.json requested-start new-result.json", file=sys.stderr)
        return 2
    try:
        result = convert(Path(args[0]).read_bytes(), args[1])
        with open(args[2], "x", encoding="utf-8") as out:   # "x" never replaces a file
            out.write(result + "\n")
    except (OSError, ValueError) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
