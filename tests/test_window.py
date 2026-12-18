"""Exercise real Tk events. Set BIRTHDAY_TEST_VLC=1 to require real codecs."""

import gc
import os
import tempfile
import time
import tkinter as tk
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from celebration.app import BirthdayApp
from celebration.media import Playback
from celebration.model import birthday_stats, load_settings


class WindowTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args[1])
        self.cfg = load_settings()
        self.app = None

    def launch(self, player=None, clock=birthday_stats):
        if player is None:
            with patch.dict("sys.modules", {"vlc": None}):
                player = Playback()
        self.app = BirthdayApp(self.root, self.cfg, player, clock=clock)
        self.root.focus_force()
        self.pump(0.16)
        return self.app

    def tearDown(self):
        if self.app:
            self.app.close()
            self.assertFalse(self.app.jobs.pending)
        else:
            self.root.destroy()
        self.root.report_callback_exception = None
        self.assertEqual(self.errors, [])
        # Collect references to destroyed Tcl interpreters on the Tk thread.
        self.root = self.app = None
        gc.collect()

    def pump(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.root.update()
            time.sleep(0.01)

    def until(self, check, seconds=6):
        end = time.monotonic() + seconds
        while not check() and time.monotonic() < end:
            self.pump(0.03)
        self.assertTrue(check())

    def click(self, key):
        c = self.app.canvas
        item, *_ = c.buttons[key]
        x1, y1, x2, y2 = c.bbox(item)
        c.event_generate("<Button-1>", x=(x1 + x2) // 2, y=(y1 + y2) // 2)
        self.root.update()

    def key(self, key):
        self.app.canvas.event_generate(f"<KeyPress-{key}>")
        self.root.update()

    def test_no_vlc_resize_stats_and_keys(self):
        a = self.launch()
        self.assertIn("VLC", a.notice)
        for size in ("650x480", "1120x760", "790x570"):
            self.root.geometry(size)
            self.pump(0.15)
            for item, *_ in a.canvas.buttons.values():
                x1, y1, x2, y2 = a.canvas.bbox(item)
                self.assertTrue(0 <= x1 < x2 <= a.canvas.w and 0 <= y1 < y2 <= a.canvas.h)
        self.click("motion")
        self.assertFalse(a.canvas.motion)
        self.key("f")
        self.assertTrue(a.fullscreen)
        self.click("fullscreen")
        self.assertFalse(a.fullscreen)
        self.key("Tab")
        self.assertIsNotNone(a.canvas.focused)
        self.click("stats")
        self.click("stat3")
        self.assertEqual(a.rotation, 1)
        self.click("home")
        self.click("start")
        self.key("s")
        self.assertEqual(a.stage, "greeting")
        self.pump(1.15)
        self.assertEqual(a.stage, "greeting")
        self.click("skip")
        self.click("skip")
        self.click("skip")
        self.assertEqual(a.stage, "finale")
        self.click("replay")
        self.assertIn("skip", a.canvas.buttons)
        self.click("exit")
        self.assertEqual(a.stage, "welcome")
        self.assertNotIn("stage", a.jobs.pending)

    def test_album_pause_navigation_and_cleanup(self):
        self.cfg = replace(self.cfg, slide_ms=500)
        a = self.launch()
        a.show("album")
        self.until(lambda: a.photo is not None)
        self.key("p")
        self.pump(0.7)
        self.assertEqual(a.index, 0)
        self.click("next")
        self.until(lambda: a.future is None)
        self.assertEqual(a.index, 1)
        self.key("Left")
        self.until(lambda: a.future is None)
        self.assertEqual(a.index, 0)
        self.click("prev")
        self.assertEqual(a.index, 5)
        self.click("pause")
        self.until(lambda: a.stage == "finale")
        self.assertTrue(a.canvas.confetti)
        self.click("replay")
        self.assertFalse(a.canvas.confetti)

    def test_automatic_sequence_and_damaged_media(self):
        with tempfile.TemporaryDirectory() as folder:
            invalid = Path(folder) / "bad.jpg"
            invalid.write_text("not a photo")
            self.cfg = replace(
                self.cfg, count=1, text_ms=80, photos=(invalid, invalid.with_name("missing.jpg"))
            )
            a = self.launch(clock=lambda dob: birthday_stats(dob, datetime(2026, 3, 25)))
            self.assertTrue(a.stats.today)
            self.click("start")
            self.until(lambda: a.failed)
            self.until(lambda: a.stage == "finale")
            self.assertFalse(a.player.player)

    @unittest.skipUnless(os.getenv("BIRTHDAY_TEST_VLC"), "Optional real VLC playback")
    def test_native_media(self):
        options = ["--aout=dummy"]
        if os.getenv("BIRTHDAY_TEST_VOUT"):
            options.append("--vout=" + os.environ["BIRTHDAY_TEST_VOUT"])
        a = self.launch(Playback(*options))
        self.assertIsNotNone(a.player.instance, a.player.error)
        self.click("music")
        self.until(lambda: a.player.player.get_time() > 50)
        self.key("m")
        self.assertFalse(a.music_on)
        self.key("m")
        self.click("start")
        for _ in range(4):
            self.click("skip")
        self.assertEqual(a.stage, "film")
        self.until(lambda: a.player.player.get_time() > 50, 12)
        self.assertEqual(a.player.player.video_get_size(0), (1920, 1080))
        self.key("space")
        self.until(lambda: a.player.state == "paused")
        self.click("video")
        self.until(lambda: a.player.state == "playing")
        a.view.volume.set(35)
        self.pump(0.2)
        self.assertEqual(a.player.volume, 35)
        a.player.player.set_time(a.player.player.get_length() - 750)
        self.until(lambda: a.stage == "finale", 12)
        self.click("replay")
        self.assertTrue(a.music_on)
        a.show("film")
        self.click("skip")
        self.assertIsNone(a.player.player)
