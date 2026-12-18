"""Stage layouts. All coordinates are recomputed on resize."""

import tkinter as tk
from time import monotonic

from PIL import Image

from .scene import HINT, NAVY, WHITE, Scene


class Views:
    def __init__(self, app):
        self.app = app
        self.canvas = Scene(app.root, app.config)
        self.movie = tk.Frame(app.root, bg="black")
        self.volume = tk.Scale(
            app.root,
            orient="horizontal",
            from_=0,
            to=100,
            showvalue=False,
            bg=NAVY,
            fg=WHITE,
            troughcolor="#526483",
            activebackground=app.config.accent,
            highlightthickness=1,
            highlightbackground=NAVY,
            highlightcolor=WHITE,
            bd=0,
            sliderlength=18,
            command=app.player.set_volume,
        )
        self.volume.set(70)
        self.volume.bind("<Tab>", lambda _: self.canvas.focus_set())

    def draw(self):
        c, a = self.canvas, self.app
        if c.winfo_width() < 100:
            return
        c.reset()
        if a.stage != "film":
            self.movie.place_forget()
            self.volume.place_forget()
        self.header()
        if a.stage in a.sequence[:-1]:
            self.transport()
        if a.stage in ("count", "greeting", "name"):
            self.reveal()
        elif a.stage == "welcome":
            self.welcome()
        elif a.stage in ("stats", "finale"):
            self.totals()
        elif a.stage == "album":
            self.album()
        elif a.stage == "film":
            self.film()
        self.status()

    def status(self):
        c, a = self.canvas, self.app
        c.delete("status")
        if a.notice and c.w > 1:
            c.text(c.cx, 76, a.notice, 13, c.gold, True, tags="status", width=c.w - 25)

    def header(self):
        c, a = self.canvas, self.app
        pad = max(22, c.w * 0.04)
        c.image(pad + 14, 39, c.icon.resize((36, 36), Image.Resampling.LANCZOS))
        c.title(38, [("Birthday Surprise", False, WHITE)], 21, 200, x=pad + 129)
        buttons = [
            ("fullscreen", 105, "Windowed" if a.fullscreen else "Fullscreen", a.toggle_fullscreen),
            ("motion", 100, "Motion on" if c.motion else "Motion off", a.toggle_motion),
        ]
        if a.stage != "film" and a.config.music:
            buttons.append(("music", 104, "Music on" if a.music_on else "Music off", a.toggle_music))
        x = c.w - pad
        for key, width, text, action in buttons:
            c.button(key, x - width / 2, 39, width, text, action, height=38)
            x -= width + 10

    def welcome(self):
        c, a = self.canvas, self.app
        s, cy = c.scale, c.h * 0.48
        c.label(cy - 178 * s, "Today’s the day" if a.stats.today else "The countdown")
        c.title(
            cy - 110 * s,
            [(a.config.display_name + "’s ", False, WHITE), ("Birthday", True, c.gold)],
            82 * s,
            c.w * 0.74,
        )
        date = a.stats.birthday.strftime("%B %d, %Y").replace(" 0", " ")
        suffix = "Today" if a.stats.today else "Turning"
        c.text(c.cx, cy - 34 * s, f"{date}    •    {suffix} {a.stats.turning}", max(14, 18 * s), HINT)
        if a.stats.today:
            size = round(140 * s)
            c.image(c.cx, cy + 63 * s, c.icon.resize((size, size), Image.Resampling.LANCZOS))
        else:
            y = cy + 65 * s
            for i, title in enumerate(("DAYS", "HOURS", "MINUTES", "SECONDS")):
                x = c.cx + (i - 1.5) * 164 * s
                c.panel(x, y, 132 * s, 125 * s, 18 * s)
                c.text(x, y - 14 * s, "", 54 * s, tags=f"part{i}")
                c.text(x, y + 36 * s, " ".join(title), max(10, 11 * s), HINT, True)
                if i:
                    for offset in (-7, 7):
                        j, k = x - 82 * s, y + offset * s
                        c.create_oval(j - 2, k - 2, j + 2, k + 2, fill=c.gold, outline="")
            self.update_values()
        y = cy + 194 * s
        c.button(
            "start",
            c.cx - 78,
            y,
            192,
            "Open surprise" if a.stats.today else "Preview surprise",
            a.begin,
            True,
            height=48,
        )
        c.button("stats", c.cx + 92, y, 118, "Age stats", lambda: a.show("stats"), height=48)

    def update_values(self):
        c, a = self.canvas, self.app
        if a.stage == "welcome":
            for i, value in enumerate(a.stats.remaining):
                c.itemconfigure(f"part{i}", text=f"{value:02d}")
        elif a.stage in ("stats", "finale"):
            units = ("Years", "Months", "Weeks", "Days", "Hours", "Seconds")
            for i in range(6):
                j = (a.rotation + i) % 6
                c.itemconfigure(f"unit{i}", text=units[j])
                c.itemconfigure(f"age{i}", text=f"{a.stats.age[j]:,}")

    def totals(self):
        c, a = self.canvas, self.app
        final = a.stage == "finale"
        s = c.scale
        if final:
            title = a.config.message.replace("{name}", a.config.display_name)
            c.label(
                c.cy - 198 * s,
                f"Celebrating {a.stats.age[0]} years" if a.stats.today else "Birthday preview",
            )
        else:
            title = "Age in numbers"
        c.title(c.cy - 137 * s, [(title, False, WHITE)], 58 * s, c.w * 0.76)
        for i in range(6):
            x, y = c.cx + (i % 3 - 1) * 244 * s, c.cy + (-20 + i // 3 * 97) * s
            c.button("stat" + str(i), x, y, 228 * s, "", a.rotate, height=84 * s, card=True)
            c.text(x, y - 11 * s, "", max(15, 23 * s), c.gold, True, tags=f"age{i}")
            c.text(x, y + 18 * s, "", max(12, 14 * s), HINT, tags=f"unit{i}")
        self.update_values()
        c.text(c.cx, c.cy + 145 * s, "Select a card to cycle through the totals.", 13, HINT)
        y = c.cy + 209 * s
        if final:
            c.button("replay", c.cx - 84, y, 154, "Play again", a.begin, True)
        c.button("home", c.cx + 84 if final else c.cx, y, 154, "Back to start", a.home, not final)

    def transport(self):
        c, a = self.canvas, self.app
        y = c.h - 39
        c.button("exit", 78, y, 104, "Exit show", a.home)
        c.button("skip", c.w - 78, y, 104, "Skip  ›", a.advance)
        for i in range(len(a.sequence)):
            x = c.cx + (i - 2.5) * 38
            color = c.gold if i <= a.sequence.index(a.stage) else "#506481"
            c.create_line(x - 15, y, x + 15, y, width=4, fill=color, capstyle="round")

    def reveal(self):
        c, a = self.canvas, self.app
        if a.stage == "count":
            c.label(c.cy - 146 * c.scale, "Get ready")
            c.text(c.cx, c.cy, str(a.number), round(190 * c.scale), c.gold, tags="number")
        else:
            greeting = a.stage == "greeting"
            c.label(c.cy - 100 * c.scale, "A wish for you" if greeting else "For")
            title = "Happy Birthday" if greeting else a.config.display_name
            c.title(c.cy, [(title, not greeting, c.gold)], 108 * c.scale)

    def animate(self):
        c, a = self.canvas, self.app
        c.animate()
        if c.motion and a.stage == "count":
            progress = min(1, (monotonic() - a.tick_start) * 3)
            size = round((160 + 30 * (1 - (1 - progress) ** 3)) * c.scale)
            c.itemconfigure("number", font=(c.sans, -size))

    def album(self):
        c, a = self.canvas, self.app
        c.label(101, f"Memories   {a.index + 1} / {len(a.photos)}")
        if a.photo:
            image = a.photo.copy()
            image.thumbnail(self.photo_size(), Image.Resampling.LANCZOS)
            c.image(c.cx, c.cy + 21, image)
        else:
            c.text(c.cx, c.cy, "Photo unavailable" if a.failed else "Loading photo…", 18)
        y = c.h - 99
        c.button("prev", c.cx - 126, y, 112, "‹  Previous", lambda: a.move(-1))
        c.button("pause", c.cx, y, 120, "Resume" if a.paused else "Pause", a.toggle_photo, True)
        c.button("next", c.cx + 126, y, 112, "Next  ›", lambda: a.move(1))

    def photo_size(self):
        return (max(200, self.canvas.winfo_width() - 100), max(120, self.canvas.winfo_height() - 260))

    def film(self):
        c, a = self.canvas, self.app
        w = min(c.w - 64, round((c.h - 232) * 16 / 9))
        h = round(w * 9 / 16)
        self.movie.place(x=c.cx, y=c.cy - 12, width=w, height=h, anchor="center")
        self.movie.lift()
        y = c.h - 100
        c.button("video", c.cx - 127, y, 115, "Resume" if a.paused else "Pause", a.toggle_video, True)
        c.text(c.cx - 6, y, "Volume", 14, HINT)
        self.volume.place(x=c.cx + 35, y=y, width=150, anchor="w")
        self.volume.lift()
