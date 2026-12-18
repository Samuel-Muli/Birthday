"""Reusable drawing and keyboard navigation for the Tk birthday stage."""

import math
import random
import tkinter as tk
from functools import lru_cache
from time import monotonic
from tkinter import font

from PIL import Image, ImageDraw, ImageFont, ImageTk

from .model import ROOT

NAVY = "#07132c"
WHITE = "#fff9ec"
HINT = "#d4ddf3"
LINE = "#455674"
PANEL = "#132342"


@lru_cache(maxsize=24)
def face(size, italic=False):
    suffix = "_Italic" if italic else ""
    path = ROOT / "assets" / "fonts" / f"PlayfairDisplay_400Regular{suffix}.ttf"
    return ImageFont.truetype(str(path), size)


def heading(parts, size, width):
    """Typeset mixed upright and italic runs on a shared baseline."""
    while True:
        runs = [(text, face(size, italic), color) for text, italic, color in parts]
        total = sum(f.getlength(t) for t, f, _ in runs)
        if total <= width - 12 or size <= 12:
            break
        size = max(12, min(size - 1, int(size * (width - 12) / total)))
    top = min(f.getbbox(t, anchor="ls")[1] for t, f, _ in runs)
    bottom = max(f.getbbox(t, anchor="ls")[3] for t, f, _ in runs)
    image = Image.new("RGBA", (math.ceil(total) + 24, bottom - top + 8))
    draw = ImageDraw.Draw(image)
    x = 8
    for text, f, color in runs:
        draw.text((x, 4 - top), text, font=f, fill=color, anchor="ls")
        x += f.getlength(text)
    return image


class Scene(tk.Canvas):
    def __init__(self, root, settings):
        super().__init__(root, bg=NAVY, highlightthickness=0, takefocus=True)
        self.pack(fill="both", expand=True)
        self.gold = settings.accent
        self.motion = settings.motion
        families = set(font.families(root))
        self.sans = next(
            (f for f in ("Segoe UI", "Helvetica Neue", "Open Sans", "Arial") if f in families),
            "DejaVu Sans",
        )
        with Image.open(ROOT / "assets/lake.webp") as bg:
            self.lake = bg.convert("RGB")
        with Image.open(ROOT / "assets/gift.png") as icon:
            self.icon = icon.convert("RGBA")
        # Geometry is not available until the first Configure event.
        self.cx = self.cy = 0
        self.w = self.h = 1
        self.scale = 1
        self.background = None
        self.images = []
        self.buttons = {}
        self.focused = self.hovered = None
        self.stars = []
        self.confetti = []
        self.burst = 0
        self.bind("<Button-1>", self.click)
        self.bind("<Motion>", self.hover)
        self.bind("<Leave>", lambda _: self.highlight(None, False))
        self.bind("<Return>", self.activate)
        self.bind("<Tab>", lambda e: self.traverse(-1 if e.state & 1 else 1))
        if self.tk.call("tk", "windowingsystem") == "x11":
            self.bind("<ISO_Left_Tab>", lambda _: self.traverse(-1))

    def reset(self):
        self.delete("all")
        self.images.clear()
        self.buttons.clear()
        self.stars.clear()
        self.confetti.clear()
        self.hovered = None
        self.configure(cursor="")
        self.w, self.h = self.winfo_width(), self.winfo_height()
        self.cx, self.cy = self.w / 2, self.h / 2
        self.scale = min(self.w / 1100, self.h / 720, 1.55)
        if not self.background or (self.background.width(), self.background.height()) != (
            self.w,
            self.h,
        ):
            resized = self.lake.resize((self.w, self.h), Image.Resampling.BILINEAR)
            self.background = ImageTk.PhotoImage(resized)
        self.create_image(0, 0, anchor="nw", image=self.background)
        if self.motion:
            rng = random.Random(17)
            for _ in range(25):
                x, y = rng.random() * self.w, rng.random() * self.h * 0.82
                star = self.create_oval(x, y, x + 2, y + 2, fill=HINT, outline="")
                self.stars.append((star, rng.random() * math.tau))
        if self.motion and monotonic() - self.burst < 5:
            for _ in range(90):
                color = random.choice((self.gold, HINT, "#e99783", "#a5baff"))
                piece = self.create_rectangle(0, 0, 0, 0, fill=color, outline="")
                self.confetti.append(
                    (piece, random.random() * self.w, -random.random() * 0.8, random.uniform(0.36, 0.57))
                )

    def animate(self):
        if not self.motion or not self.winfo_ismapped():
            return
        t = monotonic()
        for star, phase in self.stars:
            a = int(130 + 95 * math.sin(t * 1.6 + phase))
            self.itemconfigure(star, fill=f"#{a:02x}{a:02x}{a:02x}")
        elapsed = t - self.burst
        if elapsed > 5 and self.confetti:
            for piece, *_ in self.confetti:
                self.delete(piece)
            self.confetti.clear()
        for piece, x, y, speed in self.confetti:
            px = x + 28 * math.sin(elapsed * 3 + speed * 42)
            py = (y + speed * elapsed) * self.h
            self.coords(piece, px, py, px + math.sin(elapsed * 6 + x) * 6, py + 9)

    def image(self, x, y, image, **kw):
        rendered = ImageTk.PhotoImage(image)
        self.images.append(rendered)
        return self.create_image(x, y, image=rendered, **kw)

    def title(self, y, parts, size, width=None, x=None, **kw):
        artwork = heading(parts, round(size), width or self.w * 0.86)
        return self.image(self.cx if x is None else x, y, artwork, **kw)

    def text(self, x, y, text, size=15, color=WHITE, bold=False, **kw):
        return self.create_text(
            x,
            y,
            text=text,
            fill=color,
            justify="center",
            font=(self.sans, -round(size), "bold" if bold else "normal"),
            **kw,
        )

    def label(self, y, text):
        label = self.text(self.cx, y, " ".join(text.upper()), max(11, 12 * self.scale), self.gold, True)
        x1, _, x2, _ = self.bbox(label)
        for x, d in ((x1 - 18, -1), (x2 + 18, 1)):
            self.create_line(x + 10 * d, y, x + 58 * d, y, fill="#a59073")
            self.create_polygon(x, y - 6, x + 3, y, x, y + 6, x - 3, y, fill=self.gold)

    def panel(self, x, y, w, h, radius=16, fill=PANEL, outline=LINE):
        l, t, r, b = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        d = min(w / 2, h / 2, radius)
        return self.create_polygon(
            l + d,
            t,
            r - d,
            t,
            r,
            t,
            r,
            t + d,
            r,
            b - d,
            r,
            b,
            r - d,
            b,
            l + d,
            b,
            l,
            b,
            l,
            b - d,
            l,
            t + d,
            l,
            t,
            smooth=True,
            splinesteps=20,
            fill=fill,
            outline=outline,
        )

    def button(self, key, x, y, w, label, command, primary=False, height=44, card=False):
        fill = self.gold if primary else PANEL
        item = self.panel(
            x, y, w, height, 16 if card else height / 2, fill, self.gold if primary else LINE
        )
        self.buttons[key] = (item, command, fill)
        if label:
            self.text(x, y, label, min(17, max(13, w / 13)), NAVY if primary else WHITE, True)
        if key == self.focused:
            self.highlight(key, True)

    def hit(self, event):
        for key, (item, _, _) in self.buttons.items():
            x1, y1, x2, y2 = self.bbox(item)
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                return key
        return None

    def highlight(self, key, keyboard):
        if keyboard:
            self.focused = key
        else:
            self.hovered = key
        self.configure(cursor="hand2" if self.hovered else "")
        for name, (item, _, fill) in self.buttons.items():
            active = name in (self.focused, self.hovered)
            self.itemconfigure(
                item,
                outline=WHITE if active else (self.gold if fill == self.gold else LINE),
                width=2 if active else 1,
            )

    def hover(self, event):
        key = self.hit(event)
        if key != self.hovered:
            self.highlight(key, False)

    def click(self, event):
        self.focus_set()
        self.highlight(self.hit(event), True)
        self.activate()

    def traverse(self, direction):
        keys = list(self.buttons)
        if keys:
            start = keys.index(self.focused) if self.focused in keys else (0 if direction < 0 else -1)
            self.highlight(keys[(start + direction) % len(keys)], True)
        return "break"

    def activate(self, event=None):
        if self.focused in self.buttons:
            self.buttons[self.focused][1]()
        return "break"

    def dispose(self):
        """Release PhotoImages and callbacks on the Tcl thread before teardown."""
        self.delete("all")
        self.buttons.clear()
        self.images.clear()
        self.background = None
