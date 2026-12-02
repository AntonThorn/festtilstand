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

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.state import async_reproduce_state
from homeassistant.helpers.storage import Store
import voluptuous as vol

from .const import (
    COLOR_MODES,
    CONF_BRIGHTNESS,
    CONF_CODE_HASH,
    CONF_CODE_SALT,
    CONF_FOLLOW,
    CONF_LIGHTS,
    CONF_LOCKED,
    CONF_ROTATE,
    CONF_SHUFFLE,
    CONF_SPEAKERS,
    CONF_STOP_MUSIC,
    CONF_SYNC,
    CONF_THEMES,
    DEFAULT_COLORS,
    DEFAULT_OPTIONS,
    DOMAIN,
    FEATURE_GROUPING,
    MA_DOMAIN,
    MAX_WRONG_CODES,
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


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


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
        }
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
    def speakers(self) -> list[str]:
        return list(self.option(CONF_SPEAKERS))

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

    async def async_stop(self) -> None:
        self._stop_rotation()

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
        self.data.update(on=False, theme=None, followed=[], joined=[])

    # ----- themes --------------------------------------------------------------------------

    async def async_start_theme(self, key: str, context: Context | None = None) -> None:
        theme = self.theme(key)
        if theme is None:
            raise fail("unknown_theme", theme=key)
        async with self._lock:
            if not self.data["on"]:
                await self._party_on(context)
            self.data["theme"] = theme["id"]
            self._offset = 0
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
            if self.data["theme"]:
                await self._stop_music(context)
            self.data["theme"] = None
            await self._changed()

    async def async_save_theme(
        self,
        *,
        name: str,
        icon: str | None = None,
        playlist: str | None = None,
        colors: list[Any] | None = None,
        rotate: bool | None = None,
    ) -> dict[str, Any]:
        """Add a theme, or change the one that already has this name. Reloads the entry."""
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
            chosen = self.speakers[:1]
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
        """Empty the queue of the party speakers."""
        async with self._lock:
            targets = [t for t in self.targets() if t not in self.data["joined"]]
            if not targets:
                raise fail("no_speakers")
            await self._call("media_player", "clear_playlist", {"entity_id": targets}, context)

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
        """A jukebox wish: play it next, add it to the queue, or play it now."""
        async with self._lock:
            leader = self._state(self.leader() or "")
            if leader is not None and leader.state not in ("playing", "paused", "buffering"):
                position = "play"
            await self._play(media_id, media_type, position, context)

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

    async def async_queue(self, context: Context | None = None) -> dict[str, Any]:
        leader = self.leader()
        if leader is None:
            return {"leader": None, "queue": None}
        result = await self._call(MA_DOMAIN, "get_queue", {"entity_id": leader}, context, quiet=True, response=True)
        return {"leader": leader, "queue": (result or {}).get(leader)}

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
        brightness = int(self.option(CONF_BRIGHTNESS))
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
