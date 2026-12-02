"""Switches: party mode, theme lights and one per speaker."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .entity import FestEntity

_SPEAKER = "speaker_"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager = entry.runtime_data
    registry = er.async_get(hass)
    # One switch per speaker chosen in the settings. With none chosen the page offers every
    # Music Assistant player, and they get no switches.
    speakers = [] if manager.auto_speakers else manager.speakers
    wanted = {f"{entry.entry_id}_{_SPEAKER}{player}" for player in speakers}
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.unique_id.startswith(f"{entry.entry_id}_{_SPEAKER}") and reg_entry.unique_id not in wanted:
            registry.async_remove(reg_entry.entity_id)
    async_add_entities(
        [PartySwitch(entry), ThemeLightsSwitch(entry), *(SpeakerSwitch(hass, entry, p) for p in speakers)]
    )


class PartySwitch(FestEntity, SwitchEntity):
    """Party mode. Gets the name of the device: switch.festtilstand."""

    _attr_name = None
    _attr_translation_key = "party"
    _attr_icon = "mdi:party-popper"

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "party")

    @property
    def is_on(self) -> bool:
        return self.manager.data["on"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        theme = self.manager.current_theme
        return {
            "theme": theme["name"] if theme else None,
            "theme_id": theme["id"] if theme else None,
            "leader": self.manager.leader(),
            "players": self.manager.targets(),
            "speakers": self.manager.speakers,
            "selected": self.manager.selected_speakers(),
            "speakers_auto": self.manager.auto_speakers,
            "queue_rev": self.manager.queue_rev,
            "locked": self.manager.locked_actions(),
            "joined": list(self.manager.data["joined"]),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.manager.async_require(["party"], self._context)
        await self.manager.async_set_party(True, self._context)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.manager.async_require(["party"], self._context)
        await self.manager.async_set_party(False, self._context)


class ThemeLightsSwitch(FestEntity, SwitchEntity):
    """Theme lights: on colours the lights, off puts them back as they were."""

    _attr_translation_key = "theme_lights"
    _attr_icon = "mdi:lightbulb-multiple"

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "theme_lights")

    @property
    def is_on(self) -> bool:
        return self.manager.data["lights_on"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"lights": self.manager.lights()}

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.manager.async_require(["lights"], self._context)
        await self.manager.async_set_lights(True, self._context)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.manager.async_require(["lights"], self._context)
        await self.manager.async_set_lights(False, self._context)


class SpeakerSwitch(FestEntity, SwitchEntity):
    """Whether one speaker takes part in the party."""

    _attr_translation_key = "speaker"
    _attr_icon = "mdi:speaker"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, player: str) -> None:
        super().__init__(entry, f"{_SPEAKER}{player}")
        self.player = player
        state = hass.states.get(player)
        reg_entry = er.async_get(hass).async_get(player)
        name = (
            (state.attributes.get("friendly_name") if state is not None else None)
            or (reg_entry.name or reg_entry.original_name if reg_entry is not None else None)
            or player.split(".", 1)[-1].replace("_", " ")
        )
        self._attr_translation_placeholders = {"name": str(name)}

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        @callback
        def _player_changed(event: Event[EventStateChangedData]) -> None:
            self.async_write_ha_state()

        self.async_on_remove(async_track_state_change_event(self.hass, [self.player], _player_changed))

    @property
    def available(self) -> bool:
        state = self.hass.states.get(self.player)
        return state is not None and state.state != STATE_UNAVAILABLE

    @property
    def is_on(self) -> bool:
        return self.player in self.manager.selected_speakers()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"player": self.player}

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.manager.async_require(["speakers"], self._context)
        await self.manager.async_set_speaker(self.player, True, self._context)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.manager.async_require(["speakers"], self._context)
        await self.manager.async_set_speaker(self.player, False, self._context)
