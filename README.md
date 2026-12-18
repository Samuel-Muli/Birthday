# Birthday Surprise for desktop

A personal birthday countdown and photo show built with Python, Tkinter, Pillow and VLC. The clock follows the computer’s local time. **Preview surprise** opens the complete show on any day. On the birthday the welcome screen changes to **Open surprise**. Playback starts on request.

![The desktop greeting with gold type and sky lanterns over a lake](docs/celebration.jpg)

The [web and Android version](https://github.com/Samuel-Muli/My-Birthday-web) is maintained separately. Both versions share the same visual design and celebration sequence.

## Run from source

Use Python 3.10 or later with Tcl/Tk. For music and film playback, install [VLC 3](https://www.videolan.org/vlc/) for the same architecture as Python. The Python package supplies bindings. The native player supplies codecs. The countdown, slideshow and finale also run without VLC.

On Windows, use PowerShell in a folder where you keep projects.

```powershell
git clone https://github.com/Samuel-Muli/Birthday.git
Set-Location Birthday
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe birth.py
```

On Linux or macOS, use a desktop session. Linux needs Tk and a working X11 or XWayland display for embedded video. On macOS, VLC may open its own video window.

```sh
git clone https://github.com/Samuel-Muli/Birthday.git
cd Birthday
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python birth.py
```

All six originals (`aa.jpg`, `bb.jpg`, `cc.jpg`, `dd.jpg`, `ee.jpg`, `ff.jpg`) and both `Rayvanny_Happy Birthday.mp3` and `Rayvanny_Happy Birthday.mp4` are included. The app uses local files and needs no network connection during playback.

## Personalize

Edit [settings.json](settings.json) before launching or building. Keep JSON double quotes and use forward slashes in relative paths.

| Setting | Meaning |
| --- | --- |
| `name`, `dob` | Display name and birth date in YYYY-MM-DD format. The original desktop value is March 25. The web project uses March 29. |
| `message` | Finale greeting. Use `{name}` to insert the display name. |
| `photos` | List of image paths relative to the project. Each run shuffles a copy. Use an empty list to omit the album. |
| `music`, `video` | Local paths. An empty string switches that stage or soundtrack off. |
| `countdownFrom`, `slideMs`, `textMs` | Opening count in seconds, photo and greeting durations in milliseconds. |
| `theme` | Set a light six-digit hex `accent`, a boolean `motion` preference and `musicVolume` between 0 and 1. |

The age cards show completed years and months, calendar weeks and days, and elapsed hours and seconds since local midnight on the date of birth. Time of birth is unknown. Leap-day birthdays use March 1 in common years. A preview always shows the current age.

## Controls

Select **Age stats** or use the cards at the finale to cycle totals. Music stops before the film. **Exit show** returns to the countdown. **Play again** restarts the opening count. The motion switch controls star effects, the countdown animation and confetti.

| Key | Action |
| --- | --- |
| Tab / Shift+Tab, Enter | Move focus and activate a control |
| M / F | Toggle music / fullscreen |
| S / Backspace | Skip one stage / return to the start |
| P, Left, Right | Pause or resume photos, previous photo, next photo |
| Space | Pause or resume the film or photos |
| + / − | Adjust video volume |
| Esc | Leave fullscreen, then quit when windowed |

## Build a standalone executable

Build on the destination operating system. On Windows, run these commands from the repository root using the environment above.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm birth.spec
Start-Process .\dist\birth.exe -ArgumentList "--smoke-test" -Wait
Get-Content .\birthday-smoke.log
```

Double-click **dist/birth.exe** to run without Python or a terminal. The one-file build unpacks the media into a temporary directory on launch. Allow space for extraction. Rebuild after changing settings or media. The default build uses the VLC installation on the destination machine.

For a Windows package with the native player included, set the following variable **before** the PyInstaller command. Use a matching VLC installation with both DLLs and the plugins directory.

```powershell
$env:VLC_DIR = "C:\Program Files\VideoLAN\VLC"
```

On Linux, use `.venv/bin/python -m pip install -r requirements-build.txt` followed by `.venv/bin/python -m PyInstaller --clean --noconfirm birth.spec`. Run `./dist/birth --smoke-test`, then `./dist/birth`. The smoke test opens Tk, checks the welcome and finale controls, decodes the photos and checks both media files. It writes `birthday-smoke.log` to the current working directory.

## Code and verification

| Path | Responsibility |
| --- | --- |
| [birth.py](birth.py), [birth.spec](birth.spec) | Launcher and PyInstaller recipe |
| [celebration/model.py](celebration/model.py) | Validation, date math and packaged resource paths |
| [celebration/app.py](celebration/app.py), [timers.py](celebration/timers.py) | Stage transitions, input and scheduled jobs |
| [scene.py](celebration/scene.py), [views.py](celebration/views.py) | Responsive drawing, focus traversal and animations |
| [media.py](celebration/media.py) | Pillow image preparation and VLC lifecycle |
| [assets](assets) | Lantern scene, icons and Playfair Display with its OFL license |
| [test.py](test.py), [video_play.py](video_play.py) | Optional birthday CLI and playlist helper. The helper accepts media paths and supports Space, N, B and Q. |
| [tests](tests), [Windows check](.github/workflows/windows.yml) | Regression tests and packaged startup verification |

Run `python -m unittest discover -s tests -v` with the project environment active. Window tests need a display. Set `BIRTHDAY_TEST_VLC=1` to exercise the supplied MP3 and MP4 with a silent audio sink and installed VLC. Test audible output on the target computer. See [the audit and release checklist](docs/QA.md).

## Troubleshooting

- **No music or film** — Check that VLC opens the file and matches Python or the executable’s architecture. Restart after installing VLC. A custom installation can set `PYTHON_VLC_LIB_PATH` to the full library filename and `PYTHON_VLC_MODULE_PATH` to its plugins folder.
- **Blank or missing photos** — Check the filename, spelling and image contents. Damaged photos are skipped after a short notice. The build stops when a configured file is missing.
- **Window does not appear** — Try `python -m tkinter` from the same environment. Check Tk support, then run from source to see startup diagnostics.
- **Old name or date in the executable** — Edit the source settings and rebuild. The executable uses its embedded copy.

Personal use. Check media permissions and redistribution terms before sharing a customized package. Settings and bundled files can be read by anyone with the executable.
