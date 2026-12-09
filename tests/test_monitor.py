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


class EnvironmentAlertTest(unittest.TestCase):
    CONFIG = {"air_quality": {"enable": True, "check_interval_minutes": 30,
                              "pm25_thresholds": {"warning": 15, "alert": 50, "severe": 75, "emergency": 100},
                              "telegram_alert_when_above": 25}}
    T0 = datetime(2026, 12, 9, tzinfo=timezone.utc)

    def run_check(self, pm25, now, sent, state_path):
        import pm25_monitor
        data = lambda thresholds=None: {
            "pm25": pm25, "source": "test", "category": pm25_monitor.calculate_aqi_category(pm25),
            "status": pm25_monitor.check_pm25_thresholds({"pm25": pm25}, thresholds)}
        with mock.patch.object(m, "ENV_STATE_PATH", state_path), \
             mock.patch("pm25_monitor.fetch_pm25", side_effect=data), \
             mock.patch.object(m, "send_telegram_message", side_effect=lambda *a: sent.append(a[2]) or True):
            return m.check_environment(self.CONFIG, "t", "c", now, False)

    def test_pm25_alert_sent_once_then_on_level_change(self):
        with TemporaryDirectory() as d:
            path, sent = Path(d) / "env.json", []
            self.run_check(10, self.T0, sent, path)                              # below 25: silent
            self.assertEqual(sent, [])
            self.run_check(30, self.T0 + timedelta(minutes=30), sent, path)      # crosses 25: send
            self.assertEqual(len(sent), 1)
            self.run_check(32, self.T0 + timedelta(minutes=60), sent, path)      # same level: no repeat
            self.assertEqual(len(sent), 1)
            self.run_check(60, self.T0 + timedelta(minutes=90), sent, path)      # level up: send
            self.assertEqual(len(sent), 2)
            self.run_check(60, self.T0 + timedelta(hours=8), sent, path)         # cooldown passed: send
            self.assertEqual(len(sent), 3)

    def test_interval_is_respected(self):
        with TemporaryDirectory() as d:
            path, sent = Path(d) / "env.json", []
            self.run_check(60, self.T0, sent, path)
            self.run_check(90, self.T0 + timedelta(minutes=5), sent, path)       # too soon to check
            self.assertEqual(len(sent), 1)

    def test_failure_is_reported(self):
        with TemporaryDirectory() as d:
            with mock.patch.object(m, "ENV_STATE_PATH", Path(d) / "env.json"), \
                 mock.patch("pm25_monitor.fetch_pm25", return_value={"error": "down"}), \
                 mock.patch("sys.stderr") as err:
                self.assertFalse(m.check_environment(self.CONFIG, "t", "c", self.T0, False))
            self.assertTrue(err.write.called)


if __name__ == "__main__":
    unittest.main()
