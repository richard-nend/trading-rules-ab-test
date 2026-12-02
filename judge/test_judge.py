"""Tests for judge.py. Every value here is made up. None comes from a real backtest or test run."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from fractions import Fraction as F
from pathlib import Path

import judge

HOUR = 3_600_000
DAY = 24 * HOUR
SPLIT = date(2030, 1, 2)
END = date(2030, 3, 3)      # 60 days after the split


def ms(day, hour=0):
    return int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp() * 1000) + hour * HOUR


S, E = ms(SPLIT), ms(END)


def fill(at, action, instrument="BTC"):
    return {"ts_ms": at, "instrument": instrument, "action": action}


class Median(unittest.TestCase):
    def test_odd_count_is_the_middle_value(self):
        self.assertEqual(judge.median([F(9), F(1), F(2)]), 2)

    def test_even_count_is_the_average_of_the_two_middle_values(self):
        self.assertEqual(judge.median([F(10), F(1), F(2), F(5)]), F(7, 2))


class Performance(unittest.TestCase):
    start, split, end = date(2030, 1, 1), date(2030, 1, 3), date(2030, 1, 6)

    def measure(self, values, first=date(2030, 1, 1), end=date(2030, 1, 6)):
        rows = [[str(date.fromordinal(first.toordinal() + i)), F(str(v))] for i, v in enumerate(values)]
        return judge.performance(rows, first, self.split, end, F(10000))

    def test_starts_from_the_split_day_value_not_the_day_before(self):
        ret, _ = self.measure([10000, 5000, 8000, 8000, 8000, 8800])
        self.assertEqual(ret, F(1, 10))

    def test_drawdown_ignores_a_higher_peak_before_the_split(self):
        _, drop = self.measure([10000, 20000, 10000, 9000, 9500, 9500])
        self.assertEqual(drop, F(1, 10))

    def test_drawdown_uses_the_highest_earlier_value_in_the_new_period(self):
        _, drop = self.measure([10000, 10000, 10000, 12000, 9000, 15000])
        self.assertEqual(drop, F(1, 4))

    def test_value_on_the_end_date_is_included(self):
        ret, drop = self.measure([10000, 10000, 10000, 10000, 10000, 8000])
        self.assertEqual((ret, drop), (F(-1, 5), F(1, 5)))

    def test_start_after_the_split_is_cash_until_then(self):
        ret, drop = self.measure([10000, 9000], first=date(2030, 1, 5))
        self.assertEqual((ret, drop), (F(-1, 10), F(1, 10)))

    def test_start_on_the_split_is_used_as_it_is(self):
        self.assertEqual(self.measure([10000, 10100, 10200, 10300], first=self.split)[0], F(3, 100))

    def test_missing_day_is_rejected(self):
        rows = [["2030-01-01", F(10000)], ["2030-01-03", F(10000)]]
        with self.assertRaises(judge.BadInput):
            judge.performance(rows, date(2030, 1, 1), self.split, self.end, F(10000))

    def test_first_value_must_be_the_starting_balance(self):
        with self.assertRaises(judge.BadInput):
            self.measure([9999, 1, 1, 1, 1, 1])

    def test_no_money_left_at_the_split_stops_the_decision(self):
        with self.assertRaises(judge.Stop):
            self.measure([10000, 0, 0, 0, 0, 0])


class Trades(unittest.TestCase):
    def count(self, *fills):
        return judge.count_trades(list(fills), S, E)

    def test_open_and_close_in_the_new_period_is_one_trade(self):
        self.assertEqual(self.count(fill(S + HOUR, "open"), fill(S + 2 * HOUR, "close")),
                         {"trades": 1, "started_before_split": 0, "still_open": 0})

    def test_adding_and_reducing_do_not_count(self):
        got = self.count(fill(S + 1, "open"), fill(S + 2, "add"), fill(S + 3, "reduce"), fill(S + 4, "close"))
        self.assertEqual(got["trades"], 1)

    def test_flip_ends_one_position_and_starts_another(self):
        got = self.count(fill(S + 1, "open"), fill(S + 2, "flip"), fill(S + 3, "flip"), fill(S + 4, "close"))
        self.assertEqual(got["trades"], 3)

    def test_position_from_before_the_split_is_reported_but_not_counted(self):
        got = self.count(fill(S - HOUR, "open"), fill(S + 1, "flip"), fill(S + 2, "close"))
        self.assertEqual(got, {"trades": 1, "started_before_split": 1, "still_open": 0})

    def test_position_in_both_groups_is_only_still_open(self):
        self.assertEqual(self.count(fill(S - HOUR, "open")),
                         {"trades": 0, "started_before_split": 0, "still_open": 1})

    def test_position_that_ended_before_the_split_is_ignored(self):
        self.assertEqual(self.count(fill(S - 2, "open"), fill(S - 1, "close")),
                         {"trades": 0, "started_before_split": 0, "still_open": 0})

    def test_fill_exactly_at_the_split_is_already_in_the_starting_value(self):
        self.assertEqual(self.count(fill(S, "open"), fill(S + 1, "close")),
                         {"trades": 0, "started_before_split": 1, "still_open": 0})
        self.assertEqual(self.count(fill(S - 1, "open"), fill(S, "close")),
                         {"trades": 0, "started_before_split": 0, "still_open": 0})

    def test_fill_exactly_at_the_end_is_in_the_final_value(self):
        self.assertEqual(self.count(fill(E - 1, "open"), fill(E, "close"))["trades"], 1)

    def test_each_market_is_counted_separately(self):
        got = self.count(fill(S + 1, "open"), fill(S + 2, "open", instrument="X"),
                         fill(S + 3, "close"), fill(S + 4, "close", instrument="X"))
        self.assertEqual(got["trades"], 2)

    def test_impossible_fills_are_rejected(self):
        bad = {
            "close with no position": [fill(S + 1, "close")],
            "open twice": [fill(S + 1, "open"), fill(S + 2, "open")],
            "unknown action": [fill(S + 1, "buy")],
            "out of order": [fill(S + 2, "open"), fill(S + 1, "close")],
            "after the end": [fill(E + 1, "open")],
            "price included": [dict(fill(S + 1, "open"), price="1")],
            "size included": [dict(fill(S + 1, "open"), qty="1")],
        }
        for name, fills in bad.items():
            with self.subTest(name), self.assertRaises(judge.BadInput):
                judge.count_trades(fills, S, E)


class Gaps(unittest.TestCase):
    def over(self, missing_steps, expected, limit, step=HOUR):
        got = judge.gap_check([S + i * step for i in missing_steps], S, S + expected * step, step, limit)
        return got["over_limit"]

    def test_exactly_one_percent_is_allowed(self):
        self.assertFalse(self.over([0], 100, F(1, 100)))
        self.assertTrue(self.over([0, 50], 100, F(1, 100)))

    def test_exactly_five_percent_is_allowed(self):
        self.assertFalse(self.over(range(0, 72, 2), 720, F(5, 100)))
        self.assertTrue(self.over(range(0, 74, 2), 720, F(5, 100)))

    def test_exactly_24_hours_is_allowed(self):
        self.assertFalse(self.over(range(24), 1440, F(5, 100)))
        self.assertTrue(self.over(range(25), 1440, F(5, 100)))

    def test_four_hour_candles_count_as_four_hours_each(self):
        self.assertFalse(self.over(range(6), 360, F(5, 100), 4 * HOUR))
        self.assertTrue(self.over(range(7), 360, F(5, 100), 4 * HOUR))

    def test_separate_gaps_are_not_joined(self):
        got = judge.gap_check([S, S + HOUR, S + 5 * HOUR], S, E, HOUR, F(5, 100))
        self.assertEqual((got["missing"], got["expected"], got["longest_gap_hours"]), (3, 1440, 2))

    def test_times_outside_the_period_duplicates_and_odd_times_are_rejected(self):
        for bad in ([S - HOUR], [E], [S, S], [S + 1]):
            with self.subTest(bad), self.assertRaises(judge.BadInput):
                judge.gap_check(bad, S, E, HOUR, F(5, 100))

    def test_missing_times_lists_every_step_without_a_row(self):
        seen = [S, S + 2 * HOUR + 5, S + 4 * HOUR]
        self.assertEqual(judge.missing_times(seen, S, S + 4 * HOUR, HOUR), [S + HOUR, S + 3 * HOUR])


IDS = [f"r{i:02d}" for i in range(1, 21)]
LABELS = {run: "A" if i < 10 else "B" for i, run in enumerate(IDS)}
A_RUNS, B_RUNS = IDS[:10], IDS[10:]


def attempt(**changes):
    return {"setup_ok": True, "outside_failure": None, "final": True, "format_check": "pass", "rechecks": [],
            "banned_information": False, "other_violation": False, **changes}


def no_final(**changes):
    return attempt(final=False, format_check=None, **changes)


def backtest(ret="0.05", drop="0", trades=10):
    """90 days, flat until the split. Then it falls by `drop` and ends at `ret`."""
    values = [F(10000)] * 31 + [10000 * (1 - F(drop))] + [10000 * (1 + F(ret))] * 59
    first = date(2029, 12, 3)
    fills = []
    for i in range(trades):
        fills += [fill(S + (2 * i + 1) * HOUR, "open"), fill(S + (2 * i + 2) * HOUR, "close")]
    return {"attempts": [{"at": "2030-03-03T01:00:00Z", "status": "ok"}],
            "result": {"requested_start": str(first), "trade_start": str(first), "end": str(END),
                       "runner_version": "0.3.0", "initial_cash": 10000, "builder_fee_bps": 0,
                       "equity_daily": [[str(date.fromordinal(first.toordinal() + i)), v] for i, v in enumerate(values)],
                       "fill_list_truncated": False, "fill_list": fills}}


def run(attempts=None, **results):
    return {"attempts": attempts or [attempt()], "backtest": backtest(**results)}


def data():
    none_missing = {name: [] for name in ("candles_1h", "candles_4h", "funding_1h", "open_interest_1h")}
    return {
        "timeline": {
            "criteria_published_at": "2030-01-01T00:10:00Z", "criteria_block_confirmed_at": "2030-01-01T02:00:00Z",
            "first_run_at": "2030-01-01T02:30:00Z", "last_run_finished_at": "2030-01-01T08:00:00Z",
            "locked_at": "2030-01-01T11:00:00Z", "rules_published_at": "2030-01-01T11:30:00Z",
            "rules_block_time": "2030-01-01T15:00:00Z", "rules_block_confirmed_at": "2030-01-01T16:00:00Z",
            "judged_at": "2030-03-05T00:00:00Z"},
        "gaps": {period: dict(none_missing) for period in ("claude_data", "before_split", "new_period")},
        "runs": {run_id: run() for run_id in IDS}}


def decide(d):
    return judge.judge(d, LABELS)


class OneRun(unittest.TestCase):
    def outcome(self, one):
        d = data()
        d["runs"]["r01"] = one
        out = decide(d)
        self.assertNotEqual(out["decision"], judge.NO_DECISION, out["reasons"])
        return out["runs"]["r01"]

    def check(self, one, status, reason=None):
        got = self.outcome(one)
        self.assertEqual((got["status"], got["reason"]), (status, reason))
        return got

    def test_return_must_be_above_zero(self):
        self.check(run(ret="0"), "fail", "N13")
        self.check(run(ret="0.000001"), "pass")

    def test_drawdown_of_exactly_20_percent_passes(self):
        self.check(run(drop="0.2"), "pass")
        self.check(run(drop="0.200001"), "fail", "N13")

    def test_nine_trades_are_undecided_and_ten_are_judged(self):
        self.check(run(trades=10), "pass")
        got = self.check(run(trades=9, ret="-0.5", drop="0.5"), "undecided", "N14")
        self.assertEqual((got["return"], got["max_drawdown"]), (F(-1, 2), F(1, 2)))

    def test_zero_trades_keep_their_actual_values(self):
        got = self.check(run(trades=0, ret="0.03"), "undecided", "N14")
        self.assertEqual(got["return"], F(3, 100))

    def test_only_the_rerun_counts(self):
        first = no_final(outside_failure="before_submission", banned_information=True)
        self.check(run([first, attempt()]), "pass")

    def test_failed_rerun_is_left_out(self):
        failed = no_final(outside_failure="before_submission")
        got = self.check({"attempts": [failed, dict(failed)], "backtest": None}, "left_out", "N22")
        self.assertIsNone(got["return"])

    def test_failure_after_the_first_submission_is_left_out_only_without_a_final_version(self):
        self.check({"attempts": [no_final(outside_failure="after_submission")], "backtest": None}, "left_out", "N22")
        self.check(run([attempt(outside_failure="after_submission")]), "pass")

    def test_no_final_rules_or_format_errors_fail_with_zeros(self):
        for one in (no_final(), attempt(format_check="errors"), attempt(format_check="none", rechecks=["none", "errors"])):
            with self.subTest(one):
                got = self.check({"attempts": [one], "backtest": None}, "fail", "N23")
                self.assertEqual((got["return"], got["max_drawdown"], got["trades"]), (0, 0, None))

    def test_missing_format_result_uses_the_rechecks(self):
        self.check(run([attempt(format_check="none", rechecks=["none", "none", "pass"])]), "pass")
        self.check({"attempts": [attempt(format_check="none", rechecks=["none"] * 3)], "backtest": None}, "left_out", "N25")

    def test_other_violation_fails_with_zeros_whatever_the_backtest_says(self):
        got = self.check(run([attempt(other_violation=True)], ret="0.5", trades=30), "fail", "N27")
        self.assertEqual((got["return"], got["max_drawdown"], got["trades"]), (0, 0, None))

    def test_the_first_matching_rule_is_used(self):
        both = {"banned_information": True, "other_violation": True}
        self.check({"attempts": [no_final(outside_failure="after_submission", **both)], "backtest": None}, "left_out", "N26")
        self.check({"attempts": [no_final(outside_failure="after_submission", other_violation=True)], "backtest": None},
                   "left_out", "N22")
        unchecked = attempt(format_check="none", rechecks=["none"] * 3, other_violation=True)
        self.check({"attempts": [unchecked], "backtest": None}, "left_out", "N25")
        service = run([attempt(other_violation=True)])
        service["backtest"] = {"attempts": [{"at": "2030-03-03T01:00:00Z", "status": "service_error"}] * 3, "result": None}
        self.check(service, "left_out", "N29")


class BacktestAttempts(unittest.TestCase):
    def decide(self, statuses, judged_at="2030-03-05T00:00:00Z", at="2030-03-03T01:00:00Z"):
        d = data()
        d["timeline"]["judged_at"] = judged_at
        one = d["runs"]["r01"]["backtest"]
        one["attempts"] = [{"at": at, "status": status} for status in statuses]
        if "ok" not in statuses:
            one["result"] = None
        return decide(d)

    def reason(self, *args, **kw):
        out = self.decide(*args, **kw)
        self.assertNotEqual(out["decision"], judge.NO_DECISION, out["reasons"])
        return out["runs"]["r01"]["status"], out["runs"]["r01"]["reason"]

    def test_third_try_can_succeed(self):
        self.assertEqual(self.reason(["service_error", "service_error", "ok"]), ("pass", None))

    def test_daily_limit_does_not_use_up_a_try(self):
        self.assertEqual(self.reason(["daily_limit"] * 4 + ["service_error", "service_error", "ok"]), ("pass", None))

    def test_three_service_errors_are_left_out(self):
        self.assertEqual(self.reason(["service_error"] * 3), ("left_out", "N29"))

    def test_backtest_that_cannot_run_because_of_the_rules_fails(self):
        self.assertEqual(self.reason(["service_error", "rules_error"]), ("fail", "N23"))

    def test_result_exactly_14_days_after_the_end_counts_and_a_later_one_does_not(self):
        late = "2030-03-20T00:00:00Z"
        self.assertEqual(self.reason(["ok"], late, "2030-03-17T00:00:00Z"), ("pass", None))
        self.assertEqual(self.reason(["ok"], late, "2030-03-17T00:00:01Z"), ("left_out", "N29"))

    def test_unfinished_backtest_waits_until_the_deadline(self):
        self.assertEqual(self.decide(["service_error"])["decision"], judge.NO_DECISION)
        self.assertEqual(self.decide(["daily_limit", "service_error", "service_error"])["decision"], judge.NO_DECISION)
        self.assertEqual(self.decide(["service_error"], "2030-03-17T00:00:00Z")["decision"], judge.NO_DECISION)
        self.assertEqual(self.reason(["service_error"], "2030-03-17T00:00:01Z"), ("left_out", "N29"))

    def test_bad_attempt_lists_are_rejected(self):
        for statuses, at in ((["service_error"] * 4, None), (["ok", "ok"], None), ([], None), (["other"], None),
                             (["ok"], "2030-03-02T23:59:59Z")):
            with self.subTest(statuses=statuses, at=at), self.assertRaises(judge.BadInput):
                self.decide(statuses, **({"at": at} if at else {}))


class Compare(unittest.TestCase):
    def results(self, a, b):
        """a and b: one (return, drawdown, trades) for each run."""
        d = data()
        for ids, specs in ((A_RUNS, a), (B_RUNS, b)):
            for run_id, (ret, drop, trades) in zip(ids, specs):
                d["runs"][run_id] = run(ret=ret, drop=drop, trades=trades)
        return d

    def passes(self, count, win="0.10", lose="-0.10", drop="0"):
        return [(win, drop, 10)] * count + [(lose, drop, 10)] * (10 - count)

    def test_exactly_40_points_is_enough_even_though_floats_would_miss_it(self):
        self.assertLess(0.7 - 0.3, 0.4)
        out = decide(self.results(self.passes(3), self.passes(7)))
        self.assertEqual(out["decision"], judge.BETTER)
        self.assertEqual(decide(self.results(self.passes(7), self.passes(3)))["decision"], judge.WORSE)

    def test_30_points_is_not_enough(self):
        self.assertEqual(decide(self.results(self.passes(4), self.passes(7)))["decision"], judge.CANT_TELL)
        self.assertEqual(decide(self.results(self.passes(7), self.passes(4)))["decision"], judge.CANT_TELL)

    def medians(self, a_return, b_return, a_drop="0", b_drop="0"):
        """Median returns as given. The drawdown makes every run in the losing set fail, so pass share always differs."""
        return self.results([(a_return, a_drop, 10)] * 10, [(b_return, b_drop, 10)] * 10)

    def test_median_return_gap_of_exactly_3_points_is_enough(self):
        self.assertEqual(decide(self.medians("0", "0.03"))["decision"], judge.BETTER)
        self.assertEqual(decide(self.medians("0", "0.029999"))["decision"], judge.CANT_TELL)
        self.assertEqual(decide(self.medians("0.03", "0"))["decision"], judge.WORSE)
        self.assertEqual(decide(self.medians("0.029999", "0"))["decision"], judge.CANT_TELL)

    def test_drawdown_exactly_5_points_higher_is_allowed(self):
        self.assertEqual(decide(self.medians("-0.10", "0.10", "0.10", "0.15"))["decision"], judge.BETTER)
        self.assertEqual(decide(self.medians("-0.10", "0.10", "0.10", "0.150001"))["decision"], judge.CANT_TELL)

    def test_drawdown_does_not_change_a_worse_decision(self):
        self.assertEqual(decide(self.medians("0.10", "-0.10", "0.20", "0"))["decision"], judge.WORSE)

    def test_both_sets_need_six_runs_with_enough_trades(self):
        for short, expected in ((4, judge.BETTER), (5, judge.CANT_TELL)):
            for which in "AB":
                with self.subTest(short=short, which=which):
                    a, b = [("-0.1", "0", 10)] * 10, [("0.1", "0", 10)] * 10
                    chosen = a if which == "A" else b
                    chosen[:short] = [(chosen[0][0], "0", 9)] * short
                    self.assertEqual(decide(self.results(a, b))["decision"], expected)

    def test_left_out_and_failed_runs_do_not_count_as_enough_trades(self):
        for one in (attempt(banned_information=True), no_final(), attempt(other_violation=True)):
            with self.subTest(one):
                d = self.results([("-0.1", "0", 10)] * 10, [("0.1", "0", 10)] * 10)
                for run_id in B_RUNS[:5]:
                    d["runs"][run_id]["attempts"] = [one]
                    if not one["final"]:
                        d["runs"][run_id]["backtest"] = None
                self.assertEqual(decide(d)["sets"]["B"]["runs_with_enough_trades"], 5)
                self.assertEqual(decide(d)["decision"], judge.CANT_TELL)

    def test_undecided_runs_stay_in_the_total_and_left_out_runs_do_not(self):
        d = self.results([("0.1", "0", 10)] * 10, [("0.1", "0", 10)] * 10)
        d["runs"]["r01"] = run(trades=9)
        d["runs"]["r02"]["attempts"] = [attempt(banned_information=True)]
        got = decide(d)["sets"]["A"]
        self.assertEqual((got["pass"], got["undecided"], got["left_out"], got["in_comparison"]), (8, 1, 1, 9))
        self.assertEqual(got["pass_share"], F(8, 9))

    def test_failed_zeros_and_undecided_values_are_in_the_medians(self):
        specs = [("0.10", "0.02", 10)] * 4 + [("0.04", "0.04", 9)] + [("0.10", "0.02", 10)] * 5
        d = self.results(specs, specs)
        for run_id in A_RUNS[5:]:
            d["runs"][run_id] = {"attempts": [no_final()], "backtest": None}
        got = decide(d)["sets"]["A"]
        self.assertEqual((got["median_return"], got["median_max_drawdown"]), (F(2, 100), F(1, 100)))

    def test_a_set_with_every_run_left_out_has_no_values(self):
        d = data()
        for run_id in A_RUNS:
            d["runs"][run_id]["attempts"] = [attempt(banned_information=True)]
        out = decide(d)
        self.assertEqual(out["decision"], judge.CANT_TELL)
        self.assertIsNone(out["sets"]["A"]["pass_share"])


class GapsInTheDecision(unittest.TestCase):
    START = {"claude_data": ms(date(2029, 12, 2)), "before_split": ms(date(2029, 12, 3)), "new_period": S}

    def winner(self):
        d = data()
        for run_id in A_RUNS:
            d["runs"][run_id] = run(ret="-0.1")
        return d

    def test_new_period_over_the_limit_or_unchecked_means_we_cant_tell(self):
        self.assertEqual(decide(self.winner())["decision"], judge.BETTER)
        for value in (None, [S + i * HOUR for i in range(25)]):
            for name in ("candles_1h", "funding_1h", "open_interest_1h"):
                with self.subTest(name=name, unchecked=value is None):
                    d = self.winner()
                    d["gaps"]["new_period"][name] = value
                    self.assertEqual(decide(d)["decision"], judge.CANT_TELL)

    def test_candles_and_funding_use_1_percent_and_open_interest_5_percent(self):
        missing = [S + 2 * i * HOUR for i in range(15)]         # 15 of 1,440 is above 1% and below 5%
        for name, expected in (("candles_1h", judge.CANT_TELL), ("funding_1h", judge.CANT_TELL),
                               ("open_interest_1h", judge.BETTER)):
            with self.subTest(name):
                d = self.winner()
                d["gaps"]["new_period"][name] = missing
                self.assertEqual(decide(d)["decision"], expected)
        d = self.winner()
        d["gaps"]["new_period"]["candles_4h"] = [S + 8 * i * HOUR for i in range(4)]     # 4 of 360 is above 1%
        self.assertEqual(decide(d)["decision"], judge.CANT_TELL)

    def test_each_earlier_period_stops_the_decision_and_hides_performance(self):
        for period in ("claude_data", "before_split"):
            start = self.START[period]
            for value in (None, [start + 2 * i * HOUR for i in range(37)]):
                with self.subTest(period=period, unchecked=value is None):
                    d = self.winner()
                    d["gaps"][period]["open_interest_1h"] = value
                    out = decide(d)
                    self.assertEqual(out["decision"], judge.NO_DECISION)
                    self.assertNotIn("runs", out)
                    self.assertNotIn("sets", out)
            d["gaps"][period]["open_interest_1h"] = [start + 2 * i * HOUR for i in range(36)]
            self.assertEqual(decide(d)["decision"], judge.BETTER)

    def test_periods_are_30_30_and_60_days(self):
        gaps = decide(data())["gaps"]
        self.assertEqual([gaps[p]["candles_1h"]["expected"] for p in ("claude_data", "before_split", "new_period")],
                         [720, 720, 1440])

    def test_every_kind_of_data_is_required(self):
        d = data()
        del d["gaps"]["new_period"]["funding_1h"]
        with self.assertRaises(judge.BadInput):
            decide(d)


class StopsAndBadInput(unittest.TestCase):
    def stopped(self, d):
        out = decide(d)
        self.assertEqual(out["decision"], judge.NO_DECISION)
        self.assertTrue(out["reasons"])
        self.assertNotIn("runs", out)
        self.assertNotIn("sets", out)

    def test_setup_that_does_not_match_stops_everything_even_in_the_first_attempt(self):
        d = data()
        d["runs"]["r07"]["attempts"] = [no_final(setup_ok=False, outside_failure="before_submission"), attempt()]
        self.stopped(d)

    def test_cut_off_fill_list_stops_everything(self):
        d = data()
        d["runs"]["r03"]["backtest"]["result"]["fill_list_truncated"] = True
        self.stopped(d)

    def test_different_backtest_settings_stop_everything(self):
        for name, value in (("requested_start", "2029-12-04"), ("end", "2030-03-02"), ("runner_version", "0.3.1"),
                            ("initial_cash", 100000), ("builder_fee_bps", 1)):
            with self.subTest(name):
                d = data()
                d["runs"]["r03"]["backtest"]["result"][name] = value
                self.stopped(d)

    def test_missing_rerun_stops_everything(self):
        d = data()
        d["runs"]["r03"] = {"attempts": [no_final(outside_failure="before_submission")], "backtest": None}
        self.stopped(d)

    def test_no_money_left_at_the_split_stops_everything(self):
        d = data()
        for row in d["runs"]["r03"]["backtest"]["result"]["equity_daily"][1:]:
            row[1] = 0
        self.stopped(d)

    def test_rerun_is_rejected_unless_an_outside_failure_came_before_submission(self):
        for first in (attempt(), no_final(), no_final(outside_failure="after_submission")):
            with self.subTest(first), self.assertRaises(judge.BadInput):
                d = data()
                d["runs"]["r03"]["attempts"] = [first, attempt()]
                decide(d)

    def test_incomplete_or_contradictory_runs_are_rejected(self):
        failed = no_final(outside_failure="before_submission")
        bad = {
            "three attempts": {"attempts": [failed, failed, attempt()], "backtest": None},
            "no attempts": {"attempts": [], "backtest": None},
            "final rules after a failure before submission":
                {"attempts": [failed, attempt(outside_failure="before_submission")], "backtest": backtest()},
            "final rules with no check": {"attempts": [attempt(format_check=None)], "backtest": backtest()},
            "unfinished rechecks": {"attempts": [attempt(format_check="none", rechecks=["none"])], "backtest": None},
            "recheck after a result":
                {"attempts": [attempt(format_check="none", rechecks=["pass", "pass"])], "backtest": backtest()},
            "recheck that wasn't needed": {"attempts": [attempt(rechecks=["errors"])], "backtest": None},
            "missing backtest": {"attempts": [attempt()], "backtest": None},
            "not true or false": {"attempts": [attempt(banned_information="no")], "backtest": backtest()},
            "unknown field": {"attempts": [attempt(note="x")], "backtest": backtest()},
        }
        for name, one in bad.items():
            with self.subTest(name), self.assertRaises(judge.BadInput):
                d = data()
                d["runs"]["r03"] = one
                decide(d)

    def test_all_twenty_runs_are_required(self):
        d = data()
        del d["runs"]["r20"]
        with self.assertRaises(judge.BadInput):
            decide(d)


class Timeline(unittest.TestCase):
    def decision(self, **changes):
        d = data()
        d["timeline"].update(changes)
        return decide(d)["decision"]

    def test_lock_and_publishing_must_be_between_midnight_and_noon(self):
        noon = "2030-01-01T12:00:00Z"
        self.assertNotEqual(self.decision(locked_at=noon, rules_published_at=noon), judge.NO_DECISION)
        self.assertEqual(self.decision(rules_published_at="2030-01-01T12:00:01Z"), judge.NO_DECISION)
        self.assertEqual(self.decision(locked_at="2030-01-01T12:00:01Z", rules_published_at="2030-01-01T12:00:02Z"),
                         judge.NO_DECISION)

    def test_lock_at_exactly_midnight_uses_the_next_midnight(self):
        self.assertEqual(judge.split_date(judge.when("2030-01-01T00:00:00Z", "t")), SPLIT)
        self.assertEqual(judge.split_date(judge.when("2030-01-01T11:59:59Z", "t")), SPLIT)

    def test_lock_must_be_within_72_hours_of_the_first_run(self):
        early = {"criteria_published_at": "2029-12-29T00:00:00Z", "criteria_block_confirmed_at": "2029-12-29T10:00:00Z"}
        shared = data()
        shared["timeline"].update(early, first_run_at="2029-12-29T11:00:00Z")
        self.assertNotEqual(decide(shared)["decision"], judge.NO_DECISION)
        shared["timeline"]["first_run_at"] = "2029-12-29T10:59:59Z"
        self.assertEqual(decide(shared)["decision"], judge.NO_DECISION)

    def test_block_must_be_two_hours_before_the_split_and_confirmed_by_then(self):
        self.assertNotEqual(self.decision(rules_block_time="2030-01-01T22:00:00Z",
                                          rules_block_confirmed_at="2030-01-02T00:00:00Z"), judge.NO_DECISION)
        self.assertEqual(self.decision(rules_block_time="2030-01-01T22:00:01Z",
                                       rules_block_confirmed_at="2030-01-01T23:00:00Z"), judge.NO_DECISION)
        self.assertEqual(self.decision(rules_block_confirmed_at="2030-01-02T00:00:01Z"), judge.NO_DECISION)
        self.assertEqual(self.decision(rules_block_time=None), judge.NO_DECISION)
        self.assertEqual(self.decision(rules_block_confirmed_at=None), judge.NO_DECISION)

    def test_criteria_proof_and_first_run_must_be_in_order_on_one_utc_date(self):
        self.assertEqual(self.decision(criteria_block_confirmed_at=None), judge.NO_DECISION)
        self.assertEqual(self.decision(criteria_block_confirmed_at="2030-01-01T02:30:01Z"), judge.NO_DECISION)
        self.assertEqual(self.decision(criteria_published_at="2029-12-31T23:59:59Z"), judge.NO_DECISION)

    def test_runs_must_finish_before_the_lock(self):
        self.assertEqual(self.decision(last_run_finished_at="2030-01-01T11:00:01Z"), judge.NO_DECISION)

    def test_no_decision_before_the_new_period_ends(self):
        self.assertEqual(self.decision(judged_at="2030-03-02T23:59:59Z"), judge.NO_DECISION)

    def test_times_must_be_utc(self):
        for bad in ("2030-01-01T11:00:00", "2030-01-01T11:00:00+09:00", "soon", 5):
            with self.subTest(bad), self.assertRaises(judge.BadInput):
                self.decision(locked_at=bad)


class LabelsAndFiles(unittest.TestCase):
    def raw(self, labels=LABELS, nonce="ab" * 32):
        return json.dumps({"nonce": nonce, "labels": labels}).encode()

    def test_labels_must_match_the_hash_published_first(self):
        raw = self.raw()
        self.assertEqual(judge.read_labels(raw, hashlib.sha256(raw).hexdigest()), LABELS)
        with self.assertRaises(judge.BadInput):
            judge.read_labels(raw + b" ", hashlib.sha256(raw).hexdigest())

    def test_labels_need_ten_runs_in_each_set_and_a_32_byte_random_value(self):
        for raw in (self.raw({**LABELS, "r01": "B"}), self.raw({k: v for k, v in LABELS.items() if k != "r01"}),
                    self.raw(nonce="ab"), self.raw(nonce="zz" * 32)):
            with self.subTest(raw[:30]), self.assertRaises(judge.BadInput):
                judge.read_labels(raw, hashlib.sha256(raw).hexdigest())

    def test_command_reads_decimals_exactly_and_prints_the_decision(self):
        d = data()
        for run_id in B_RUNS:
            d["runs"][run_id] = run(ret="0.08")
        for run_id in A_RUNS:
            d["runs"][run_id] = run(ret="-0.1")
        raw = self.raw()
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder, name) for name in ("input.json", "labels.json", "labels.sha256")]
            paths[0].write_text(json.dumps(d, default=float))
            paths[1].write_bytes(raw)
            paths[2].write_text(hashlib.sha256(raw).hexdigest() + "  labels.json\n")
            command = [sys.executable, "-B", judge.__file__, *map(str, paths)]
            done = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            out = json.loads(done.stdout)
            self.assertEqual(out["decision"], judge.BETTER)
            self.assertEqual(out["sets"]["B"]["median_return"], {"exact": "2/25", "percent": "8.0000"})
            self.assertEqual(list(out["runs"]), IDS)
            paths[0].write_text('{"runs": {}, "runs": {}}')
            done = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stdout), (2, ""))
            self.assertIn("Input error", done.stderr)


if __name__ == "__main__":
    unittest.main()
