"""Optional standalone playlist player with window-local shortcuts."""

import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from celebration.media import Playback
from celebration.model import load_settings


def play_playlist(videos):
    root = tk.Tk()
    root.title("Birthday playlist")
    root.geometry("820x540")
    panel = tk.Frame(root, bg="#07132c")
    panel.pack(fill="both", expand=True)
    player = Playback()
    index = 0
    closed = False

    def close():
        nonlocal closed
        closed = True
        player.close()
        root.destroy()

    def load(i):
        nonlocal index
        if not 0 <= i < len(videos):
            root.bell()
            return
        index = i
        root.title(f"{i + 1} / {len(videos)}   {videos[i].name}")
        if not player.start(videos[i], 70, panel.winfo_id()):
            messagebox.showerror("Playback", player.error, parent=root)
            close()

    def poll():
        if player.state in ("ended", "error"):
            if index == len(videos) - 1:
                return close()
            load(index + 1)
        if not closed:
            root.after(250, poll)

    buttons = tk.Frame(root)
    buttons.pack()
    for name, key, action in [
        ("Previous", "b", lambda: load(index - 1)),
        ("Play / pause", "space", player.pause),
        ("Next", "n", lambda: load(index + 1)),
        ("Quit", "q", close),
    ]:
        tk.Button(buttons, text=name, command=action, takefocus=False).pack(side="left")
        root.bind(f"<{key}>", lambda event, fn=action: fn())
    root.protocol("WM_DELETE_WINDOW", close)
    root.update_idletasks()
    if not videos:
        return close()
    load(0)
    if not closed:
        poll()
        root.mainloop()


if __name__ == "__main__":
    config = load_settings()
    paths = [Path(p).resolve() for p in sys.argv[1:]] or [config.music, config.video]
    play_playlist([path for path in paths if path])
