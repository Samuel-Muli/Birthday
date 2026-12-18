"""Calendar, configuration and resource paths independent of the GUI."""

import json
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))


def resource(base: Path, name: str) -> Path:
    """Resolve only paths inside the project's media folder."""
    if not isinstance(name, str) or not name.strip() or Path(name).is_absolute():
        raise ValueError("Expected a relative filename.")
    path = (base / name).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError("Keep media inside the project directory.")
    return path


@dataclass(frozen=True)
class Settings:
    name: str
    dob: date
    message: str
    photos: tuple[Path, ...]
    music: Path | None
    video: Path | None
    count: int
    slide_ms: int
    text_ms: int
    accent: str
    motion: bool
    volume: int

    @property
    def display_name(self):
        return self.name.title() if self.name.isupper() else self.name


def load_settings(filename: Path | None = None) -> Settings:
    path = filename or ROOT / "settings.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    try:
        name, message = data["name"].strip(), data["message"].strip()
        dob = date.fromisoformat(data["dob"])
        if dob > date.today() or not name or not message:
            raise ValueError("Check name, message and date of birth.")
        times = [data[k] for k in ("countdownFrom", "slideMs", "textMs")]
        if any(type(t) is not int or t <= 0 or t > 2_147_483_647 for t in times):
            raise ValueError("Timings must be positive integers.")
        if not isinstance(data["photos"], list):
            raise TypeError("Photos should be a list of filenames.")
        theme = data["theme"]
        if (
            not re.fullmatch("#[0-9a-fA-F]{6}", theme["accent"])
            or type(theme["motion"]) is not bool
            or not 0 <= theme["musicVolume"] <= 1
        ):
            raise ValueError("Check accent, motion and musicVolume.")
        photos = tuple(resource(path.parent, file) for file in data["photos"])
        media = [resource(path.parent, data[key]) if data[key] else None for key in ("music", "video")]
        return Settings(
            name,
            dob,
            message,
            photos,
            *media,
            *times,
            theme["accent"],
            theme["motion"],
            round(theme["musicVolume"] * 100),
        )
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError(f"Invalid or missing setting ({error}).") from error


@dataclass(frozen=True)
class Stats:
    birthday: date
    today: bool
    turning: int
    remaining: tuple[int, int, int, int]
    age: tuple[int, int, int, int, int, int]


def birthday_stats(dob: date, now: datetime | None = None) -> Stats:
    now = now or datetime.now()
    today = now.date()

    def anniversary(year):
        try:
            return dob.replace(year=year)
        except ValueError:  # February 29 in a common year
            return date(year, 3, 1)

    this_year = anniversary(today.year)
    upcoming = this_year if this_year >= today else anniversary(today.year + 1)
    days = (today - dob).days
    years = today.year - dob.year - (today < this_year)
    months = (today.year - dob.year) * 12 + today.month - dob.month - (today.day < dob.day)
    # The device's local timezone determines both midnights, including DST.
    midnight = datetime.min.time()
    seconds = int(now.timestamp() - datetime.combine(dob, midnight).timestamp())
    left = max(0, int(datetime.combine(upcoming, midnight).timestamp()) - int(now.timestamp()))
    age = (years, months, days // 7, days, seconds // 3600, seconds)
    remaining = (left // 86400, left // 3600 % 24, left // 60 % 60, left % 60)
    return Stats(upcoming, upcoming == today, upcoming.year - dob.year, remaining, age)
