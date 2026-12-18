import json
import os
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

from celebration.media import Playback, prepare_photo
from celebration.model import ROOT, birthday_stats, load_settings, resource


class CalendarTests(unittest.TestCase):
    def test_midnight_and_rollover(self):
        dob = date(2000, 3, 25)
        before = birthday_stats(dob, datetime(2026, 3, 24, 23, 59, 59))
        self.assertEqual(before.remaining, (0, 0, 0, 1))
        self.assertEqual(before.age[:2], (25, 311))
        today = birthday_stats(dob, datetime(2026, 3, 25, 12, 0, 17))
        self.assertTrue(today.today)
        self.assertEqual(today.age[:2], (26, 312))
        self.assertEqual(today.age[-1] % 60, 17)
        self.assertEqual(today.age[2], today.age[3] // 7)
        self.assertEqual(birthday_stats(dob, datetime(2026, 3, 26)).turning, 27)

    def test_leap_day(self):
        dob = date(2000, 2, 29)
        self.assertTrue(birthday_stats(dob, datetime(2024, 2, 29)).today)
        self.assertEqual(birthday_stats(dob, datetime(2025, 2, 28)).age[0], 24)
        self.assertTrue(birthday_stats(dob, datetime(2025, 3, 1)).today)

    def test_days_over_dst(self):
        self.assertEqual(birthday_stats(date(2024, 3, 9), datetime(2024, 3, 11)).age[3], 2)


class Resources(unittest.TestCase):
    def test_media_independent_of_working_directory(self):
        start = Path.cwd()
        with tempfile.TemporaryDirectory() as folder:
            try:
                os.chdir(folder)
                cfg = load_settings()
                self.assertTrue(cfg.music.is_file() and cfg.video.is_file())
                self.assertEqual(len(cfg.photos), 6)
                for photo in cfg.photos:
                    image = prepare_photo(photo, (220, 220))
                    self.assertLessEqual(max(image.size), 220)
            finally:
                os.chdir(start)

    def test_settings_validation(self):
        with self.assertRaises(ValueError):
            resource(ROOT, "../outside.jpg")
        config = json.loads((ROOT / "settings.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.json"
            for key, value in [("dob", "2021-02-29"), ("name", ""), ("slideMs", -1), ("photos", "a")]:
                path.write_text(json.dumps({**config, key: value}))
                with self.assertRaises(ValueError):
                    load_settings(path)

    def test_no_binding(self):
        with patch.dict("sys.modules", {"vlc": None}):
            player = Playback()
        self.assertFalse(player.start(None))
        self.assertIn("VLC", player.error)
        player.close()
        player.close()
