import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("alerts", Path(__file__).parents[1] / "check-alerts.py")
alerts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(alerts)


class AlertTest(unittest.TestCase):
    def test_sustained_incident_retries_when_disconnected_and_rearms_after_recovery(self):
        state = {}
        sends = []
        def send(message):
            sends.append(message)
            if len(sends) == 1:
                raise OSError("disconnected")

        def tick(now, active):
            alerts.evaluate(state, {"disk": (active, 2, "Disk")}, now, lambda: None, send)

        tick(1, True)
        self.assertEqual(sends, [])
        tick(61, True)
        tick(121, True)
        self.assertEqual(sends, ["Disk"])
        tick(361, True)
        tick(421, True)
        self.assertEqual(sends, ["Disk", "Disk"])
        tick(481, False)
        tick(541, True)
        tick(601, True)
        self.assertEqual(sends, ["Disk", "Disk", "Disk"])

    def test_detects_successful_slow_writes_without_interpreting_unauthenticated_reads(self):
        state = {}
        proxy_log = (
            'stamp 1 - user [date] "GET /api/pods HTTP/1.1" 401 0 "-" "-"\n'
            'stamp green_stock_write status=200 seconds=4.123\n'
        )
        with patch.object(alerts, "run", side_effect=["level=ok api_status=200 api_seconds=0.2", proxy_log]):
            result = alerts.green_conditions(state, 1000)
        self.assertTrue(result["writes"][0])
        self.assertFalse(result["api"][0])
