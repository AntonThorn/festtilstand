"""Shared fixtures: a small house with three players, three lights and a helper."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.festtilstand.const import DEFAULT_OPTIONS, DEFAULT_THEMES, DOMAIN

KITCHEN = "media_player.kitchen"
BATH = "media_player.bath"
EVERYWHERE = "media_player.everywhere"
STRIP = "light.strip"
SPOT = "light.spot"
WHITE = "light.white"
PLAIN = "light.plain"
GUESTS = "input_boolean.guests"

GROUPING = 524288


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load the integration from custom_components."""
    return


@dataclass
class House:
    """The config entry and every service call the integration made."""

    hass: HomeAssistant
    entry: MockConfigEntry
    calls: dict[str, list[ServiceCall]] = field(default_factory=dict)

    @property
    def manager(self):
        return self.entry.runtime_data

    def entity_id(self, key: str) -> str:
        entity_id = er.async_get(self.hass).async_get_entity_id(
            "select" if key == "theme" else "switch", DOMAIN, f"{self.entry.entry_id}_{key}"
        )
        assert entity_id, key
        return entity_id

    def data(self, name: str) -> list[dict[str, Any]]:
        """The data of each call, with entity_id always as a list."""
        out = []
        for call in self.calls[name]:
            data = dict(call.data)
            if isinstance(data.get("entity_id"), str):
                data["entity_id"] = [data["entity_id"]]
            out.append(data)
        return out

    def change(self, entity_id: str, state: str, **attributes: Any) -> None:
        """Change the state of something in the house and keep its other attributes."""
        old = self.hass.states.get(entity_id)
        self.hass.states.async_set(entity_id, state, {**(old.attributes if old else {}), **attributes})

    def clear(self) -> None:
        for calls in self.calls.values():
            calls.clear()

    async def switch(self, key: str, on: bool) -> None:
        await self.hass.services.async_call(
            "switch", "turn_on" if on else "turn_off", {"entity_id": self.entity_id(key)}, blocking=True
        )
        await self.hass.async_block_till_done()

    async def start(self, **data: Any) -> None:
        await self.hass.services.async_call(DOMAIN, "start", data, blocking=True)
        await self.hass.async_block_till_done()


def set_states(hass: HomeAssistant) -> None:
    player = {"mass_player_type": "player", "supported_features": GROUPING, "group_members": []}
    hass.states.async_set(KITCHEN, "idle", {**player, "friendly_name": "Kitchen"})
    hass.states.async_set(BATH, "idle", {**player, "friendly_name": "Bath"})
    hass.states.async_set(
        EVERYWHERE,
        "off",
        {"mass_player_type": "group", "supported_features": 0, "group_members": [BATH], "friendly_name": "Everywhere"},
    )
    hass.states.async_set(
        STRIP,
        "on",
        {"supported_color_modes": ["color_temp", "xy"], "color_mode": "xy", "xy_color": [0.4, 0.4], "brightness": 120},
    )
    hass.states.async_set(SPOT, "off", {"supported_color_modes": ["hs"]})
    hass.states.async_set(
        WHITE,
        "on",
        {
            "supported_color_modes": ["color_temp"],
            "color_mode": "color_temp",
            "color_temp_kelvin": 2700,
            "brightness": 200,
        },
    )
    hass.states.async_set(PLAIN, "on", {"supported_color_modes": ["onoff"], "color_mode": "onoff"})
    hass.states.async_set(GUESTS, "off")


SERVICES = {
    "play": ("music_assistant", "play_media"),
    "shuffle": ("media_player", "shuffle_set"),
    "stop": ("media_player", "media_stop"),
    "join": ("media_player", "join"),
    "unjoin": ("media_player", "unjoin"),
    "light_on": ("light", "turn_on"),
    "light_off": ("light", "turn_off"),
    "clear": ("media_player", "clear_playlist"),
    "volume": ("media_player", "volume_set"),
    "next": ("media_player", "media_next_track"),
    "on": ("homeassistant", "turn_on"),
    "off": ("homeassistant", "turn_off"),
}


@pytest.fixture
def options(request: pytest.FixtureRequest) -> dict[str, Any]:
    """The options of the house. A test changes some with parametrize("options", [...], indirect=True)."""
    return {
        **DEFAULT_OPTIONS,
        "speakers": [KITCHEN, BATH, EVERYWHERE],
        "lights": [STRIP, SPOT, WHITE, PLAIN],
        "follow": [GUESTS],
        "themes": copy.deepcopy(DEFAULT_THEMES),
        **getattr(request, "param", {}),
    }


@pytest.fixture
async def house(hass: HomeAssistant, options: dict[str, Any]) -> House:
    set_states(hass)
    entry = MockConfigEntry(domain=DOMAIN, title="Festtilstand", data={}, options=options)
    entry.add_to_hass(hass)
    out = House(hass, entry)
    for name, (domain, service) in SERVICES.items():
        out.calls[name] = async_mock_service(hass, domain, service)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return out
