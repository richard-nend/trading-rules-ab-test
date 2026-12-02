"""Tests for convert.py. Every value here is made up. None comes from a real backtest or test run."""
import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

import convert
import judge
import test_judge

START = "2029-12-03"
REMOVED = {"side": "SIDE", "price": "PRICE", "qty": "QTY", "fee": "FEE", "grade": "GRADE", "liquidation": False, "at": "AT"}


def response():
    """A made-up response with the fields the code needs and some it must leave out."""
    result = test_judge.backtest()["result"]
    return {
        "tool": "backtest_result", "status": "ok", "summary": "SUMMARY", "meta": {"request_id": "REQUEST"},
        "data": {
            "strategy": {"id": "STRATEGY"}, "window_limited": None,
            "metrics": {"full": {"sharpe": 1.5},
                        "equity_daily": [[day, float(value)] for day, value in result["equity_daily"]]},
            "meta": {"flags": {}, "backtest": {"runner_version": "0.3.0", "trade_start": START, "end": result["end"],
                                               "initial_cash": 10000.0, "builder_fee_bps": 0.0, "warmup_days": 7}},
            "fill_list": [{**fill, **REMOVED} for fill in result["fill_list"]],
            "fill_list_truncated": False}}


def converted(value, requested_start=START):
    raw = value if isinstance(value, bytes) else json.dumps(value).encode()
    return convert.convert(raw, requested_start)


def change(value, path, new):
    """Return a copy with one value replaced. Use DELETE to remove it."""
    value = copy.deepcopy(value)
    *parents, last = path
    target = value
    for key in parents:
        target = target[key]
    if new is DELETE:
        del target[last]
    else:
        target[last] = new
    return value


DELETE = object()
BACKTEST = ("data", "meta", "backtest")
EQUITY = ("data", "metrics", "equity_daily")
FILLS = ("data", "fill_list")


class Convert(unittest.TestCase):
    def test_output_has_only_the_fields_judge_uses(self):
        expected = test_judge.backtest()["result"]
        self.assertEqual(judge.load_json(converted(response())), expected)

    def test_judge_gets_the_same_decision_from_the_converted_result(self):
        d = test_judge.data()
        before = test_judge.decide(d)
        for one in d["runs"].values():
            one["backtest"]["result"] = judge.load_json(converted(response()))
        self.assertEqual(test_judge.decide(d), before)

    def test_sizes_prices_and_other_fields_are_left_out(self):
        text = converted(response())
        for hidden in ("SIDE", "PRICE", "QTY", "FEE", "GRADE", "AT\"", "liquidation", "SUMMARY", "REQUEST", "STRATEGY", "sharpe"):
            with self.subTest(hidden):
                self.assertNotIn(hidden, text)

    def test_numbers_are_copied_exactly_as_written(self):
        for number in ("10000.10", "9999.123456789012345678901", "1.00e4", "-0.50", "12345678901234567890"):
            raw = json.dumps(change(response(), (*EQUITY, 5, 1), "NUMBER")).replace('"NUMBER"', number).encode()
            with self.subTest(number):
                text = converted(raw)
                self.assertIn(f'["2029-12-08", {number}]', text)
                self.assertEqual(judge.load_json(text)["equity_daily"][5][1], F(number))

    def test_fills_keep_their_order_including_those_before_the_split(self):
        fills = [test_judge.fill(test_judge.S + 5, "open", "X"), test_judge.fill(test_judge.S - 5, "open"),
                 test_judge.fill(test_judge.S - 5, "add"), test_judge.fill(test_judge.S - 5, "reduce")]
        got = judge.load_json(converted(change(response(), FILLS, [{**f, **REMOVED} for f in fills])))
        self.assertEqual(got["fill_list"], fills)

    def test_a_cut_off_list_stays_marked(self):
        got = judge.load_json(converted(change(response(), ("data", "fill_list_truncated"), True)))
        self.assertIs(got["fill_list_truncated"], True)

    def test_no_fills_is_allowed(self):
        self.assertEqual(judge.load_json(converted(change(response(), FILLS, [])))["fill_list"], [])

    def test_requested_start_comes_from_our_request_not_the_response(self):
        got = judge.load_json(converted(change(response(), (*BACKTEST, "trade_start"), "2029-12-10"), START))
        self.assertEqual((got["requested_start"], got["trade_start"]), (START, "2029-12-10"))


class Rejected(unittest.TestCase):
    def rejected(self, value, requested_start=START):
        with self.assertRaises(judge.BadInput) as caught:
            converted(value, requested_start)
        return str(caught.exception)

    def test_every_needed_field_must_be_there(self):
        paths = [("status",), ("data",), ("data", "metrics"), EQUITY, ("data", "meta"), BACKTEST,
                 ("data", "window_limited"), ("data", "fill_list_truncated"), FILLS,
                 *[(*BACKTEST, name) for name in ("runner_version", "trade_start", "end", "initial_cash", "builder_fee_bps")],
                 *[(*FILLS, 0, name) for name in ("ts_ms", "instrument", "action")]]
        for path in paths:
            with self.subTest(path):
                self.assertIn(path[-1], self.rejected(change(response(), path, DELETE)))

    def test_wrong_types_and_values_are_rejected(self):
        dates = [None, 5, "2029-13-01", "20291203", "2029-12-03T00:00:00Z"]
        numbers = [None, True, "10000", [10000]]
        cases = {
            ("data",): [None, []], ("data", "metrics"): [None, []], ("data", "meta"): [None, []], BACKTEST: [None, []],
            (*BACKTEST, "runner_version"): [None, 3, 0.3, ""],
            (*BACKTEST, "trade_start"): dates, (*BACKTEST, "end"): dates, (*EQUITY, 0, 0): dates,
            (*BACKTEST, "initial_cash"): numbers, (*BACKTEST, "builder_fee_bps"): numbers, (*EQUITY, 0, 1): numbers,
            EQUITY: [None, {}, []], (*EQUITY, 0): [None, [], [START], [START, 1, 2], {"a": 1, "b": 2}],
            ("data", "fill_list_truncated"): [None, 0, "false"],
            FILLS: [None, {}], (*FILLS, 0): [None, []],
            (*FILLS, 0, "ts_ms"): [None, True, 1.0, "1"], (*FILLS, 0, "instrument"): [None, 1, 1.5, ""],
            (*FILLS, 0, "action"): [None, 1, [], "buy"],
        }
        for path, values in cases.items():
            for value in values:
                with self.subTest(path=path, value=value):
                    self.rejected(change(response(), path, value))
        for value in dates:
            with self.subTest(requested_start=value):
                self.rejected(response(), value)
        self.rejected([])

    def test_only_a_finished_response_is_accepted(self):
        for status in ("pending", "error", None):
            with self.subTest(status):
                self.rejected(change(response(), ("status",), status))

    def test_changed_backtests_are_rejected(self):
        for path, value in ((("data", "window_limited"), {"max_days": 30, "from": START}),
                            (("data", "meta", "stress"), {"cost_multiplier": 2}),
                            (("data", "meta", "risk_override"), {})):
            with self.subTest(path):
                self.assertIn(path[-1], self.rejected(change(response(), path, value)))

    def test_repeated_fields_and_nan_are_rejected(self):
        raw = json.dumps(response())
        self.rejected(raw.replace('"status": "ok"', '"status": "error", "status": "ok"').encode())
        self.rejected(json.dumps(change(response(), (*EQUITY, 5, 1), float("nan"))).encode())


class Command(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.saved, self.out = Path(folder.name, "saved.json"), Path(folder.name, "result.json")
        self.saved.write_text(json.dumps(response()))

    def run_main(self, *args):
        err, out = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            code = convert.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def test_command_writes_the_result_and_shows_nothing(self):
        before = self.saved.read_bytes()
        command = [sys.executable, "-B", convert.__file__, str(self.saved), START, str(self.out)]
        done = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))
        self.assertEqual(judge.load_json(self.out.read_bytes()), test_judge.backtest()["result"])
        self.assertEqual(self.saved.read_bytes(), before)

    def test_existing_files_are_never_replaced(self):
        self.out.write_text("keep")
        before = self.saved.read_bytes()
        for target in (self.out, self.saved):
            with self.subTest(target.name):
                code, out, err = self.run_main(self.saved, START, target)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("Input error", err)
        self.assertEqual((self.out.read_text(), self.saved.read_bytes()), ("keep", before))

    def test_bad_input_leaves_no_file_and_shows_no_values(self):
        bad = change(response(), (*EQUITY, 5, 1), "SECRET")
        for text in (json.dumps(bad), '{"status": SECRET', ""):
            self.saved.write_text(text)
            with self.subTest(text[:20]):
                code, out, err = self.run_main(self.saved, START, self.out)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("Input error", err)
                self.assertNotIn("SECRET", err)
                self.assertFalse(self.out.exists())

    def test_wrong_number_of_arguments_shows_the_usage(self):
        code, out, err = self.run_main(self.saved)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("Usage", err)


if __name__ == "__main__":
    unittest.main()
