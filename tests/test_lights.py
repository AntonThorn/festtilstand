"""Theme lights: colours, rotation and putting everything back."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from .conftest import PLAIN, SPOT, STRIP, WHITE, House

PINK, CYAN = [255, 20, 147], [0, 229, 255]


def _by_entity(calls: list[dict]) -> dict[str, dict]:
    return {entity: call for call in calls for entity in call["entity_id"]}


async def test_lights_follow_the_theme(house: House) -> None:
    await house.start(theme="80'er", lights=True)
    sent = _by_entity(house.data("light_on"))
    assert sent[STRIP]["rgb_color"] == PINK
    assert sent[SPOT]["rgb_color"] == CYAN
    assert sent[STRIP]["brightness_pct"] == 80
    # A lamp without colours is only dimmed, and a plain on/off lamp is left alone.
    assert "rgb_color" not in sent[WHITE]
    assert sent[WHITE]["brightness_pct"] == 80
    assert PLAIN not in sent
    assert house.hass.states.get(house.entity_id("theme_lights")).state == "on"


async def test_lights_are_put_back(house: House) -> None:
    hass = house.hass
    await house.switch("theme_lights", True)
    saved = {s["entity_id"]: s for s in house.manager.data["snapshot"]}
    assert saved[STRIP]["attributes"] == {"brightness": 120, "color_mode": "xy", "xy_color": [0.4, 0.4]}
    assert saved[SPOT]["state"] == "off"
    # The theme lights changed the lamps.
    house.change(STRIP, "on", xy_color=[0.6, 0.3], brightness=204)
    house.change(SPOT, "on", color_mode="hs", hs_color=[180, 100], brightness=204)
    house.change(WHITE, "on", brightness=204)
    house.clear()
    await house.switch("theme_lights", False)
    on = _by_entity(house.data("light_on"))
    assert on[STRIP]["xy_color"] == [0.4, 0.4]
    assert on[STRIP]["brightness"] == 120
    assert on[WHITE]["brightness"] == 200
    assert on[WHITE]["color_temp_kelvin"] == 2700
    assert [call["entity_id"] for call in house.data("light_off")] == [[SPOT]]
    assert house.manager.data["snapshot"] is None
    assert hass.states.get(house.entity_id("theme_lights")).state == "off"


async def test_party_off_restores_lights(house: House) -> None:
    await house.start(theme="80'er", lights=True)
    house.change(SPOT, "on", color_mode="hs", hs_color=[180, 100], brightness=204)
    house.clear()
    await house.switch("party", False)
    assert SPOT in _by_entity(house.data("light_off"))
    assert house.manager.data["lights_on"] is False


async def test_snapshot_is_kept_when_theme_changes(house: House) -> None:
    await house.start(theme="80'er", lights=True)
    first = list(house.manager.data["snapshot"])
    house.change(STRIP, "on", xy_color=[0.6, 0.3], brightness=204)
    house.clear()
    await house.start(theme="Julemusik")
    assert house.manager.data["snapshot"] == first
    assert _by_entity(house.data("light_on"))[STRIP]["rgb_color"] == [255, 0, 0]


async def test_colours_rotate(house: House) -> None:
    hass = house.hass
    await house.start(theme="80'er", lights=True)
    house.clear()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=16))
    await hass.async_block_till_done()
    sent = _by_entity(house.data("light_on"))
    assert sent[STRIP]["rgb_color"] == CYAN
    assert sent[STRIP]["transition"] == 3
    # Julemusik has fixed colours: the rotation stops.
    await house.start(theme="Julemusik")
    house.clear()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=40))
    await hass.async_block_till_done()
    assert house.calls["light_on"] == []


async def test_light_group_is_split_into_lamps(house: House) -> None:
    hass = house.hass
    hass.states.async_set("light.room", "on", {"entity_id": [STRIP, SPOT], "supported_color_modes": ["xy"]})
    hass.config_entries.async_update_entry(
        house.entry, options={**house.entry.options, "lights": ["light.room", WHITE]}
    )
    await hass.async_block_till_done()
    assert house.manager.lights() == [STRIP, SPOT, WHITE]
    await house.switch("theme_lights", True)
    assert {s["entity_id"] for s in house.manager.data["snapshot"]} == {STRIP, SPOT, WHITE}


async def test_removing_the_integration_restores(house: House) -> None:
    hass = house.hass
    await house.start(theme="80'er", lights=True)
    house.change(SPOT, "on", color_mode="hs", hs_color=[180, 100], brightness=204)
    house.change("input_boolean.guests", "on")
    house.clear()
    assert await hass.config_entries.async_remove(house.entry.entry_id)
    await hass.async_block_till_done()
    assert SPOT in _by_entity(house.data("light_off"))
    assert house.data("off") == [{"entity_id": ["input_boolean.guests"]}]
