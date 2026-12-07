import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from sgp4.api import Satrec

import standalone_monitor as m

# WorldView-3, epoch 2026-12-07
TLE = ("1 40115U 14048A   26341.25781088  .00000854  00000+0  10658-3 0  9992",
       "2 40115  97.8602  53.5955 0001633  82.7480 277.3920 14.84948199667599")
AOI = {"min_lat": 9.0, "max_lat": 21.0, "min_lon": 90.0, "max_lon": 105.0}
START = datetime(2026, 12, 7, tzinfo=timezone.utc)
CONFIG = {"aoi_bounds": AOI, "satellites": {"WORLDVIEW-3": 40115},
          "notification_delay_minutes": 5, "check_interval_minutes": 5}


def passes(days=3):
    return m.find_passes(Satrec.twoline2rv(*TLE), AOI, START, START + timedelta(days=days))


class PredictionTest(unittest.TestCase):
    def test_subpoint_is_plausible(self):
        satrec = Satrec.twoline2rv(*TLE)
        for minutes in range(0, 200, 7):
            lat, lon, alt = m.subpoint(satrec, START + timedelta(minutes=minutes))
            self.assertLessEqual(abs(lat), 83)
            self.assertLessEqual(abs(lon), 180)
            self.assertTrue(580 < alt < 660, alt)

    def test_passes_are_short_and_inside_aoi(self):
        found = passes()
        self.assertTrue(found)
        for p in found:
            self.assertTrue(m.in_aoi(p["lat"], p["lon"], AOI))
            self.assertLess(p["end"] - p["start"], timedelta(minutes=6))


class AlertTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for target, value in [("STATE_PATH", Path(tmp.name) / "state.json"),
                              ("get_tles", lambda *a: {"WORLDVIEW-3": TLE})]:
            patcher = mock.patch.object(m, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.now = passes()[0]["start"] - timedelta(minutes=7)

    def run_at(self, now, sent_ok=True):
        with mock.patch.object(m, "send_telegram_message", return_value=sent_ok) as send, \
             mock.patch.object(m.time, "sleep"):
            m.check_once(CONFIG, "token", "chat", now)
        return send.call_count

    def test_one_alert_per_pass(self):
        self.assertEqual(self.run_at(self.now), 1)
        self.assertEqual(self.run_at(self.now + timedelta(minutes=5)), 0)

    def test_failed_send_is_retried(self):
        self.assertEqual(self.run_at(self.now, sent_ok=False), 1)
        self.assertEqual(self.run_at(self.now + timedelta(minutes=5)), 1)


if __name__ == "__main__":
    unittest.main()
