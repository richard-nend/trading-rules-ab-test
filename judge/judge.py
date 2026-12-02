"""Work out the Set A / Set B decision from the published files. See README.md in this folder.

Uses only the Python standard library. Every number is kept as an exact fraction, so nothing is rounded
before it is compared with a limit (with floats, 0.7 - 0.3 comes out below 0.4).
"""
import hashlib
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path

HOUR_MS = 3_600_000
BETTER, WORSE = "Set B did better", "Set B did worse"
CANT_TELL, NO_DECISION = "We can't tell", "No decision: stop and decide what to do"
RUN_IDS = [f"r{i:02d}" for i in range(1, 21)]

# Locked limits. The codes (N13 and so on) are explained in README.md.
MAX_DRAWDOWN, MIN_TRADES = Fraction(20, 100), 10                                    # N13, N14
MIN_RUNS = 6                                                                        # N16
PASS_SHARE_GAP, RETURN_GAP, DRAWDOWN_GAP = Fraction(40, 100), Fraction(3, 100), Fraction(5, 100)   # N17-N19
GAP_LIMITS = {"candles_1h": (1, Fraction(1, 100)), "candles_4h": (4, Fraction(1, 100)),
              "funding_1h": (1, Fraction(1, 100)), "open_interest_1h": (1, Fraction(5, 100))}      # N20
BEFORE_DAYS, NEW_DAYS, DATA_DAYS = 30, 60, 30                                       # N4-N6
RUN_WINDOW, BACKTEST_DEADLINE = timedelta(hours=72), timedelta(days=14)             # N7, N29
MAX_TRIES, INITIAL_CASH, BUILDER_FEE = 3, 10000, 0                                  # N25 and N29, N9


class BadInput(ValueError):
    """The input is wrong or incomplete. Fix the file; there is no decision."""


class Stop(Exception):
    """The rules say to stop and decide what to do before making any decision."""


def need(ok, message):
    if not ok:
        raise BadInput(message)


def fields(value, names, what):
    need(isinstance(value, dict) and set(value) == set(names.split()), f"{what} must have exactly: {names}")


def when(text, name):
    need(isinstance(text, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", text),
         f"{name} must look like 2030-01-01T00:00:00Z")
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise BadInput(f"{name} isn't a real time") from None


def midnight(day):
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc)


def to_ms(day):
    return int(midnight(day).timestamp()) * 1000


def number(value, name):
    need(isinstance(value, (int, Fraction)) and not isinstance(value, bool), f"{name} must be a number")
    return Fraction(value)


def median(values):
    ordered, middle = sorted(values), len(values) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def performance(equity_daily, trade_start, split, end, initial_cash):
    """Return and maximum drawdown in the new period. Each value is for 00:00 UTC at the start of its date."""
    days = (end - trade_start).days + 1
    need([row[0] for row in equity_daily] == [str(trade_start + timedelta(d)) for d in range(days)] and days > 0,
         "equity_daily must have every date from trade_start to the end")
    values = [number(row[1], "equity") for row in equity_daily]
    need(values[0] == initial_cash, "the first equity value must be the starting balance")
    late_days = (trade_start - split).days
    values = [initial_cash] * late_days + values if late_days > 0 else values[-late_days:]
    if values[0] <= 0:
        raise Stop("the account value at the split isn't above zero, and the rules don't cover this")
    peak, drawdown = values[0], Fraction(0)
    for value in values:
        peak = max(peak, value)
        drawdown = max(drawdown, 1 - value / peak)
    return values[-1] / values[0] - 1, drawdown


def count_trades(fills, split_ms, end_ms):
    """Count positions that started and ended in the new period, separately for each market.

    The engine records the account value after the fills at the same time. A fill exactly at the split is
    already in the starting value, so the new period is after the split, up to and including the end.
    """
    open_positions, counts, last_ms = {}, {"trades": 0, "started_before_split": 0, "still_open": 0}, None
    for f in fills:
        fields(f, "ts_ms instrument action", "a fill")
        at, market, action = f["ts_ms"], f["instrument"], f["action"]
        need(type(at) is int and at <= end_ms and (last_ms is None or at >= last_ms),
             "fills must be in time order and not after the end")
        last_ms = at
        need(action in ("open", "add", "reduce", "close", "flip"), f"unknown action: {action}")
        started = open_positions.get(market)
        need((started is None) == (action == "open"), f"{action} doesn't fit the position before it")
        if action in ("close", "flip") and at > split_ms:
            counts["trades" if started > split_ms else "started_before_split"] += 1
        if action == "close":
            del open_positions[market]
        elif action in ("open", "flip"):
            open_positions[market] = at
    counts["still_open"] = len(open_positions)
    return counts


def missing_times(seen_ms, start_ms, end_ms, step_ms):
    """Every expected time with no row. Leave out open-interest rows that have no US dollar value."""
    seen = {t // step_ms * step_ms for t in seen_ms}
    return [t for t in range(start_ms, end_ms, step_ms) if t not in seen]


def gap_check(missing, start_ms, end_ms, step_ms, limit):
    """Check one kind of data in one period. The end isn't included."""
    need(all(type(t) is int and start_ms <= t < end_ms and (t - start_ms) % step_ms == 0 for t in missing)
         and len(set(missing)) == len(missing), "missing times must be unique, in the period, and on its time steps")
    run = longest = 0
    previous = None
    for t in sorted(missing):
        run = run + 1 if previous is not None and t == previous + step_ms else 1
        longest, previous = max(longest, run), t
    expected, hours = (end_ms - start_ms) // step_ms, longest * step_ms // HOUR_MS
    return {"missing": len(missing), "expected": expected, "longest_gap_hours": hours,
            "over_limit": Fraction(len(missing), expected) > limit or hours > 24}


def split_date(locked_at):
    """The first 00:00 UTC after the lock."""
    return locked_at.date() + timedelta(days=1)


def timeline_problems(t):
    """t has datetimes. Only the three Bitcoin block values can be None."""
    split = midnight(split_date(t["locked_at"]))
    noon = split - timedelta(hours=12)
    confirmed, block, block_confirmed = (
        t["criteria_block_confirmed_at"], t["rules_block_time"], t["rules_block_confirmed_at"])
    checks = [
        (confirmed is not None and t["criteria_published_at"] <= confirmed <= t["first_run_at"],
         "the first run must start after criteria-1 is published and its block is confirmed"),
        (t["criteria_published_at"].date() == t["first_run_at"].date(),
         "criteria-1 and the first run must be on the same UTC date"),
        (t["first_run_at"] <= t["last_run_finished_at"] <= t["locked_at"], "every run must finish before the lock"),
        (t["locked_at"] - t["first_run_at"] <= RUN_WINDOW, "the lock must be within 72 hours of the first run"),
        (t["locked_at"] <= t["rules_published_at"] <= noon,
         "rules-1 must be locked, then published, between 00:00 and 12:00 UTC on one date"),
        (block is not None and block <= split - timedelta(hours=2),
         "the rules-1 block time must be at least 2 hours before the split"),
        (block_confirmed is not None and block_confirmed <= split, "the rules-1 block must be confirmed by the split"),
        (t["judged_at"] >= split + timedelta(days=NEW_DAYS), "the new period isn't over"),
    ]
    return [message for ok, message in checks if not ok]


def check_gaps(gaps, periods):
    """None means the data couldn't be checked."""
    fields(gaps, " ".join(periods), "gaps")
    report = {}
    for period, (start, end) in periods.items():
        fields(gaps[period], " ".join(GAP_LIMITS), f"gaps.{period}")
        report[period] = {}
        for name, (hours, limit) in GAP_LIMITS.items():
            missing = gaps[period][name]
            need(missing is None or isinstance(missing, list), f"gaps.{period}.{name} must be a list or null")
            report[period][name] = None if missing is None else gap_check(
                missing, to_ms(start), to_ms(end), hours * HOUR_MS, limit)
    return report


def gaps_ok(period_report):
    return all(item is not None and not item["over_limit"] for item in period_report.values())


def check_run_format(run):
    """Check the shape of one run. Return its backtest result, if it has one."""
    fields(run, "attempts backtest", "a run")
    need(isinstance(run["attempts"], list) and len(run["attempts"]) in (1, 2), "a run has one attempt and at most one rerun")
    for a in run["attempts"]:
        fields(a, "setup_ok outside_failure final format_check rechecks banned_information other_violation", "an attempt")
        need(all(type(a[k]) is bool for k in ("setup_ok", "final", "banned_information", "other_violation")),
             "setup_ok, final, banned_information, and other_violation must be true or false")
        need(a["outside_failure"] in (None, "before_submission", "after_submission"), "unknown outside_failure")
        need(not (a["final"] and a["outside_failure"] == "before_submission"), "final rules need a submission")
        need(a["format_check"] in (("pass", "errors", "none") if a["final"] else (None,)),
             "format_check is pass, errors, or none with final rules, and null without them")
        tries = a["rechecks"]
        need(isinstance(tries, list) and len(tries) <= MAX_TRIES and all(x in ("pass", "errors", "none") for x in tries)
             and all(x == "none" for x in tries[:-1]) and (not tries or a["format_check"] == "none"),
             "recheck only when there's no format result, up to 3 times, and stop at the first result")
    if len(run["attempts"]) == 2:
        need(run["attempts"][0]["outside_failure"] == "before_submission",
             "a rerun is allowed only after an outside failure before the first submission")
    if run["backtest"] is None:
        return None
    fields(run["backtest"], "attempts result", "backtest")
    tries, result = run["backtest"]["attempts"], run["backtest"]["result"]
    need(isinstance(tries, list) and tries, "a backtest needs at least one attempt")
    for a in tries:
        fields(a, "at status", "a backtest attempt")
    statuses = [a["status"] for a in tries]
    need(all(x in ("ok", "service_error", "rules_error", "daily_limit") for x in statuses), "unknown backtest status")
    need(not {"ok", "rules_error"} & set(statuses[:-1]), "don't run a backtest again after it gives an answer")
    need(len(statuses) - statuses.count("daily_limit") <= MAX_TRIES, "a backtest can run up to 3 times")
    need((result is not None) == (statuses[-1] == "ok"), "include a result only after an ok attempt")
    if result is not None:
        fields(result, "requested_start trade_start end runner_version initial_cash builder_fee_bps equity_daily "
                       "fill_list_truncated fill_list", "a backtest result")
        need(type(result["fill_list_truncated"]) is bool, "fill_list_truncated must be true or false")
        need(isinstance(result["equity_daily"], list)
             and all(isinstance(row, list) and len(row) == 2 for row in result["equity_daily"]),
             "equity_daily must be a list of [date, value]")
        need(isinstance(result["fill_list"], list) and all(isinstance(f, dict) for f in result["fill_list"]),
             "fill_list must be a list of fills")
    return result


def backtest_status(backtest, end, judged_at):
    """ok, rules_error, or no_result (N29)."""
    need(backtest is not None, "a run with usable rules needs its backtest attempts, even after a violation")
    times = [when(a["at"], "backtest time") for a in backtest["attempts"]]
    need(times == sorted(times) and midnight(end) <= times[0] and times[-1] <= judged_at,
         "backtest times must be in order, after the new period, and before the decision")
    deadline = midnight(end) + BACKTEST_DEADLINE
    in_time = [a["status"] for a, at in zip(backtest["attempts"], times) if at <= deadline]
    if in_time and in_time[-1] in ("ok", "rules_error"):
        return in_time[-1]
    if len(in_time) - in_time.count("daily_limit") == MAX_TRIES or judged_at > deadline:
        return "no_result"
    raise Stop("a backtest isn't finished, and there's still time to run it again")


def judge_run(run, split, end, judged_at):
    """Use the first rule that applies: N26, N22 (with N25 and N29), N23 and N27, N14, then N13."""
    def outcome(status, reason, value=None):
        return {"status": status, "reason": reason, "return": value, "max_drawdown": value, "trades": None,
                "started_before_split": None, "still_open": None, "trade_start": None}

    a = run["attempts"][-1]
    if len(run["attempts"]) == 1 and a["outside_failure"] == "before_submission":
        raise Stop("a run stopped by an outside failure before its first submission needs its one rerun")
    if a["banned_information"]:
        return outcome("left_out", "N26")
    if a["outside_failure"] and not a["final"]:
        return outcome("left_out", "N22")
    format_result = (a["rechecks"] or [a["format_check"]])[-1]
    if format_result == "none":
        need(len(a["rechecks"]) == MAX_TRIES, "check the final version up to 3 times before leaving a run out")
        return outcome("left_out", "N25")
    if not a["final"] or format_result == "errors":
        return outcome("fail", "N23", Fraction(0))
    status = backtest_status(run["backtest"], end, judged_at)
    if status == "no_result":
        return outcome("left_out", "N29")
    if status == "rules_error":
        return outcome("fail", "N23", Fraction(0))
    if a["other_violation"]:
        return outcome("fail", "N27", Fraction(0))

    result = run["backtest"]["result"]
    try:
        trade_start = date.fromisoformat(result["trade_start"])
    except (TypeError, ValueError):
        raise BadInput("trade_start must be a date") from None
    need(split - timedelta(days=BEFORE_DAYS) <= trade_start <= end, "trade_start must be in the backtest dates")
    ret, drawdown = performance(result["equity_daily"], trade_start, split, end, Fraction(INITIAL_CASH))
    counts = count_trades(result["fill_list"], to_ms(split), to_ms(end))
    if counts["trades"] < MIN_TRADES:
        status, reason = "undecided", "N14"
    elif ret > 0 and drawdown <= MAX_DRAWDOWN:
        status, reason = "pass", None
    else:
        status, reason = "fail", "N13"
    return {"status": status, "reason": reason, "return": ret, "max_drawdown": drawdown, **counts,
            "trade_start": str(trade_start)}


def summarize(results):
    used = [r for r in results if r["status"] != "left_out"]
    counts = {status: sum(r["status"] == status for r in results) for status in ("pass", "fail", "undecided", "left_out")}
    return {**counts, "in_comparison": len(used),
            # Runs that failed under N23 or N27 have no trade count, so they never count here.
            "runs_with_enough_trades": sum(r["trades"] is not None and r["trades"] >= MIN_TRADES for r in used),
            "pass_share": Fraction(counts["pass"], len(used)) if used else None,
            "median_return": median([r["return"] for r in used]) if used else None,
            "median_max_drawdown": median([r["max_drawdown"] for r in used]) if used else None}


def compare(a, b, new_period_gaps_ok):
    if min(a["runs_with_enough_trades"], b["runs_with_enough_trades"]) < MIN_RUNS:
        return CANT_TELL, "N16: a set has fewer than 6 runs with at least 10 trades"
    if not new_period_gaps_ok:
        return CANT_TELL, "N20: gaps in the new period are over a limit or couldn't be checked"
    share = b["pass_share"] - a["pass_share"]
    ret = b["median_return"] - a["median_return"]
    drawdown = b["median_max_drawdown"] - a["median_max_drawdown"]
    if share >= PASS_SHARE_GAP and ret >= RETURN_GAP and drawdown <= DRAWDOWN_GAP:
        return BETTER, "N17, N18, and N19 are all met"
    if share <= -PASS_SHARE_GAP and ret <= -RETURN_GAP:
        return WORSE, "N17 and N18 are both met in the other direction"
    return CANT_TELL, "the differences don't meet the limits; this doesn't mean the sets are equal"


def judge(data, labels):
    """Return the decision. When the rules say to stop, return only the reasons, with no performance."""
    fields(data, "timeline gaps runs", "the input")
    names = ("criteria_published_at criteria_block_confirmed_at first_run_at last_run_finished_at locked_at "
             "rules_published_at rules_block_time rules_block_confirmed_at judged_at")
    fields(data["timeline"], names, "timeline")
    times = {name: None if text is None and "block" in name else when(text, name)
             for name, text in data["timeline"].items()}
    need(isinstance(data["runs"], dict) and set(data["runs"]) == set(RUN_IDS) == set(labels), "r01 to r20 are all required")
    results = {run_id: check_run_format(data["runs"][run_id]) for run_id in RUN_IDS}

    stops = timeline_problems(times)
    if stops:
        return {"decision": NO_DECISION, "reasons": stops}
    split, data_end = split_date(times["locked_at"]), times["first_run_at"].date()
    start, end = split - timedelta(days=BEFORE_DAYS), split + timedelta(days=NEW_DAYS)
    gap_report = check_gaps(data["gaps"], {"claude_data": (data_end - timedelta(days=DATA_DAYS), data_end),
                                           "before_split": (start, split), "new_period": (split, end)})
    stops += [f"N20: gaps in {period} are over a limit or weren't checked"
              for period in ("claude_data", "before_split") if not gaps_ok(gap_report[period])]
    stops += [f"{run_id}: the setup, tools, instructions, or tool responses didn't match the plan"
              for run_id in RUN_IDS if not all(a["setup_ok"] for a in data["runs"][run_id]["attempts"])]
    found = {run_id: result for run_id, result in results.items() if result is not None}
    if len({str(result["runner_version"]) for result in found.values()}) > 1:
        stops.append("N29: the backtests don't all have the same runner_version")
    for run_id, result in found.items():
        if (result["requested_start"], result["end"], result["initial_cash"], result["builder_fee_bps"]) != (
                str(start), str(end), INITIAL_CASH, BUILDER_FEE):
            stops.append(f"{run_id}: the backtest dates, balance, or builder fee don't match the plan")
        if result["fill_list_truncated"]:
            stops.append(f"{run_id}: the fill list is cut off")
    runs = {}
    for run_id in RUN_IDS if not stops else ():
        try:
            runs[run_id] = {"set": labels[run_id], **judge_run(data["runs"][run_id], split, end, times["judged_at"])}
        except Stop as stop:
            stops.append(f"{run_id}: {stop}")
        except BadInput as error:
            raise BadInput(f"{run_id}: {error}") from None
    if stops:
        return {"decision": NO_DECISION, "reasons": stops, "gaps": gap_report}
    sets = {name: summarize([r for r in runs.values() if r["set"] == name]) for name in "AB"}
    decision, reason = compare(sets["A"], sets["B"], gaps_ok(gap_report["new_period"]))
    return {"decision": decision, "reasons": [reason], "backtest_start": str(start), "split": str(split),
            "end": str(end), "gaps": gap_report, "sets": sets, "runs": runs}


def load_json(raw, parse_float=Fraction):
    def no_duplicates(pairs):
        need(len({key for key, _ in pairs}) == len(pairs), "a JSON field appears twice")
        return dict(pairs)

    def not_a_number(text):
        raise BadInput(f"{text} isn't allowed")

    return json.loads(raw, parse_float=parse_float, parse_constant=not_a_number, object_pairs_hook=no_duplicates)


def read_labels(raw, published_hash):
    """Check labels.json against the hash published before the first run."""
    need(hashlib.sha256(raw).hexdigest() == published_hash, "labels.json doesn't match the published hash")
    value = load_json(raw)
    fields(value, "nonce labels", "labels.json")
    need(isinstance(value["nonce"], str) and re.fullmatch(r"[0-9a-f]{64}", value["nonce"]),
         "nonce must be 32 random bytes, written as 64 hex characters")
    labels = value["labels"]
    need(isinstance(labels, dict) and set(labels) == set(RUN_IDS)
         and sorted(map(str, labels.values())) == ["A"] * 10 + ["B"] * 10, "labels must have r01 to r20, 10 in each set")
    return labels


def show(value):
    """Write each fraction as its exact value plus a rounded percentage for reading."""
    if isinstance(value, Fraction):
        return {"exact": str(value), "percent": f"{float(value * 100):.4f}"}
    return {key: show(item) for key, item in value.items()} if isinstance(value, dict) else value


def main(paths):
    if len(paths) != 3:
        print("Usage: python3 judge.py input.json labels.json labels.sha256", file=sys.stderr)
        return 2
    try:
        raw, labels, published = (Path(path).read_bytes() for path in paths)
        published_hash = (published.decode().split() or [""])[0]
        out = judge(load_json(raw), read_labels(labels, published_hash))
    except (OSError, ValueError) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(show(out), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
