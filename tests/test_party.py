"""Party mode, themes, speakers and the jukebox."""

from __future__ import annotations

from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.festtilstand.const import DOMAIN

from .conftest import BATH, EVERYWHERE, GUESTS, KITCHEN, House


async def test_entities(house: House) -> None:
    hass = house.hass
    assert house.entity_id("party") == "switch.festtilstand"
    assert hass.states.get(house.entity_id("party")).state == "off"
    theme = hass.states.get(house.entity_id("theme"))
    assert theme.state == "None"
    assert theme.attributes["options"][:3] == ["None", "80'er", "90'er"]
    assert len(theme.attributes["themes"]) == 19
    kitchen = hass.states.get(house.entity_id(f"speaker_{KITCHEN}"))
    assert kitchen.attributes["player"] == KITCHEN
    assert kitchen.attributes["friendly_name"] == "Festtilstand Speaker Kitchen"
    # Only the first speaker takes part until others are switched on.
    assert kitchen.state == "on"
    assert hass.states.get(house.entity_id(f"speaker_{BATH}")).state == "off"


async def test_start_theme_plays_on_first_speaker(house: House) -> None:
    await house.start(theme="80'er")
    assert house.data("on") == [{"entity_id": [GUESTS]}]
    assert house.data("shuffle") == [{"entity_id": [KITCHEN], "shuffle": True}]
    assert house.data("play") == [
        {"entity_id": [KITCHEN], "media_id": "80s Party", "media_type": "playlist", "enqueue": "replace"}
    ]
    assert house.calls["join"] == []
    party = house.hass.states.get(house.entity_id("party"))
    assert party.state == "on"
    assert party.attributes["theme"] == "80'er"
    assert party.attributes["leader"] == KITCHEN
    assert house.hass.states.get(house.entity_id("theme")).state == "80'er"


async def test_select_starts_and_clears_theme(house: House) -> None:
    hass, select = house.hass, house.entity_id("theme")
    await hass.services.async_call(
        "select", "select_option", {"entity_id": select, "option": "Julemusik"}, blocking=True
    )
    assert house.data("play")[0]["media_id"] == "Julehits"
    assert hass.states.get(house.entity_id("party")).state == "on"
    await hass.services.async_call("select", "select_option", {"entity_id": select, "option": "None"}, blocking=True)
    assert house.data("stop") == [{"entity_id": [KITCHEN]}]
    assert hass.states.get(select).state == "None"
    # Party mode stays on: only the music stops.
    assert hass.states.get(house.entity_id("party")).state == "on"


async def test_unknown_theme(house: House) -> None:
    with pytest.raises(ServiceValidationError):
        await house.start(theme="Polka")
    assert house.hass.states.get(house.entity_id("party")).state == "off"


async def test_stop_puts_everything_back(house: House) -> None:
    await house.start(theme="90'er")
    house.change(GUESTS, "on")
    house.clear()
    await house.hass.services.async_call(DOMAIN, "stop", {}, blocking=True)
    assert house.data("stop") == [{"entity_id": [KITCHEN]}]
    assert house.data("off") == [{"entity_id": [GUESTS]}]
    assert house.manager.data["theme"] is None
    assert house.hass.states.get(house.entity_id("party")).state == "off"


async def test_follow_already_on_is_left_on(house: House) -> None:
    house.hass.states.async_set(GUESTS, "on")
    await house.switch("party", True)
    await house.switch("party", False)
    assert house.calls["on"] == []
    assert house.calls["off"] == []


async def test_two_speakers_are_joined(house: House) -> None:
    await house.switch(f"speaker_{BATH}", True)
    assert house.calls["play"] == []  # no theme yet: nothing plays
    await house.start(theme="80'er")
    assert house.data("join") == [{"entity_id": [KITCHEN], "group_members": [BATH]}]
    assert house.data("play")[0]["entity_id"] == [KITCHEN]
    assert house.manager.data["joined"] == [BATH]
    house.clear()
    await house.switch("party", False)
    assert house.data("unjoin") == [{"entity_id": [BATH]}]
    assert house.data("stop") == [{"entity_id": [KITCHEN]}]
    assert house.manager.data["joined"] == []


async def test_speakers_that_cannot_join_play_alone(house: House) -> None:
    hass = house.hass
    hass.services.async_remove("media_player", "join")
    async_mock_service(hass, "media_player", "join", raise_exception=HomeAssistantError("cannot group"))
    await house.switch(f"speaker_{BATH}", True)
    await house.start(theme="80'er")
    assert house.data("play")[0]["entity_id"] == [KITCHEN, BATH]
    assert house.data("shuffle")[0]["entity_id"] == [KITCHEN, BATH]
    assert house.manager.data["joined"] == []


async def test_group_player_covers_its_members(house: House) -> None:
    await house.start(speakers=[BATH, EVERYWHERE], theme="80'er")
    # Bath is a member of the group player, so it is not sent the music twice.
    assert house.data("play")[0]["entity_id"] == [EVERYWHERE]
    assert house.calls["join"] == []
    assert house.manager.selected_speakers() == [BATH, EVERYWHERE]


async def test_speaker_added_and_removed_while_playing(house: House) -> None:
    await house.start(theme="80'er")
    house.clear()
    await house.switch(f"speaker_{BATH}", True)
    assert house.data("join") == [{"entity_id": [KITCHEN], "group_members": [BATH]}]
    assert house.calls["play"] == []
    await house.switch(f"speaker_{BATH}", False)
    assert house.data("unjoin") == [{"entity_id": [BATH]}]
    assert house.manager.data["joined"] == []


async def test_unavailable_speaker_is_skipped(house: House) -> None:
    house.hass.states.async_set(KITCHEN, "unavailable")
    await house.switch(f"speaker_{BATH}", True)
    await house.start(theme="80'er")
    assert house.data("play")[0]["entity_id"] == [BATH]
    assert house.hass.states.get(house.entity_id(f"speaker_{KITCHEN}")).state == "unavailable"


async def test_no_speaker(house: House) -> None:
    house.hass.states.async_set(KITCHEN, "unavailable")
    with pytest.raises(ServiceValidationError):
        await house.start(theme="80'er")
    # The party is on and the theme is chosen even though nothing could play.
    assert house.manager.data["on"] is True


async def test_start_with_unknown_speaker(house: House) -> None:
    with pytest.raises(ServiceValidationError):
        await house.start(speakers=["media_player.neighbour"])


async def test_request(house: House) -> None:
    hass = house.hass
    await house.start(theme="80'er")
    house.clear()
    await hass.services.async_call(DOMAIN, "request", {"media_id": "tidal://track/1"}, blocking=True)
    # Nothing is playing yet, so the wish plays now.
    assert house.data("play") == [{"entity_id": [KITCHEN], "media_id": "tidal://track/1", "enqueue": "play"}]
    house.change(KITCHEN, "playing")
    house.clear()
    await hass.services.async_call(
        DOMAIN, "request", {"media_id": "Dancing Queen", "media_type": "track", "position": "add"}, blocking=True
    )
    assert house.data("play") == [
        {"entity_id": [KITCHEN], "media_id": "Dancing Queen", "media_type": "track", "enqueue": "add"}
    ]
    assert house.calls["shuffle"] == []
    # A wish is put next when Music Assistant cannot be asked where the other wishes are.
    house.clear()
    await hass.services.async_call(DOMAIN, "request", {"media_id": "Africa", "media_type": "track"}, blocking=True)
    assert house.data("play") == [
        {"entity_id": [KITCHEN], "media_id": "Africa", "media_type": "track", "enqueue": "next"}
    ]


async def test_search_and_queue(house: House) -> None:
    hass = house.hass
    MockConfigEntry(domain="music_assistant", entry_id="ma1").add_to_hass(hass)
    search = async_mock_service(
        hass,
        "music_assistant",
        "search",
        response={"tracks": [{"name": "Dancing Queen", "uri": "tidal://track/1"}]},
        supports_response=SupportsResponse.ONLY,
    )
    queue = async_mock_service(
        hass,
        "music_assistant",
        "get_queue",
        response={KITCHEN: {"current_item": {"name": "A"}, "next_item": {"name": "B"}}},
        supports_response=SupportsResponse.ONLY,
    )
    result = await hass.services.async_call(DOMAIN, "search", {"query": "dancing"}, blocking=True, return_response=True)
    assert result["tracks"][0]["uri"] == "tidal://track/1"
    assert dict(search[0].data) == {"config_entry_id": "ma1", "name": "dancing", "media_type": ["track"], "limit": 10}
    result = await hass.services.async_call(DOMAIN, "queue", {}, blocking=True, return_response=True)
    # Without the Music Assistant client only the next song is known.
    assert result == {
        "leader": KITCHEN,
        "queue": {"current_item": {"name": "A"}, "next_item": {"name": "B"}},
        "items": None,
        "more": 0,
    }
    assert dict(queue[0].data) == {"entity_id": KITCHEN}


async def test_set_and_delete_theme(house: House) -> None:
    hass = house.hass
    await hass.services.async_call(
        DOMAIN,
        "set_theme",
        {"name": "Schlager", "icon": "🎤", "playlist": "Schlager Party", "colors": [[255, 0, 0], [0, 0, 255]]},
        blocking=True,
    )
    await hass.async_block_till_done()
    themes = house.entry.options["themes"]
    assert themes[-1] == {
        "id": "schlager",
        "name": "Schlager",
        "icon": "🎤",
        "playlist": "Schlager Party",
        "colors": [[255, 0, 0], [0, 0, 255]],
        "rotate": True,
        "group": "party",
        "brightness": None,
    }
    assert "Schlager" in hass.states.get(house.entity_id("theme")).attributes["options"]
    # The same name again changes the theme and keeps what is not given.
    await hass.services.async_call(DOMAIN, "set_theme", {"name": "schlager", "rotate": False}, blocking=True)
    await hass.async_block_till_done()
    themes = house.entry.options["themes"]
    assert len(themes) == 20
    assert themes[-1]["playlist"] == "Schlager Party"
    assert themes[-1]["rotate"] is False
    await hass.services.async_call(DOMAIN, "delete_theme", {"theme": "Schlager"}, blocking=True)
    await hass.async_block_till_done()
    assert len(house.entry.options["themes"]) == 19


async def test_state_survives_reload(house: House) -> None:
    hass = house.hass
    await house.switch(f"speaker_{BATH}", True)
    await house.start(theme="Nytår")
    assert await hass.config_entries.async_reload(house.entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(house.entity_id("party")).state == "on"
    assert hass.states.get(house.entity_id("theme")).state == "Nytår"
    assert house.manager.selected_speakers() == [KITCHEN, BATH]


async def test_removed_speaker_loses_its_switch(house: House) -> None:
    hass = house.hass
    bath = house.entity_id(f"speaker_{BATH}")
    hass.config_entries.async_update_entry(
        house.entry, options={**house.entry.options, "speakers": [KITCHEN, EVERYWHERE]}
    )
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get(bath) is None
    assert hass.states.get(bath) is None
    assert hass.states.get(house.entity_id(f"speaker_{KITCHEN}")) is not None
