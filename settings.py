"""Persistente Einstellungen der Fotobox (settings.json neben main.py)."""
import json
import os
import re

from config import SCRIPT_DIR

SETTINGS_FILE = os.path.join(SCRIPT_DIR, "settings.json")

DEFAULTS = {
    "countdown_seconds": 3,
    "allow_delete": True,
    "gallery_bg_color": "#5C4C3E",
    "webserver_enabled": True,
    "auto_return_enabled": False,
    "auto_return_seconds": 30,
}

COUNTDOWN_MIN = 1
COUNTDOWN_MAX = 30
AUTO_RETURN_MIN = 5
AUTO_RETURN_MAX = 300
AUTO_RETURN_STEP = 5

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")

_values = dict(DEFAULTS)


def normalize_hex(text):
    """'5c4c3e' / '#5C4C3E' -> '#5C4C3E'; ungültig -> None."""
    match = _HEX_RE.match((text or "").strip())
    return "#" + match.group(1).upper() if match else None


def hex_to_rgba(text, alpha=1):
    value = normalize_hex(text) or DEFAULTS["gallery_bg_color"]
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (alpha,)


def load():
    _values.update(DEFAULTS)
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return
    if not isinstance(data, dict):
        return
    if isinstance(data.get("countdown_seconds"), int):
        _values["countdown_seconds"] = max(
            COUNTDOWN_MIN, min(COUNTDOWN_MAX, data["countdown_seconds"]))
    if isinstance(data.get("allow_delete"), bool):
        _values["allow_delete"] = data["allow_delete"]
    if isinstance(data.get("auto_return_enabled"), bool):
        _values["auto_return_enabled"] = data["auto_return_enabled"]
    seconds = data.get("auto_return_seconds")
    if isinstance(seconds, int) and not isinstance(seconds, bool):
        _values["auto_return_seconds"] = max(
            AUTO_RETURN_MIN, min(AUTO_RETURN_MAX, seconds))
    if isinstance(data.get("webserver_enabled"), bool):
        _values["webserver_enabled"] = data["webserver_enabled"]
    color = normalize_hex(data.get("gallery_bg_color"))
    if color:
        _values["gallery_bg_color"] = color


def save():
    tmp = SETTINGS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_values, f, indent=2)
    os.replace(tmp, SETTINGS_FILE)


def get(key):
    return _values[key]


def set(key, value):
    _values[key] = value
    save()


load()
