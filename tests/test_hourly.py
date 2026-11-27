import unittest
from datetime import timedelta

from market_sentinel import hourly, scheduled_report as worker
import test_preclose as preview
from test_preclose import NOW, snapshot


class HourlyWorkerTests(unittest.TestCase):
    setUp = preview.WorkerTests.setUp
    saved = preview.WorkerTests.saved

    def test_quiet_scan_crossing_and_restart(self):
        (self.root / "aristopaper-hourly").touch()
        first = NOW.replace(hour=10, minute=0)
        report = snapshot()
        self.preview.return_value = report
        for row in report["results"]:
            row.update(previous_k=22, completed_history_through="2026-10-30",
                       data_timestamp=first.isoformat())
            row["latest"]["k"] = 21
        worker.run_once(self.root, first)
        self.assertEqual(self.saved()["deliveries"]["2026-11-02:preclose-1000"]["status"], "scanned")
        self.send.assert_not_called()
        second = first + timedelta(hours=1)
        for row in report["results"]:
            row["data_timestamp"] = second.isoformat()
        report["results"][0]["latest"]["k"] = 19
        worker.run_once(self.root, second)
        self.assertEqual(self.send.call_args.args[2], hourly.TITLE)
        self.assertIn("21.00→19.00", self.send.call_args.args[3])
        worker.run_once(self.root, second + timedelta(minutes=1))
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(self.preview.call_count, 2)

    def test_early_close_uses_final_slot_and_stops_at_bell(self):
        sessions = {"2026-11-02": {"start": "09:30", "end": "13:00"}}
        day = NOW.date()
        slot, = worker.due_previews(NOW.replace(hour=12, minute=30), day, sessions, hourly=True)
        self.assertTrue(slot["final"])
        self.assertEqual(slot["id"], "2026-11-02:preclose")
        self.assertEqual(worker.due_previews(NOW.replace(hour=13, minute=0), day, sessions, hourly=True), [])
