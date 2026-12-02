"""Constants and theme helpers for Festtilstand."""

from __future__ import annotations

import hashlib
import re
import secrets
from typing import Any

from homeassistant.exceptions import ServiceValidationError

DOMAIN = "festtilstand"
VERSION = "0.3.0"

CONF_SPEAKERS = "speakers"
CONF_LIGHTS = "lights"
CONF_FOLLOW = "follow"
CONF_SHUFFLE = "shuffle"
CONF_SYNC = "sync"
CONF_STOP_MUSIC = "stop_music"
CONF_BRIGHTNESS = "brightness"
CONF_ROTATE = "rotate_seconds"
CONF_SIDEBAR = "sidebar"
CONF_THEMES = "themes"
CONF_CODE_HASH = "code_hash"
CONF_CODE_SALT = "code_salt"
CONF_LOCKED = "locked"
CONF_UNLOCK_MINUTES = "unlock_minutes"
CONF_CONTINUE = "continue_theme"
CONF_WISH_URL = "wish_url"

# What the admin code can protect. The jukebox (search and requests) is always open.
LOCK_ACTIONS = ("party", "theme", "speakers", "queue", "lights", "volume", "transport")
DEFAULT_LOCKED = ["party", "theme", "speakers", "queue"]
MAX_WRONG_CODES = 5
WRONG_CODE_PAUSE = 60

DEFAULT_OPTIONS: dict[str, Any] = {
    CONF_SPEAKERS: [],
    CONF_LIGHTS: [],
    CONF_FOLLOW: [],
    CONF_SHUFFLE: True,
    CONF_SYNC: True,
    CONF_STOP_MUSIC: True,
    CONF_BRIGHTNESS: 80,
    CONF_ROTATE: 15,
    CONF_SIDEBAR: True,
    CONF_LOCKED: DEFAULT_LOCKED,
    CONF_UNLOCK_MINUTES: 5,
    CONF_CONTINUE: True,
    CONF_WISH_URL: "",
}

MA_DOMAIN = "music_assistant"

# media_player supported_features bit for grouping (MediaPlayerEntityFeature.GROUPING).
FEATURE_GROUPING = 524288

COLOR_MODES = {"hs", "xy", "rgb", "rgbw", "rgbww"}

# Attributes that are saved before the theme lights change anything, and put back afterwards.
SNAPSHOT_ATTRS = (
    "brightness",
    "color_mode",
    "hs_color",
    "xy_color",
    "rgb_color",
    "rgbw_color",
    "rgbww_color",
    "color_temp_kelvin",
    "effect",
)

# Used by the theme lights when no theme is chosen.
DEFAULT_COLORS = [[255, 0, 128], [0, 200, 255], [150, 0, 255], [255, 170, 0]]

# The page shows the themes under one heading per group.
THEME_GROUPS = ("party", "cozy")

# Continue with the theme: how long the leading speaker must have been silent, the shortest time
# between two starts, and how many times in a row it is tried before giving up.
CONTINUE_DELAY = 5
CONTINUE_PAUSE = 30
CONTINUE_TRIES = 3
CONTINUE_WINDOW = 300

# How many of the coming songs the queue service gives back.
QUEUE_LIMIT = 50

# wish: after the earlier wishes and before the rest of the theme's songs. next: before everything else.
ENQUEUE_MODES = ("wish", "next", "add", "play")
MEDIA_TYPES = ("track", "album", "artist", "playlist", "radio")

# The playlist is a name: Music Assistant looks it up in the library and at the music providers,
# so the same themes work whichever providers an installation has. A URI can be used instead.
DEFAULT_THEMES: list[dict[str, Any]] = [
    {
        "id": "80er",
        "name": "80'er",
        "icon": "🕺",
        "playlist": "80s Party",
        "colors": [[255, 20, 147], [0, 229, 255], [148, 0, 211], [255, 221, 0]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "90er",
        "name": "90'er",
        "icon": "📼",
        "playlist": "90s Party",
        "colors": [[120, 255, 0], [255, 120, 0], [0, 90, 255], [255, 0, 200]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "00er",
        "name": "00'er",
        "icon": "💿",
        "playlist": "00s Party",
        "colors": [[0, 160, 255], [255, 60, 160], [140, 80, 255], [0, 255, 170]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "moderne",
        "name": "Moderne",
        "icon": "🎧",
        "playlist": "Pop Party Hits",
        "colors": [[255, 0, 90], [90, 0, 255], [0, 200, 255], [255, 80, 0]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "bodega",
        "name": "Bodega-klassikere",
        "icon": "🍺",
        "playlist": "Bodega Hits",
        "colors": [[255, 147, 41], [200, 30, 0], [255, 180, 100]],
        "rotate": False,
        "group": "party",
    },
    {
        "id": "jul",
        "name": "Julemusik",
        "icon": "🎄",
        "playlist": "Julehits",
        "colors": [[255, 0, 0], [0, 160, 30], [255, 170, 60]],
        "rotate": False,
        "group": "party",
    },
    {
        "id": "sommer",
        "name": "Sommerparty",
        "icon": "🌴",
        "playlist": "Sommerfest",
        "colors": [[0, 210, 190], [255, 200, 0], [255, 90, 70], [255, 60, 150]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "nytaar",
        "name": "Nytår",
        "icon": "🎆",
        "playlist": "Nytår",
        "colors": [[255, 190, 40], [20, 40, 255], [255, 220, 160], [150, 0, 255]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "disco",
        "name": "Disco",
        "icon": "🪩",
        "playlist": "Disco Classics",
        "colors": [[255, 0, 200], [255, 200, 0], [0, 220, 255], [140, 0, 255]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "rock",
        "name": "Rock-klassikere",
        "icon": "🎸",
        "playlist": "Rock Classics",
        "colors": [[255, 30, 0], [255, 120, 0], [150, 0, 20]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "dansktop",
        "name": "Dansktop",
        "icon": "🇩🇰",
        "playlist": "Dansktop",
        "colors": [[230, 20, 40], [255, 235, 220], [230, 20, 40], [255, 180, 60]],
        "rotate": True,
        "group": "party",
    },
    {
        "id": "faellessang",
        "name": "Fællessang",
        "icon": "🎤",
        "playlist": "Fællessang",
        "colors": [[255, 180, 60], [220, 40, 40], [255, 220, 150]],
        "rotate": False,
        "group": "party",
    },
    {
        "id": "boernefest",
        "name": "Børnefest",
        "icon": "🎈",
        "playlist": "Børnefest",
        "colors": [[255, 60, 60], [255, 210, 0], [60, 200, 80], [60, 140, 255]],
        "rotate": True,
        "group": "party",
    },
    # Cozy themes: warm colours that stand still, and dimmer light than the party themes.
    {
        "id": "hyggemusik",
        "name": "Hyggemusik",
        "icon": "🕯️",
        "playlist": "Hyggemusik",
        "colors": [[255, 170, 90], [255, 140, 60], [255, 200, 140]],
        "rotate": False,
        "group": "cozy",
        "brightness": 40,
    },
    {
        "id": "familiehygge",
        "name": "Familiehygge",
        "icon": "🏡",
        "playlist": "Familiehygge",
        "colors": [[255, 190, 120], [255, 160, 90], [255, 214, 170]],
        "rotate": False,
        "group": "cozy",
        "brightness": 55,
    },
    {
        "id": "vennespisning",
        "name": "Vennespisning",
        "icon": "🍝",
        "playlist": "Dinner with Friends",
        "colors": [[255, 150, 70], [255, 120, 50], [255, 190, 120]],
        "rotate": False,
        "group": "cozy",
        "brightness": 45,
    },
    {
        "id": "dinner_jazz",
        "name": "Dinner jazz",
        "icon": "🎷",
        "playlist": "Dinner Jazz",
        "colors": [[255, 160, 80], [210, 110, 60], [255, 200, 150]],
        "rotate": False,
        "group": "cozy",
        "brightness": 35,
    },
    {
        "id": "soendagsmorgen",
        "name": "Søndagsmorgen",
        "icon": "☕",
        "playlist": "Sunday Morning",
        "colors": [[255, 214, 170], [255, 236, 200], [255, 190, 130]],
        "rotate": False,
        "group": "cozy",
        "brightness": 65,
    },
    {
        "id": "lounge",
        "name": "Lounge",
        "icon": "🍸",
        "playlist": "Lounge",
        "colors": [[120, 60, 200], [40, 80, 200], [200, 60, 140]],
        "rotate": False,
        "group": "cozy",
        "brightness": 30,
    },
]

# The themes that came with 0.3.0. They are added once to an installation made with an older version.
THEMES_ADDED_0_3 = (
    "disco",
    "rock",
    "dansktop",
    "faellessang",
    "boernefest",
    "hyggemusik",
    "familiehygge",
    "vennespisning",
    "dinner_jazz",
    "soendagsmorgen",
    "lounge",
)


def fail(key: str, **placeholders: Any) -> ServiceValidationError:
    """An error with a translated message (the texts are under "exceptions" in the translations)."""
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={name: str(value) for name, value in placeholders.items()},
    )


def new_salt() -> str:
    return secrets.token_hex(16)


def hash_code(code: str, salt: str) -> str:
    """The admin code is stored as a salted hash, never as text. Slow on purpose: run it in the executor."""
    return hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(salt), 100_000).hex()


_SLUG_MAP = str.maketrans({"æ": "ae", "ø": "oe", "å": "aa", "ä": "ae", "ö": "oe", "ü": "ue", "é": "e"})


def slug(text: str) -> str:
    """Make a short ASCII id from a theme name."""
    out = re.sub(r"[^a-z0-9]+", "_", text.strip().lower().translate(_SLUG_MAP)).strip("_")
    return out or "tema"


def clean_color(value: Any) -> list[int] | None:
    """Return [r, g, b] with each part 0-255, or None when the value is not a colour."""
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return None
    try:
        rgb = [round(float(v)) for v in value]
    except (TypeError, ValueError):
        return None
    if any(v < 0 or v > 255 for v in rgb):
        return None
    return rgb


def build_theme(
    themes: list[dict[str, Any]],
    *,
    name: str,
    theme_id: str | None = None,
    icon: str | None = None,
    playlist: str | None = None,
    colors: list[Any] | None = None,
    rotate: bool = True,
    group: str | None = None,
    brightness: float | None = None,
) -> dict[str, Any]:
    """Build a theme dict. With no theme_id a new id that is not yet in ``themes`` is made.

    brightness is the light level of this theme in percent; None means the common level.
    """
    name = name.strip()
    if theme_id is None:
        base = slug(name)
        used = {t["id"] for t in themes}
        theme_id, n = base, 2
        while theme_id in used:
            theme_id, n = f"{base}_{n}", n + 1
    rgb = [c for c in (clean_color(v) for v in colors or []) if c is not None]
    return {
        "id": theme_id,
        "name": name,
        "icon": (icon or "").strip() or "🎉",
        "playlist": (playlist or "").strip(),
        "colors": rgb or [list(c) for c in DEFAULT_COLORS],
        "rotate": bool(rotate),
        "group": group if group in THEME_GROUPS else THEME_GROUPS[0],
        "brightness": min(100, max(1, round(brightness))) if brightness else None,
    }


def name_taken(themes: list[dict[str, Any]], name: str, *, except_id: str | None = None) -> bool:
    """Whether another theme already has this name (case does not matter)."""
    key = name.strip().casefold()
    return any(t["name"].casefold() == key and t["id"] != except_id for t in themes)


def with_new_themes(themes: list[dict[str, Any]], ids: tuple[str, ...]) -> list[dict[str, Any]]:
    """The themes plus the default themes with these ids, except where the id or the name is in use."""
    out = [dict(theme) for theme in themes]
    for theme in DEFAULT_THEMES:
        if theme["id"] not in ids:
            continue
        if any(t["id"] == theme["id"] for t in out) or name_taken(out, theme["name"]):
            continue
        out.append({**theme, "colors": [list(c) for c in theme["colors"]]})
    return out
