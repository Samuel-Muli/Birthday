"""Orchestration for the Tk application. Only the main thread touches Tk."""

import random
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from time import monotonic

from PIL import Image

from .media import Playback, prepare_photo
from .model import ROOT, birthday_stats
from .scene import NAVY
from .timers import Jobs
from .views import Views


class BirthdayApp:
    sequence = ("count", "greeting", "name", "album", "film", "finale")

    def __init__(self, root, config, player=None, clock=birthday_stats):
        self.root, self.config, self.clock = root, config, clock
        self.stats = clock(config.dob)
        self.jobs = Jobs(root)
        self.player = player or Playback()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="photo")
        self.future = self.photo = None
        self.stage = "welcome"
        self.notice = ""
        self.fullscreen = self.music_on = self.paused = self.failed = self.closed = False
        self.music_preference = None
        self.rotation = self.index = 0
        self.photos = []
        self.number = self.tick_start = 0
        root.title("Birthday Surprise")
        root.configure(bg=NAVY)
        root.minsize(650, 480)
        w, h = min(1100, root.winfo_screenwidth() - 40), min(720, root.winfo_screenheight() - 80)
        root.geometry(f"{w}x{h}")
        self.icon = tk.PhotoImage(file=str(ROOT / "assets/icon.png"))
        root.iconphoto(True, self.icon)
        self.view = Views(self)
        self.canvas = self.view.canvas
        self.canvas.bind("<Configure>", self.resize)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<KeyPress>", self.key)
        self.canvas.focus_set()
        self.jobs.after("draw", 30, self.view.draw)
        self.jobs.after("clock", 1000, self.update_clock)
        self.jobs.after("animate", 100, self.animate)
        if not self.player.instance:
            self.notify(self.player.error)

    def resize(self, event):
        self.jobs.after("draw", 60, self.view.draw)

    def notify(self, message):
        self.notice = message
        self.view.status()
        if message:
            self.jobs.after("notice", 5000, lambda: self.notify(""))

    def update_clock(self):
        old = self.stats
        self.stats = self.clock(self.config.dob)
        if (old.today, old.birthday) != (self.stats.today, self.stats.birthday):
            self.view.draw()
        else:
            self.view.update_values()
        self.jobs.after("clock", 1000, self.update_clock)

    def animate(self):
        if not self.canvas.motion:
            return
        self.view.animate()
        fast = self.stage == "count" or self.canvas.confetti
        self.jobs.after("animate", 40 if fast else 180, self.animate)

    def key(self, event):
        key = event.keysym.lower()
        if key == "escape":
            if self.fullscreen:
                self.toggle_fullscreen()
            else:
                self.close()
        elif key == "f":
            self.toggle_fullscreen()
        elif key == "m":
            self.toggle_music()
        elif key == "p":
            self.toggle_photo()
        elif key == "s":
            self.advance()
        elif key == "space":
            if self.stage == "film":
                self.toggle_video()
            elif self.stage == "album":
                self.toggle_photo()
            else:
                self.canvas.activate()
        elif key in ("left", "right") and self.stage == "album":
            self.move(1 if key == "right" else -1)
        elif key == "backspace":
            self.home()
        elif key in ("plus", "equal", "minus") and self.stage == "film":
            self.view.volume.set(self.view.volume.get() + (-5 if key == "minus" else 5))

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        self.view.draw()

    def toggle_motion(self):
        self.canvas.motion = not self.canvas.motion
        self.canvas.burst = 0
        self.jobs.cancel("animate")
        self.view.draw()
        self.animate()

    def rotate(self):
        self.rotation = (self.rotation + 1) % 6
        self.view.update_values()

    def toggle_music(self):
        if self.stage == "film" or not self.config.music:
            return
        self.music_preference = not self.music_on
        if self.music_on:
            self.stop_media()
        else:
            self.start_music()
        self.view.draw()

    def start_music(self):
        if not self.config.music or self.music_on:
            return
        self.music_on = self.player.start(self.config.music, self.config.volume)
        if self.music_on:
            self.jobs.after("media", 200, self.poll_media)
        else:
            self.notify(self.player.error)

    def stop_media(self):
        self.jobs.cancel("media")
        self.player.stop()
        self.music_on = False

    def poll_media(self):
        state = self.player.state
        if state in ("error", "ended"):
            self.stop_media()
            if state == "error":
                self.notify("Media could not play. Check the file and VLC installation.")
            if self.stage == "film":
                self.advance()
            elif state == "ended":
                self.start_music()
            else:
                self.view.draw()
            return
        self.jobs.after("media", 200, self.poll_media)

    def begin(self):
        if self.music_preference is not False:
            self.start_music()
        self.show("count")

    def home(self):
        self.show("welcome")

    def advance(self):
        if self.stage in self.sequence[:-1]:
            self.show(self.sequence[self.sequence.index(self.stage) + 1])

    def show(self, stage):
        self.jobs.cancel("stage")
        self.jobs.cancel("photo")
        if self.future:
            self.future.cancel()
            self.future = None
        self.photo = None
        self.paused = False
        self.canvas.focused = None
        self.canvas.focus_set()
        self.canvas.burst = 0
        if stage in ("welcome", "film", "finale"):
            self.stop_media()
        self.stage = stage
        if stage == "count":
            self.number = self.config.count
            self.tick_start = monotonic()
            self.jobs.after("stage", 1000, self.countdown)
        elif stage in ("greeting", "name"):
            self.jobs.after("stage", self.config.text_ms, self.advance)
        elif stage == "album":
            self.photos = [p for p in self.config.photos if p.is_file()]
            if len(self.photos) != len(self.config.photos):
                self.notify("Missing photos were skipped. Check settings.json.")
            if not self.photos:
                return self.advance()
            random.shuffle(self.photos)
            return self.load_photo(0)
        elif stage == "film":
            if not self.config.video:
                return self.advance()
            self.view.draw()
            self.root.update_idletasks()
            if not self.player.start(
                self.config.video, self.view.volume.get(), self.view.movie.winfo_id()
            ):
                self.notify(self.player.error)
                return self.advance()
            self.jobs.after("media", 200, self.poll_media)
            return
        elif stage == "finale":
            self.canvas.burst = monotonic()
        self.view.draw()
        self.animate()

    def countdown(self):
        self.number -= 1
        if self.number == 0:
            return self.advance()
        self.tick_start = monotonic()
        self.canvas.itemconfigure("number", text=str(self.number))
        self.jobs.after("stage", 1000, self.countdown)

    def load_photo(self, index):
        self.jobs.cancel("stage")
        self.jobs.cancel("photo")
        if self.future:
            self.future.cancel()
        self.index, self.failed = index, False
        self.delay = self.config.slide_ms
        if self.photo is None:
            self.view.draw()
        size = tuple(max(dim, target) for dim, target in zip(self.view.photo_size(), (1600, 1000)))
        self.future = self.pool.submit(prepare_photo, self.photos[index], size)
        self.jobs.after("photo", 25, self.receive_photo)

    def receive_photo(self):
        if not self.future.done():
            self.jobs.after("photo", 25, self.receive_photo)
            return
        try:
            self.photo = self.future.result()
        except (OSError, ValueError, Image.DecompressionBombError):
            self.failed, self.photo, self.delay = True, None, 1200
        self.future = None
        self.view.draw()
        if not self.paused:
            self.jobs.after("stage", self.delay, self.auto_next)

    def auto_next(self):
        if self.index == len(self.photos) - 1:
            self.advance()
        else:
            self.load_photo(self.index + 1)

    def move(self, direction):
        if self.stage != "album":
            return
        self.load_photo((self.index + direction) % len(self.photos))

    def toggle_photo(self):
        if self.stage != "album":
            return
        self.paused = not self.paused
        if self.paused:
            self.delay = self.jobs.cancel("stage") or self.delay
        elif self.future is None:
            self.jobs.after("stage", self.delay, self.auto_next)
        self.view.draw()

    def toggle_video(self):
        if self.stage == "film":
            self.player.pause()
            self.paused = not self.paused
            self.view.draw()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.jobs.clear()
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.player.close()
        self.canvas.dispose()
        self.icon = None
        self.view.app = None
        self.root.destroy()
