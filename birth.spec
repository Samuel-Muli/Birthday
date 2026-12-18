# -*- mode: python ; coding: utf-8 -*-
"""Windowed one-file build. Read the same settings as the application."""

import os
import sys
from pathlib import Path

root = Path(SPECPATH)
sys.path.insert(0, str(root))
from celebration.model import load_settings

cfg = load_settings(root / "settings.json")
datas = [(str(root / "settings.json"), "."), (str(root / "assets"), "assets")]
for path in dict.fromkeys((*cfg.photos, cfg.music, cfg.video)):
    if path is None:
        continue
    if not path.is_file():
        raise SystemExit(f"Configured media missing: {path}. Fix settings.json before building.")
    datas.append((str(path), str(path.parent.relative_to(root))))

binaries = []
# Explicitly opt in to redistributing the Windows VLC runtime. Preserve its
# plugin directory hierarchy and let VLC regenerate any machine-specific cache.
if sys.platform == "win32" and os.environ.get("VLC_DIR"):
    vlc = Path(os.environ["VLC_DIR"]).resolve()
    if not (vlc / "plugins").is_dir() or not all(
        (vlc / name).is_file() for name in ("libvlc.dll", "libvlccore.dll")
    ):
        raise SystemExit("VLC_DIR must point to a VLC installation with both DLLs and plugins.")
    for path in [*vlc.glob("*.dll"), *(vlc / "plugins").rglob("*"), *vlc.glob("COPYING*")]:
        if path.is_file() and path.name.lower() != "plugins.dat":
            target = "vlc/" + path.parent.relative_to(vlc).as_posix()
            items = binaries if path.suffix.lower() == ".dll" else datas
            items.append((str(path), target))

a = Analysis(
    [str(root / "birth.py")], pathex=[str(root)], binaries=binaries,
    datas=datas, hiddenimports=["PIL._tkinter_finder", "PIL.WebPImagePlugin", "vlc"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="birth", console=False, upx=False, strip=False, debug=False,
    icon=str(root / "assets/birthday.ico") if sys.platform == "win32" else None,
)
