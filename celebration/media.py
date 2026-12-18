"""Optional VLC backend. Tk never receives callbacks from media threads."""

import os
import sys
from pathlib import Path
from time import monotonic

from PIL import Image, ImageOps

from .model import ROOT


def prepare_photo(path: Path, size: tuple[int, int]) -> Image.Image:
    # JPEG draft decoding limits memory before rotating and resizing large images.
    with Image.open(path) as image:
        image.draft("RGB", size)
        photo = ImageOps.exif_transpose(image)
        photo.thumbnail(size, Image.Resampling.LANCZOS)
        return photo.convert("RGB")


class Playback:
    def __init__(self, *options):
        self.instance = self.player = self.library = self.dll_directory = None
        self.error = ""
        self.volume = 45
        self.started = 0
        try:
            folder = ROOT / "vlc"
            if sys.platform == "win32" and (folder / "libvlc.dll").is_file():
                self.dll_directory = os.add_dll_directory(str(folder))
                os.environ["PYTHON_VLC_LIB_PATH"] = str(folder / "libvlc.dll")
                os.environ["PYTHON_VLC_MODULE_PATH"] = str(folder / "plugins")
                os.environ["VLC_PLUGIN_PATH"] = str(folder / "plugins")
            import vlc

            self.library = vlc
            self.instance = vlc.Instance("--quiet", "--no-video-title-show", *options)
            if not self.instance:
                raise RuntimeError("No VLC instance")
        except (ImportError, OSError, NameError, RuntimeError, AttributeError, SystemExit):
            self.error = "Playback unavailable. Install VLC and python-vlc with matching architecture."

    def start(self, path, volume=45, window=None):
        self.stop()
        if not self.instance:
            return False
        if not path or not path.is_file():
            self.error = "Media missing. Check the filename in settings.json."
            return False
        try:
            self.player = self.instance.media_player_new()
            media = self.instance.media_new_path(str(path))
            try:
                self.player.set_media(media)
            finally:
                media.release()
            if window is not None:
                if sys.platform == "win32":
                    self.player.set_hwnd(window)
                elif sys.platform != "darwin":
                    self.player.set_xwindow(window)
                # Cocoa Tk IDs are not NSView pointers. Let VLC own its video
                # window on macOS instead of passing an invalid native pointer.
                self.player.video_set_key_input(False)
                self.player.video_set_mouse_input(False)
            self.set_volume(volume)
            self.started = monotonic()
            if self.player.play() == -1:
                raise RuntimeError("VLC refused the file")
            self.error = ""
            return True
        except (OSError, AttributeError, NameError, RuntimeError, TypeError):
            self.stop()
            self.error = "VLC could not open this file. Check codecs and media paths."
            return False

    @property
    def state(self):
        if not self.player:
            return "idle"
        states = self.library.State
        current = self.player.get_state()
        if current == states.Ended:
            return "ended"
        if current == states.Paused:
            return "paused"
        if current == states.Playing:
            return "playing"
        if current in (states.Error, states.Stopped) or monotonic() - self.started > 15:
            return "error"
        return "loading"

    def set_volume(self, value):
        self.volume = int(float(value))
        if self.player:
            self.player.audio_set_volume(self.volume)

    def pause(self):
        if self.player:
            self.player.pause()

    def stop(self):
        if self.player:
            self.player.stop()
            self.player.release()
            self.player = None

    def close(self):
        self.stop()
        if self.instance:
            self.instance.release()
            self.instance = None
        if self.dll_directory:
            self.dll_directory.close()
            self.dll_directory = None
