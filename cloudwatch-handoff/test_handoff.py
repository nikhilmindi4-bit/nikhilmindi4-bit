import io
import unittest
from pathlib import Path

from handoff import parse_time, report


class HandoffTests(unittest.TestCase):
    cutoff = parse_time("2026-02-09T09:30:00Z")

    def render(self, *events):
        data = "timestamp,alarm,state\n" + "".join(
            f"2026-02-09T09:{minute}:00Z,api,{state}\n" for minute, state in events
        )
        return report(io.StringIO(data), self.cutoff)

    def test_sample_matches_published_report(self):
        with open("sample.csv") as stream:
            self.assertEqual(report(stream, self.cutoff) + "\n", Path("REPORT.md").read_text())

    def test_duplicate_and_delayed_events(self):
        text = self.render(("15", "OK"), ("05", "ALARM"), ("05", "ALARM"), ("07", "ALARM"))
        self.assertIn("| 10.0 |", text)
        self.assertEqual(text.count("| Recovered |"), 1)

    def test_gap_never_implies_recovery(self):
        text = self.render(("01", "ALARM"), ("02", "INSUFFICIENT_DATA"), ("03", "OK"))
        self.assertIn("| Interrupted |", text)
        self.assertNotIn("| Recovered |", text)

    def test_future_recovery_excluded(self):
        self.assertIn("| Open |", self.render(("20", "ALARM"), ("31", "OK")))

    def test_offset(self):
        self.assertEqual(self.cutoff, parse_time("2026-02-09T15:00:00+05:30"))

    def test_conflict(self):
        with self.assertRaises(ValueError):
            self.render(("01", "OK"), ("01", "ALARM"))

    def test_invalid_state(self):
        with self.assertRaises(ValueError):
            self.render(("10", "UNKNOWN"))
