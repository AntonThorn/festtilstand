"""Core logic: party mode, themes, speakers, theme lights and the jukebox."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
import hmac
import logging
import math
import time
from typing import Any
from urllib.parse import quote

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import (
    CALLBACK_TYPE,
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.state import async_reproduce_state
from homeassistant.helpers.storage import Store
import voluptuous as vol

from .const import (
    COLOR_MODES,
    CONF_BRIGHTNESS,
    CONF_CODE_HASH,
    CONF_CODE_SALT,
    CONF_CONTINUE,
    CONF_FOLLOW,
    CONF_LIGHTS,
    CONF_LOCKED,
    CONF_ROTATE,
    CONF_SHUFFLE,
    CONF_SPEAKERS,
    CONF_STOP_MUSIC,
    CONF_SYNC,
    CONF_THEMES,
    CONF_WISH_URL,
    CONTINUE_DELAY,
    CONTINUE_PAUSE,
    CONTINUE_TRIES,
    CONTINUE_WINDOW,
    DEFAULT_COLORS,
    DEFAULT_OPTIONS,
    DOMAIN,
    FEATURE_GROUPING,
    MA_DOMAIN,
    MAX_WRONG_CODES,
    QUEUE_LIMIT,
    SNAPSHOT_ATTRS,
    WRONG_CODE_PAUSE,
    build_theme,
    fail,
    hash_code,
    name_taken,
)

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
_GONE = (STATE_UNAVAILABLE, STATE_UNKNOWN)
_CALL_ERRORS = (HomeAssistantError, vol.Invalid)
_SOUNDING = ("playing", "buffering")
PAGE_PATH = "/festtilstand"


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def qr_rows(text: str) -> list[str]:
    """The text as a QR code: one string of 0 and 1 per row. Run it in the executor."""
    import segno  # noqa: PLC0415

    return ["".join("1" if cell else "0" for cell in row) for row in segno.make(text, error="m", micro=False).matrix]


def _image_url(mass: Any, item: dict[str, Any]) -> str | None:
    """An address the browser can fetch the cover of a queue item from."""
    media = item.get("media_item") or {}
    images = (media.get("metadata") or {}).get("images") or []
    image = item.get("image") or media.get("image") or (images[0] if images else None)
    if not isinstance(image, dict) or not image.get("path"):
        return None
    path = str(image["path"])
    if image.get("remotely_accessible"):
        return path
    info = getattr(mass, "server_info", None)
    base = getattr(info, "base_url", None)
    if not base:
        return None
    if image.get("proxy_id") and int(getattr(info, "schema_version", 0) or 0) >= 31:
        return f"{base}/imageproxy/{image['proxy_id']}?size=256"
    return f"{base}/imageproxy?path={quote(quote(path))}&provider={image.get('provider', '')}&size=256"


def _queue_item(mass: Any, item: dict[str, Any], wishes: list[str]) -> dict[str, Any]:
    """What the page shows of one song in the queue."""
    media = item.get("media_item") or {}
    name = str(media.get("name") or item.get("name") or "")
    artists = [a.get("name") for a in media.get("artists") or [] if isinstance(a, dict) and a.get("name")]
    return {
        "id": item["queue_item_id"],
        "name": f"{name} ({media['version']})" if media.get("version") else name,
        "artist": ", ".join(artists),
        "image": _image_url(mass, item),
        "duration": item.get("duration"),
        "wish": item["queue_item_id"] in wishes,
    }


class Manager:
    """Holds the state of the party and does the work."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self.data: dict[str, Any] = {
            "on": False,
            "theme": None,
            "lights_on": False,
            "snapshot": None,
            "speakers": None,
            "followed": [],
            "joined": [],
            "wishes": [],
        }
        # Counts up when the queue is changed from here, so every open page fetches it again.
        self.queue_rev = 0
        self._unsub_players: CALLBACK_TYPE | None = None
        self._tracked: list[str] = []
        self._unsub_continue: CALLBACK_TYPE | None = None
        self._last_start = 0.0
        self._restarts: list[float] = []
        self._offset = 0
        self._listeners: list[Callable[[], None]] = []
        self._unsub_rotate: CALLBACK_TYPE | None = None
        self._rotate_seconds = 0
        self._lock = asyncio.Lock()
        self._wrong_codes = 0
        self._blocked_until = 0.0

    # ----- configuration -------------------------------------------------------------------

    def option(self, key: str) -> Any:
        return self.entry.options.get(key, DEFAULT_OPTIONS.get(key))

    @property
    def themes(self) -> list[dict[str, Any]]:
        return list(self.entry.options.get(CONF_THEMES, []))

    def theme(self, key: str | None) -> dict[str, Any] | None:
        """Find a theme by id or by name."""
        if not key:
            return None
        wanted = str(key).strip().casefold()
        for theme in self.themes:
            if theme["id"].casefold() == wanted or theme["name"].casefold() == wanted:
                return theme
        return None

    @property
    def current_theme(self) -> dict[str, Any] | None:
        return self.theme(self.data["theme"])

    @property
    def auto_speakers(self) -> bool:
        """No speakers are chosen in the settings: every Music Assistant player is offered on the page."""
        return not self.option(CONF_SPEAKERS)

    @property
    def speakers(self) -> list[str]:
        """The speakers the party may use, in the order the page shows them."""
        chosen = list(self.option(CONF_SPEAKERS))
        if chosen:
            return chosen
        players = [s for s in self.hass.states.async_all("media_player") if s.attributes.get("mass_player_type")]
        players.sort(
            key=lambda s: (
                s.attributes["mass_player_type"] == "group",
                str(s.attributes.get("friendly_name") or s.entity_id).casefold(),
            )
        )
        # A speaker that is switched on for the party stays in the list while it does not answer.
        return _unique([*(s.entity_id for s in players), *(self.data["speakers"] or [])])

    # ----- admin code ----------------------------------------------------------------------

    @property
    def code_set(self) -> bool:
        return bool(self.entry.options.get(CONF_CODE_HASH))

    def locked_actions(self) -> list[str]:
        """What needs the admin code. Empty when no code is set."""
        return list(self.option(CONF_LOCKED)) if self.code_set else []

    async def async_check_code(self, code: str) -> bool:
        """Whether the code is right. After too many wrong codes nothing is accepted for a while."""
        if not self.code_set:
            return True
        now = time.monotonic()
        if now < self._blocked_until:
            raise fail("too_many_tries", seconds=math.ceil(self._blocked_until - now))
        digest = await self.hass.async_add_executor_job(hash_code, str(code), self.entry.options[CONF_CODE_SALT])
        if hmac.compare_digest(digest, self.entry.options[CONF_CODE_HASH]):
            self._wrong_codes = 0
            return True
        self._wrong_codes += 1
        if self._wrong_codes >= MAX_WRONG_CODES:
            self._wrong_codes = 0
            self._blocked_until = now + WRONG_CODE_PAUSE
        return False

    async def async_require(self, actions: Iterable[str], context: Context | None, code: str | None = None) -> None:
        """Raise unless the caller may do these actions.

        The right code always opens. Without a code, automations and administrators may go on,
        other users may not. The page asks everybody for the code before it calls.
        """
        locked = self.locked_actions()
        if not any(action in locked for action in actions):
            return
        if code:
            if await self.async_check_code(code):
                return
            raise fail("wrong_code")
        if context is None or context.user_id is None:
            return
        user = await self.hass.auth.async_get_user(context.user_id)
        if user is not None and not user.is_admin:
            raise fail("code_required")

    # ----- lifecycle -----------------------------------------------------------------------

    async def async_load(self) -> None:
        stored = await self.store.async_load()
        if stored:
            self.data.update({k: stored[k] for k in self.data if k in stored})
        if self.data["theme"] and self.current_theme is None:
            self.data["theme"] = None

    async def async_start(self) -> None:
        self._sync_rotation()
        self._sync_tracking()

    async def async_stop(self) -> None:
        self._stop_rotation()
        self._cancel_continue()
        self._sync_tracking(stop=True)

    async def async_reset(self) -> None:
        """Put everything back; used when the integration is removed."""
        if self.data["on"]:
            async with self._lock:
                await self._party_off(None, stop_music=False)

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(update)

        @callback
        def _remove() -> None:
            if update in self._listeners:
                self._listeners.remove(update)

        return _remove

    async def _changed(self) -> None:
        await self.store.async_save(self.data)
        self._sync_rotation()
        self._sync_tracking()
        for update in list(self._listeners):
            update()

    async def _call(
        self,
        domain: str,
        service: str,
        data: dict[str, Any],
        context: Context | None,
        *,
        quiet: bool = False,
        response: bool = False,
    ) -> Any:
        """Call a service. With quiet=True a failure is logged and the party goes on."""
        try:
            return await self.hass.services.async_call(
                domain, service, data, blocking=True, context=context, return_response=response
            )
        except _CALL_ERRORS as err:
            if not quiet:
                raise
            _LOGGER.warning("%s.%s failed for %s: %s", domain, service, data.get("entity_id"), err)
            return None

    # ----- party mode ----------------------------------------------------------------------

    async def async_set_party(self, on: bool, context: Context | None = None) -> None:
        async with self._lock:
            if on == self.data["on"]:
                return
            if on:
                await self._party_on(context)
            else:
                await self._party_off(context, stop_music=self.option(CONF_STOP_MUSIC))
            await self._changed()

    async def _party_on(self, context: Context | None) -> None:
        followed = []
        for entity_id in self.option(CONF_FOLLOW):
            state = self.hass.states.get(entity_id)
            if state is not None and state.state == STATE_OFF:
                await self._call("homeassistant", "turn_on", {"entity_id": entity_id}, context, quiet=True)
                followed.append(entity_id)
        self.data.update(on=True, followed=followed)

    async def _party_off(self, context: Context | None, *, stop_music: bool) -> None:
        if self.data["lights_on"]:
            await self._lights_off(context)
        if stop_music and self.data["theme"]:
            await self._stop_music(context)
        await self._unjoin(self.data["joined"], context)
        for entity_id in self.data["followed"]:
            await self._call("homeassistant", "turn_off", {"entity_id": entity_id}, context, quiet=True)
        self._cancel_continue()
        self.data.update(on=False, theme=None, followed=[], joined=[], wishes=[])

    # ----- themes --------------------------------------------------------------------------

    async def async_start_theme(self, key: str, context: Context | None = None) -> None:
        theme = self.theme(key)
        if theme is None:
            raise fail("unknown_theme", theme=key)
        async with self._lock:
            if not self.data["on"]:
                await self._party_on(context)
            self.data.update(theme=theme["id"], wishes=[])
            self._offset = 0
            self._restarts = []
            self.queue_rev += 1
            try:
                if self.data["lights_on"]:
                    await self._apply_lights(context)
                if theme.get("playlist"):
                    await self._play(theme["playlist"], "playlist", "replace", context)
            finally:
                await self._changed()

    async def async_clear_theme(self, context: Context | None = None) -> None:
        """No theme: the music stops, party mode and the lights stay as they are."""
        async with self._lock:
            self._cancel_continue()
            if self.data["theme"]:
                await self._stop_music(context)
            self.data.update(theme=None, wishes=[])
            self.queue_rev += 1
            await self._changed()

    async def async_save_theme(
        self,
        *,
        name: str,
        icon: str | None = None,
        playlist: str | None = None,
        colors: list[Any] | None = None,
        rotate: bool | None = None,
        group: str | None = None,
        brightness: float | None = None,
    ) -> dict[str, Any]:
        """Add a theme, or change the one that already has this name. Reloads the entry.

        brightness 0 takes the theme's own light level away, so the common level is used.
        """
        themes = self.themes
        old = self.theme(name)
        theme = build_theme(
            themes,
            name=name,
            theme_id=old["id"] if old else None,
            icon=icon if icon is not None else (old or {}).get("icon"),
            playlist=playlist if playlist is not None else (old or {}).get("playlist"),
            colors=colors if colors is not None else (old or {}).get("colors"),
            rotate=rotate if rotate is not None else (old or {}).get("rotate", True),
            group=group if group is not None else (old or {}).get("group"),
            brightness=brightness if brightness is not None else (old or {}).get("brightness"),
        )
        if name_taken(themes, theme["name"], except_id=theme["id"]):
            raise fail("theme_exists", theme=name)
        if old:
            themes = [theme if t["id"] == old["id"] else t for t in themes]
        else:
            themes.append(theme)
        self.hass.config_entries.async_update_entry(self.entry, options={**self.entry.options, CONF_THEMES: themes})
        return theme

    async def async_delete_theme(self, key: str) -> None:
        theme = self.theme(key)
        if theme is None:
            raise fail("unknown_theme", theme=key)
        themes = [t for t in self.themes if t["id"] != theme["id"]]
        self.hass.config_entries.async_update_entry(self.entry, options={**self.entry.options, CONF_THEMES: themes})

    # ----- speakers ------------------------------------------------------------------------

    def selected_speakers(self) -> list[str]:
        """The configured speakers that are switched on for the party, in configured order."""
        chosen = self.data["speakers"]
        if chosen is None:
            chosen = [] if self.auto_speakers else self.speakers[:1]
        return [s for s in self.speakers if s in chosen]

    def _state(self, entity_id: str) -> State | None:
        state = self.hass.states.get(entity_id)
        return None if state is None or state.state in _GONE else state

    def _covers(self, entity_id: str) -> set[str]:
        """Players that already play whatever this one plays (group members, joined players)."""
        state = self._state(entity_id)
        if state is None:
            return set()
        members = list(state.attributes.get("group_members") or [])
        if state.attributes.get("mass_player_type") == "group" or (members and members[0] == entity_id):
            return {m for m in members if m != entity_id}
        return set()

    def targets(self) -> list[str]:
        """The players the music is sent to: selected and answering, without covered ones."""
        chosen = [s for s in self.selected_speakers() if self._state(s) is not None]
        covered: set[str] = set()
        for entity_id in chosen:
            covered |= self._covers(entity_id)
        return [s for s in chosen if s not in covered]

    def leader(self) -> str | None:
        targets = self.targets()
        return targets[0] if targets else None

    def _can_group(self, entity_id: str) -> bool:
        state = self._state(entity_id)
        if state is None or state.attributes.get("mass_player_type") == "group":
            return False
        return bool(int(state.attributes.get("supported_features") or 0) & FEATURE_GROUPING)

    async def async_set_speakers(self, speakers: list[str], context: Context | None = None) -> None:
        unknown = [s for s in speakers if s not in self.speakers]
        if unknown:
            raise fail("unknown_speaker", speakers=", ".join(unknown))
        for entity_id in self.speakers:
            await self.async_set_speaker(entity_id, entity_id in speakers, context)

    async def async_set_speaker(self, entity_id: str, on: bool, context: Context | None = None) -> None:
        if entity_id not in self.speakers:
            raise fail("unknown_speaker", speakers=entity_id)
        async with self._lock:
            chosen = self.selected_speakers()
            if on == (entity_id in chosen):
                return
            playing = self.data["on"] and self.current_theme is not None
            before = self.leader()
            if on:
                chosen.append(entity_id)
            else:
                chosen.remove(entity_id)
            self.data["speakers"] = [s for s in self.speakers if s in chosen]
            try:
                if playing and on:
                    await self._add_player(entity_id, before, context)
                elif playing:
                    await self._drop_player(entity_id, context)
            finally:
                await self._changed()

    async def _add_player(self, entity_id: str, leader: str | None, context: Context | None) -> None:
        if self._state(entity_id) is None or entity_id not in self.targets():
            return
        if leader and leader != entity_id and self.option(CONF_SYNC) and await self._join(leader, [entity_id], context):
            return
        theme = self.current_theme
        if theme and theme.get("playlist"):
            await self._send(theme["playlist"], "playlist", "replace", [entity_id], context)

    async def _drop_player(self, entity_id: str, context: Context | None) -> None:
        if entity_id in self.data["joined"]:
            await self._unjoin([entity_id], context)
            self.data["joined"] = [j for j in self.data["joined"] if j != entity_id]
        elif self._state(entity_id) is not None:
            await self._call("media_player", "media_stop", {"entity_id": entity_id}, context, quiet=True)

    async def _join(self, leader: str, members: list[str], context: Context | None) -> bool:
        """Let members play in sync with the leader. False when the players cannot do it."""
        if not self._can_group(leader) or not all(self._can_group(m) for m in members):
            return False
        if not await self._join_call(leader, members, context):
            return False
        self.data["joined"] = _unique([*self.data["joined"], *members])
        return True

    async def _unjoin(self, members: list[str], context: Context | None) -> None:
        for entity_id in members:
            if self._state(entity_id) is not None:
                await self._call("media_player", "unjoin", {"entity_id": entity_id}, context, quiet=True)

    async def _sync(self, targets: list[str], context: Context | None) -> list[str]:
        """Join what can be joined to the first player; return the players that play on their own."""
        if len(targets) < 2 or not self.option(CONF_SYNC):
            return targets
        leader, rest = targets[0], targets[1:]
        able = [t for t in rest if self._can_group(t)]
        if not able or not self._can_group(leader):
            return targets
        joined: list[str] = []
        if await self._join_call(leader, able, context):
            joined = able
        elif len(able) > 1:
            for entity_id in able:
                if await self._join_call(leader, [entity_id], context):
                    joined.append(entity_id)
        self.data["joined"] = _unique([*self.data["joined"], *joined])
        return [t for t in targets if t not in joined]

    async def _join_call(self, leader: str, members: list[str], context: Context | None) -> bool:
        try:
            await self.hass.services.async_call(
                "media_player", "join", {"entity_id": leader, "group_members": members}, blocking=True, context=context
            )
        except _CALL_ERRORS as err:
            _LOGGER.info("%s cannot play in sync with %s: %s", ", ".join(members), leader, err)
            return False
        return True

    # ----- music ---------------------------------------------------------------------------

    async def _play(self, media_id: str, media_type: str | None, enqueue: str, context: Context | None) -> None:
        targets = self.targets()
        if not targets:
            raise fail("no_speakers")
        if enqueue in ("replace", "play"):
            self._last_start = time.monotonic()
        if enqueue == "replace":
            targets = await self._sync(targets, context)
            await self._call(
                "media_player",
                "shuffle_set",
                {"entity_id": targets, "shuffle": bool(self.option(CONF_SHUFFLE))},
                context,
                quiet=True,
            )
        else:
            targets = [t for t in targets if t not in self.data["joined"]]
        await self._send(media_id, media_type, enqueue, targets, context)

    async def _send(
        self, media_id: str, media_type: str | None, enqueue: str, targets: list[str], context: Context | None
    ) -> None:
        data: dict[str, Any] = {"entity_id": targets, "media_id": media_id, "enqueue": enqueue}
        if media_type:
            data["media_type"] = media_type
        await self._call(MA_DOMAIN, "play_media", data, context)

    async def _stop_music(self, context: Context | None) -> None:
        targets = [t for t in self.targets() if t not in self.data["joined"]]
        if targets:
            await self._call("media_player", "media_stop", {"entity_id": targets}, context, quiet=True)

    async def async_stop_music(self, context: Context | None = None) -> None:
        """Stop the music and forget the theme; party mode and the lights stay."""
        await self.async_clear_theme(context)

    async def async_clear_queue(self, context: Context | None = None) -> None:
        """Empty the queue of the party speakers. The theme starts from the beginning when it continues."""
        async with self._lock:
            targets = [t for t in self.targets() if t not in self.data["joined"]]
            if not targets:
                raise fail("no_speakers")
            self._cancel_continue()
            self.data["wishes"] = []
            self.queue_rev += 1
            try:
                await self._call("media_player", "clear_playlist", {"entity_id": targets}, context)
                if self._goes_on():
                    await self._play(self.current_theme["playlist"], "playlist", "replace", context)
            finally:
                await self._changed()

    async def async_media(self, command: str, context: Context | None = None) -> None:
        """Previous, play/pause or next on the speaker that leads the party."""
        leader = self.leader()
        if leader is None:
            raise fail("no_speakers")
        service = {"previous": "media_previous_track", "play_pause": "media_play_pause", "next": "media_next_track"}
        await self._call("media_player", service[command], {"entity_id": leader}, context)

    async def async_set_volume(self, speaker: str, volume: float, context: Context | None = None) -> None:
        if speaker not in self.speakers:
            raise fail("unknown_speaker", speakers=speaker)
        await self._call(
            "media_player", "volume_set", {"entity_id": speaker, "volume_level": round(volume / 100, 2)}, context
        )

    async def async_request(
        self, media_id: str, media_type: str | None, position: str, context: Context | None = None
    ) -> None:
        """A jukebox wish: after the earlier wishes, next, at the end of the queue, or now."""
        async with self._lock:
            leader = self._state(self.leader() or "")
            if leader is not None and leader.state not in ("playing", "paused", "buffering"):
                position = "play"
            self.queue_rev += 1
            try:
                if position == "wish":
                    await self._wish(media_id, media_type, context)
                else:
                    await self._play(media_id, media_type, position, context)
            finally:
                await self._changed()

    async def _wish(self, media_id: str, media_type: str | None, context: Context | None) -> None:
        targets = [t for t in self.targets() if t not in self.data["joined"]]
        if not targets:
            raise fail("no_speakers")
        for entity_id in targets:
            await self._wish_on(entity_id, media_id, media_type, context)

    async def _wish_on(self, entity_id: str, media_id: str, media_type: str | None, context: Context | None) -> None:
        """Put a song after the earlier wishes and before the rest of the theme's songs.

        Music Assistant puts it right after the song that plays; from there it is moved down past
        the wishes that wait. Without the Music Assistant client the song stays where it landed.
        """
        before = await self._coming(entity_id) if media_type == "track" else None
        await self._send(media_id, media_type, "next", [entity_id], context)
        if before is None:
            return
        after = await self._coming(entity_id)
        if not after or after[0]["queue_item_id"] in {item["queue_item_id"] for item in before}:
            return
        new = after[0]["queue_item_id"]
        wishes = self.data["wishes"]
        behind = max((n + 1 for n, item in enumerate(before) if item["queue_item_id"] in wishes), default=0)
        self.data["wishes"] = [*wishes, new]
        found = self._ma_queue(entity_id)
        if behind and found is not None:
            await self._ma_command(
                found[0], "player_queues/move_item", queue_id=found[1], queue_item_id=new, pos_shift=behind
            )

    def _ma_entry_id(self) -> str:
        registry = er.async_get(self.hass)
        for entity_id in self.speakers:
            entry = registry.async_get(entity_id)
            if entry is not None and entry.platform == MA_DOMAIN and entry.config_entry_id:
                return entry.config_entry_id
        entries = self.hass.config_entries.async_entries(MA_DOMAIN)
        if not entries:
            raise fail("no_music_assistant")
        return entries[0].entry_id

    async def async_search(
        self, query: str, media_types: list[str], limit: int, context: Context | None = None
    ) -> dict[str, Any]:
        result = await self._call(
            MA_DOMAIN,
            "search",
            {"config_entry_id": self._ma_entry_id(), "name": query, "media_type": media_types, "limit": limit},
            context,
            response=True,
        )
        return dict(result or {})

    def _ma_queue(self, entity_id: str) -> tuple[Any, str, int] | None:
        """The Music Assistant client, the id of this player's queue and the index of the song that plays.

        None when the client cannot be reached; then only what Home Assistant's own actions give is used.
        """
        state = self._state(entity_id)
        if state is None:
            return None
        # A player that plays something from outside Music Assistant has no active queue: its own is used.
        registered = er.async_get(self.hass).async_get(entity_id)
        queue_id = state.attributes.get("active_queue") or (registered.unique_id if registered else None)
        if not queue_id:
            return None
        try:
            entry = self.hass.config_entries.async_get_entry(self._ma_entry_id())
            mass = entry.runtime_data.mass
            queue = mass.player_queues.get(queue_id)
            index = queue.current_index
        except (AttributeError, HomeAssistantError):
            return None
        return mass, str(queue_id), -1 if index is None else int(index)

    async def _ma_command(self, mass: Any, command: str, **data: Any) -> Any:
        """Ask the Music Assistant server directly. A failure is logged and gives None."""
        try:
            return await mass.send_command(command, **data)
        except Exception as err:  # the errors belong to the client library
            _LOGGER.info("Music Assistant: %s failed: %s", command, err)
            return None

    async def _coming(self, entity_id: str) -> list[dict[str, Any]] | None:
        """The songs after the one that plays, as Music Assistant has them. None when it cannot be asked."""
        found = self._ma_queue(entity_id)
        if found is None:
            return None
        mass, queue_id, index = found
        items = await self._ma_command(
            mass, "player_queues/items", queue_id=queue_id, limit=QUEUE_LIMIT, offset=index + 1
        )
        if not isinstance(items, list):
            return None
        return [item for item in items if isinstance(item, dict) and item.get("queue_item_id")]

    async def async_queue(self, context: Context | None = None) -> dict[str, Any]:
        """The song that plays and the songs that come. items is None when only the next song is known."""
        leader = self.leader()
        if leader is None:
            return {"leader": None, "queue": None, "items": None, "more": 0}
        result = await self._call(MA_DOMAIN, "get_queue", {"entity_id": leader}, context, quiet=True, response=True)
        queue = (result or {}).get(leader)
        coming = await self._coming(leader)
        if coming is None:
            return {"leader": leader, "queue": queue, "items": None, "more": 0}
        current = ((queue or {}).get("current_item") or {}).get("queue_item_id")
        there = {item["queue_item_id"] for item in coming} | {current}
        self.data["wishes"] = [w for w in self.data["wishes"] if w in there]
        found = self._ma_queue(leader)
        mass = found[0] if found else None
        total = int(getattr(mass.player_queues.get(found[1]), "items", 0) or 0) if found else 0
        return {
            "leader": leader,
            "queue": queue,
            "items": [_queue_item(mass, item, self.data["wishes"]) for item in coming],
            "more": max(0, total - (found[2] + 1 if found else 0) - len(coming)),
            "current_wish": current in self.data["wishes"],
        }

    async def async_qr(self, url: str | None = None) -> dict[str, Any]:
        """The address guests open to wish songs, and that address as a QR code.

        The address from the settings wins, then the one the page gives, then Home Assistant's own.
        """
        address = str(self.option(CONF_WISH_URL) or "").strip() or (url or "").strip()
        if not address:
            try:
                address = get_url(self.hass, prefer_external=False) + PAGE_PATH
            except NoURLAvailableError:
                return {"url": None, "rows": []}
        return {"url": address, "rows": await self.hass.async_add_executor_job(qr_rows, address)}

    # ----- continue with the theme ---------------------------------------------------------

    def _goes_on(self) -> bool:
        """Whether the theme's playlist is started again when the queue has been played."""
        theme = self.current_theme
        return bool(self.data["on"] and theme and theme.get("playlist") and self.option(CONF_CONTINUE))

    @callback
    def _sync_tracking(self, *, stop: bool = False) -> None:
        """Listen to the speakers that take part, to notice when the music ends."""
        wanted = [] if stop or not self.data["on"] else self.selected_speakers()
        if wanted == self._tracked:
            return
        if self._unsub_players is not None:
            self._unsub_players()
        self._tracked = wanted
        self._unsub_players = (
            async_track_state_change_event(self.hass, wanted, self._player_changed) if wanted else None
        )

    @callback
    def _cancel_continue(self) -> None:
        if self._unsub_continue is not None:
            self._unsub_continue()
        self._unsub_continue = None

    @callback
    def _player_changed(self, event: Event[EventStateChangedData]) -> None:
        """The leading speaker went from playing to silent: the queue is played, or it was emptied.

        A paused speaker that goes idle is left alone, so nothing starts by itself after a pause.
        """
        old, new = event.data["old_state"], event.data["new_state"]
        if old is None or new is None or old.state == new.state or event.data["entity_id"] != self.leader():
            return
        self._cancel_continue()
        if old.state in _SOUNDING and new.state == "idle" and self._goes_on():
            self._unsub_continue = async_call_later(self.hass, CONTINUE_DELAY, self._continue)

    async def _continue(self, _now: datetime) -> None:
        self._unsub_continue = None
        leader = self._state(self.leader() or "")
        if leader is None or leader.state != "idle" or not self._goes_on():
            return
        now = time.monotonic()
        wait = self._last_start + CONTINUE_PAUSE - now
        if wait > 0:
            self._unsub_continue = async_call_later(self.hass, wait, self._continue)
            return
        self._restarts = [t for t in self._restarts if now - t < CONTINUE_WINDOW]
        if len(self._restarts) >= CONTINUE_TRIES:
            _LOGGER.warning("The theme %s keeps stopping; it is not started again", self.data["theme"])
            return
        self._restarts.append(now)
        async with self._lock:
            theme = self.current_theme
            if theme is None or not self._goes_on():
                return
            self.data["wishes"] = []
            self.queue_rev += 1
            try:
                await self._play(theme["playlist"], "playlist", "replace", None)
            except _CALL_ERRORS as err:
                _LOGGER.warning("Could not continue with the theme %s: %s", theme["name"], err)
            await self._changed()

    # ----- theme lights --------------------------------------------------------------------

    def lights(self) -> list[str]:
        """The configured lights; a light group is replaced by the lamps in it."""
        out: list[str] = []
        for entity_id in self.option(CONF_LIGHTS):
            state = self.hass.states.get(entity_id)
            members = state.attributes.get("entity_id") if state is not None else None
            if isinstance(members, (list, tuple)) and members:
                out.extend(m for m in members if isinstance(m, str) and m.startswith("light."))
            else:
                out.append(entity_id)
        return _unique(out)

    async def async_set_lights(self, on: bool, context: Context | None = None) -> None:
        async with self._lock:
            if on == self.data["lights_on"]:
                return
            if on:
                self.data.update(lights_on=True, snapshot=self._snapshot())
                self._offset = 0
                try:
                    await self._apply_lights(context)
                finally:
                    await self._changed()
            else:
                await self._lights_off(context)
                await self._changed()

    def _snapshot(self) -> list[dict[str, Any]]:
        saved = []
        for entity_id in self.lights():
            state = self._state(entity_id)
            if state is None:
                continue
            attrs = {k: state.attributes[k] for k in SNAPSHOT_ATTRS if state.attributes.get(k) is not None}
            saved.append({"entity_id": entity_id, "state": state.state, "attributes": attrs})
        return saved

    async def _lights_off(self, context: Context | None) -> None:
        """Put the lights back exactly as they were before the theme lights were switched on."""
        self._stop_rotation()
        states = [State(s["entity_id"], s["state"], s["attributes"]) for s in self.data["snapshot"] or []]
        if states:
            await async_reproduce_state(self.hass, states, context=context, reproduce_options={"transition": 1})
        self.data.update(lights_on=False, snapshot=None)

    async def _apply_lights(self, context: Context | None, transition: float = 1) -> None:
        theme = self.current_theme or {}
        colors = theme.get("colors") or DEFAULT_COLORS
        brightness = int(theme.get("brightness") or self.option(CONF_BRIGHTNESS))
        coloured: dict[int, list[str]] = {}
        dimmed: list[str] = []
        for index, entity_id in enumerate(self.lights()):
            state = self.hass.states.get(entity_id)
            if state is None or state.state == STATE_UNAVAILABLE:
                continue
            modes = set(state.attributes.get("supported_color_modes") or [])
            if modes & COLOR_MODES:
                coloured.setdefault((index + self._offset) % len(colors), []).append(entity_id)
            elif modes - {"onoff"}:
                dimmed.append(entity_id)
        calls = [
            self._call(
                "light",
                "turn_on",
                {
                    "entity_id": entities,
                    "rgb_color": list(colors[slot]),
                    "brightness_pct": brightness,
                    "transition": transition,
                },
                context,
                quiet=True,
            )
            for slot, entities in coloured.items()
        ]
        if dimmed:
            calls.append(
                self._call(
                    "light",
                    "turn_on",
                    {"entity_id": dimmed, "brightness_pct": brightness, "transition": transition},
                    context,
                    quiet=True,
                )
            )
        if calls:
            await asyncio.gather(*calls)

    def _wanted_rotation(self) -> int:
        if not self.data["lights_on"]:
            return 0
        theme = self.current_theme
        if theme is not None and not theme.get("rotate", True):
            return 0
        if len((theme or {}).get("colors") or DEFAULT_COLORS) < 2:
            return 0
        return max(0, int(self.option(CONF_ROTATE)))

    @callback
    def _sync_rotation(self) -> None:
        seconds = self._wanted_rotation()
        if seconds == self._rotate_seconds and (self._unsub_rotate is not None) == (seconds > 0):
            return
        self._stop_rotation()
        if seconds > 0:
            self._rotate_seconds = seconds
            self._unsub_rotate = async_track_time_interval(self.hass, self._rotate, timedelta(seconds=seconds))

    @callback
    def _stop_rotation(self) -> None:
        if self._unsub_rotate is not None:
            self._unsub_rotate()
        self._unsub_rotate = None
        self._rotate_seconds = 0

    async def _rotate(self, _now: datetime) -> None:
        if self._lock.locked() or not self.data["lights_on"]:
            return
        async with self._lock:
            self._offset += 1
            await self._apply_lights(None, transition=min(3.0, self._rotate_seconds / 2))
