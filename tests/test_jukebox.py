"""The whole queue, wishes in order, continuing with the theme, speakers on the page and the QR code."""

from __future__ import annotations

import copy
from datetime import timedelta
from types import SimpleNamespace
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.festtilstand.const import DEFAULT_THEMES, DOMAIN

from .conftest import BATH, EVERYWHERE, KITCHEN, SPOT, STRIP, WHITE, House, set_states

QUEUE = "queue-kitchen"


class FakeMass:
    """Stands in for the Music Assistant client: one queue, and the commands the integration sends."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.items: list[dict[str, Any]] = []
        self.index = 0
        self.commands: list[tuple[str, dict[str, Any]]] = []
        self.player_queues = self
        self.server_info = SimpleNamespace(base_url="http://ma.local:8095", schema_version=28)
        self._n = 0
        hass.services.async_register("music_assistant", "play_media", self._play_media)
        entry = MockConfigEntry(domain="music_assistant", entry_id="ma1")
        entry.add_to_hass(hass)
        entry.runtime_data = SimpleNamespace(mass=self)

    def song(self, name: str, **extra: Any) -> dict[str, Any]:
        self._n += 1
        return {
            "queue_item_id": f"item{self._n}",
            "name": f"Artist - {name}",
            "duration": 200,
            "media_item": {"name": name, "uri": f"tidal://track/{name}", "artists": [{"name": "Artist"}]},
            **extra,
        }

    def get(self, queue_id: str) -> Any:
        if queue_id != QUEUE:
            return None
        return SimpleNamespace(current_index=self.index, items=len(self.items))

    async def send_command(self, command: str, **data: Any) -> Any:
        self.commands.append((command, data))
        if command == "player_queues/items":
            return self.items[data["offset"] : data["offset"] + data["limit"]]
        if command == "player_queues/move_item":
            at = next(n for n, item in enumerate(self.items) if item["queue_item_id"] == data["queue_item_id"])
            self.items.insert(at + data["pos_shift"], self.items.pop(at))
            return None
        raise ValueError(command)

    async def _play_media(self, call: ServiceCall) -> None:
        if call.data["enqueue"] == "replace":
            self.items = [self.song(f"{call.data['media_id']} {n}") for n in range(1, 5)]
            self.index = 0
        elif call.data["enqueue"] == "add":
            self.items.append(self.song(call.data["media_id"]))
        else:
            self.items.insert(self.index + 1, self.song(call.data["media_id"]))

    def names(self) -> list[str]:
        return [item["media_item"]["name"] for item in self.items]


async def _playing(house: House, theme: str = "80'er") -> FakeMass:
    mass = FakeMass(house.hass)
    house.change(KITCHEN, "idle", active_queue=QUEUE)
    await house.start(theme=theme)
    house.change(KITCHEN, "playing")
    await house.hass.async_block_till_done()
    return mass


async def _wish(house: House, name: str, position: str | None = None) -> None:
    data = {"media_id": name, "media_type": "track"}
    if position:
        data["position"] = position
    await house.hass.services.async_call(DOMAIN, "request", data, blocking=True)


async def _queue(house: House) -> dict[str, Any]:
    return await house.hass.services.async_call(DOMAIN, "queue", {}, blocking=True, return_response=True)


async def _later(hass: HomeAssistant, seconds: float) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


async def test_wishes_play_in_the_order_they_were_made(house: House) -> None:
    mass = await _playing(house)
    assert mass.names() == ["80s Party 1", "80s Party 2", "80s Party 3", "80s Party 4"]
    await _wish(house, "Africa")
    await _wish(house, "Jump")
    await _wish(house, "Vogue")
    assert mass.names() == ["80s Party 1", "Africa", "Jump", "Vogue", "80s Party 2", "80s Party 3", "80s Party 4"]
    # "next" goes in front of the wishes, "add" to the very end.
    await _wish(house, "Now", "next")
    await _wish(house, "Last", "add")
    assert mass.names()[1:3] == ["Now", "Africa"]
    assert mass.names()[-1] == "Last"
    # The song changes: the wishes that are left keep their order, and a new wish comes after them.
    mass.index = 2
    await _wish(house, "Thriller")
    assert mass.names()[2:6] == ["Africa", "Jump", "Vogue", "Thriller"]


async def test_the_whole_queue(house: House) -> None:
    hass = house.hass
    mass = await _playing(house)
    async_mock_service(
        hass,
        "music_assistant",
        "get_queue",
        response={KITCHEN: {"current_item": {"queue_item_id": mass.items[0]["queue_item_id"]}}},
        supports_response=SupportsResponse.ONLY,
    )
    await _wish(house, "Africa")
    mass.items[2]["image"] = {"path": "https://img/2.jpg", "remotely_accessible": True}
    mass.items[3]["media_item"]["image"] = {"path": "/music/a b.jpg", "provider": "filesystem"}
    mass.items[3]["media_item"]["version"] = "Remastered"
    result = await _queue(house)
    assert result["leader"] == KITCHEN
    assert [item["name"] for item in result["items"]] == [
        "Africa",
        "80s Party 2",
        "80s Party 3 (Remastered)",
        "80s Party 4",
    ]
    assert [item["wish"] for item in result["items"]] == [True, False, False, False]
    assert result["items"][0]["artist"] == "Artist"
    assert result["items"][0]["image"] is None
    assert result["items"][1]["image"] == "https://img/2.jpg"
    assert result["items"][2]["image"] == (
        "http://ma.local:8095/imageproxy?path=/music/a%2520b.jpg&provider=filesystem&size=256"
    )
    assert result["more"] == 0
    assert result["current_wish"] is False
    # The party switch tells the open pages that the queue changed.
    assert hass.states.get(house.entity_id("party")).attributes["queue_rev"] == 2
    # A wish that has been played is forgotten.
    mass.index = 2
    result = await _queue(house)
    assert [item["wish"] for item in result["items"]] == [False, False]
    assert house.manager.data["wishes"] == []


async def test_queue_is_asked_for_by_player_id_without_an_active_queue(hass: HomeAssistant, house: House) -> None:
    mass = FakeMass(hass)
    await house.start(theme="80'er")
    house.change(KITCHEN, "playing")
    # The player has no active_queue attribute and is not in the entity registry: nothing more is known.
    assert (await _queue(house))["items"] is None
    assert mass.commands == []


async def test_continues_with_the_theme_when_the_queue_is_played(house: House) -> None:
    hass = house.hass
    mass = await _playing(house)
    manager = house.manager
    manager._last_start = 0
    mass.items = []
    house.change(KITCHEN, "idle")
    await _later(hass, 3)
    assert mass.items == []
    await _later(hass, 6)
    assert mass.names()[0] == "80s Party 1"
    assert hass.states.get(house.entity_id("theme")).state == "80'er"
    # Just after a start it waits, so a slow start is not taken for the end of the queue.
    house.change(KITCHEN, "playing")
    mass.items = []
    house.change(KITCHEN, "idle")
    await _later(hass, 12)
    assert mass.items == []
    manager._last_start -= 40  # as if 40 seconds had passed
    await _later(hass, 45)
    assert mass.names()[0] == "80s Party 1"


async def test_does_not_continue_after_a_pause_or_when_switched_off(house: House) -> None:
    hass = house.hass
    mass = await _playing(house)
    house.manager._last_start = 0
    mass.items = []
    # Paused, and the player gives up after a while: nothing starts by itself.
    house.change(KITCHEN, "paused")
    house.change(KITCHEN, "idle")
    await _later(hass, 10)
    assert mass.items == []
    # Music again, and then "Stop the music": the theme is gone.
    house.change(KITCHEN, "playing")
    await hass.services.async_call(DOMAIN, "stop_music", {}, blocking=True)
    house.change(KITCHEN, "idle")
    await _later(hass, 20)
    assert mass.items == []
    # The setting is switched off.
    hass.config_entries.async_update_entry(house.entry, options={**house.entry.options, "continue_theme": False})
    await hass.async_block_till_done()
    await house.start(theme="90'er")
    house.manager._last_start = 0
    house.change(KITCHEN, "playing")
    mass.items = []
    house.change(KITCHEN, "idle")
    await _later(hass, 30)
    assert mass.items == []


async def test_gives_up_when_the_theme_keeps_stopping(house: House) -> None:
    hass = house.hass
    mass = await _playing(house)
    starts = 0
    for _ in range(5):
        house.manager._last_start = 0
        mass.items = []
        house.change(KITCHEN, "playing")
        house.change(KITCHEN, "idle")
        await _later(hass, 60)
        starts += bool(mass.items)
    assert starts == 3


async def test_clear_queue_starts_the_theme_again(house: House) -> None:
    mass = await _playing(house)
    await _wish(house, "Africa")
    assert house.manager.data["wishes"]
    house.clear()
    await house.hass.services.async_call(DOMAIN, "clear_queue", {}, blocking=True)
    assert house.data("clear") == [{"entity_id": [KITCHEN]}]
    assert mass.names() == ["80s Party 1", "80s Party 2", "80s Party 3", "80s Party 4"]
    assert house.manager.data["wishes"] == []


@pytest.mark.parametrize("options", [{"speakers": []}], indirect=True)
async def test_every_music_assistant_player_is_offered_without_settings(house: House) -> None:
    hass, manager = house.hass, house.manager
    hass.states.async_set("media_player.tv", "idle", {"friendly_name": "TV"})
    hass.states.async_set("media_player.attic", "idle", {"friendly_name": "Attic", "mass_player_type": "player"})
    # Players by name, groups last; a player from somewhere else is not offered.
    assert manager.speakers == ["media_player.attic", BATH, KITCHEN, EVERYWHERE]
    party = hass.states.get(house.entity_id("party"))
    assert party.attributes["speakers_auto"] is True
    assert party.attributes["selected"] == []
    assert not [s for s in hass.states.async_entity_ids("switch") if "speaker" in s]
    await hass.services.async_call(DOMAIN, "set_speaker", {"speaker": KITCHEN, "on": True}, blocking=True)
    assert hass.states.get(house.entity_id("party")).attributes["selected"] == [KITCHEN]
    await house.start(theme="80'er")
    assert house.data("play")[0]["entity_id"] == [KITCHEN]
    # A chosen speaker that stops answering stays in the list.
    hass.states.async_set(KITCHEN, "unavailable")
    assert KITCHEN in manager.speakers
    assert manager.targets() == []


async def test_a_theme_has_its_own_light_level(house: House) -> None:
    await house.start(theme="Lounge", lights=True)
    calls = house.data("light_on")
    assert {call["brightness_pct"] for call in calls} == {30}
    assert sorted(e for call in calls for e in call["entity_id"]) == [SPOT, STRIP, WHITE]
    house.clear()
    # A theme without its own level uses the common one.
    await house.start(theme="80'er")
    assert {call["brightness_pct"] for call in house.data("light_on")} == {80}


async def test_new_themes_are_added_once_to_an_older_installation(hass: HomeAssistant, options: dict[str, Any]) -> None:
    set_states(hass)
    old = [t for t in copy.deepcopy(DEFAULT_THEMES)[:8] if t["id"] != "jul"]
    old.append({"id": "mine", "name": "disco", "icon": "🎉", "playlist": "", "colors": [[1, 2, 3]], "rotate": True})
    entry = MockConfigEntry(domain=DOMAIN, data={}, options={**options, "themes": old}, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    ids = [t["id"] for t in entry.options["themes"]]
    assert entry.minor_version == 2
    # The user's own themes come first; a deleted theme stays deleted, and a name in use is left alone.
    assert ids[:8] == ["80er", "90er", "00er", "moderne", "bodega", "sommer", "nytaar", "mine"]
    assert "hyggemusik" in ids and "jul" not in ids and "disco" not in ids
    assert len(ids) == 18
    # Deleting a new theme afterwards is final.
    themes = [t for t in entry.options["themes"] if t["id"] != "lounge"]
    hass.config_entries.async_update_entry(entry, options={**entry.options, "themes": themes})
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert "lounge" not in [t["id"] for t in entry.options["themes"]]


async def test_qr_code(house: House) -> None:
    hass = house.hass

    async def qr(**data: Any) -> dict[str, Any]:
        return await hass.services.async_call(DOMAIN, "qr", data, blocking=True, return_response=True)

    result = await qr(url="http://192.168.1.2:8123/festtilstand")
    assert result["url"] == "http://192.168.1.2:8123/festtilstand"
    rows = result["rows"]
    assert len(rows) >= 21 and all(len(row) == len(rows) and set(row) <= {"0", "1"} for row in rows)
    # The three corner squares of a QR code.
    assert rows[0][:7] == "1111111" and rows[0][-7:] == "1111111" and rows[-1][:7] == "1111111"
    # The address from the settings wins over the one the page gives.
    hass.config_entries.async_update_entry(
        house.entry, options={**house.entry.options, "wish_url": "https://fest.example"}
    )
    await hass.async_block_till_done()
    assert (await qr(url="http://192.168.1.2:8123/festtilstand"))["url"] == "https://fest.example"
