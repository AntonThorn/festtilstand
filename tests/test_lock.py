"""The admin code: what it locks, who may pass without it, and wrong codes."""

from __future__ import annotations

from typing import Any

from homeassistant.core import Context, HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError, Unauthorized
import pytest

from custom_components.festtilstand.const import DOMAIN, hash_code

from .conftest import BATH, KITCHEN, House

SALT = "00112233445566778899aabbccddeeff"
CODE = "2468"


@pytest.fixture
def options(options: dict[str, Any]) -> dict[str, Any]:
    """The usual house, with an admin code and the default locks."""
    return {**options, "code_salt": SALT, "code_hash": hash_code(CODE, SALT)}


async def _guest(hass: HomeAssistant) -> Context:
    """A user who is not an administrator. The first user of a house is always the owner."""
    if not any(user.is_owner for user in await hass.auth.async_get_users()):
        await hass.auth.async_create_user("Owner", group_ids=["system-admin"])
    user = await hass.auth.async_create_user("Guest", group_ids=["system-users"])
    assert not user.is_admin
    return Context(user_id=user.id)


async def _admin(hass: HomeAssistant) -> Context:
    user = await hass.auth.async_create_user("Owner", group_ids=["system-admin"])
    return Context(user_id=user.id)


async def _call(house: House, service: str, context: Context | None = None, **data: Any) -> Any:
    return await house.hass.services.async_call(
        DOMAIN, service, data, blocking=True, context=context, return_response=service == "unlock"
    )


async def test_locked_actions_are_shown(house: House) -> None:
    party = house.hass.states.get(house.entity_id("party"))
    assert party.attributes["locked"] == ["party", "theme", "speakers", "queue"]
    # Nothing about the code itself is in the state.
    assert "code" not in " ".join(party.attributes)


async def test_guest_needs_the_code(house: House) -> None:
    guest = await _guest(house.hass)
    with pytest.raises(ServiceValidationError) as err:
        await _call(house, "start", guest, theme="80'er")
    assert err.value.translation_key == "code_required"
    assert house.manager.data["on"] is False
    with pytest.raises(ServiceValidationError) as err:
        await _call(house, "start", guest, theme="80'er", code="1111")
    assert err.value.translation_key == "wrong_code"
    assert house.calls["play"] == []
    await _call(house, "start", guest, theme="80'er", code=CODE)
    assert house.manager.data["on"] is True
    assert house.data("play")[0]["media_id"] == "80s Party"


@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("stop", {}),
        ("stop_music", {}),
        ("set_speaker", {"speaker": BATH, "on": True}),
        ("clear_queue", {}),
    ],
)
async def test_every_locked_service_refuses_a_guest(house: House, service: str, data: dict[str, Any]) -> None:
    await house.start(theme="80'er")
    guest = await _guest(house.hass)
    house.clear()
    with pytest.raises(ServiceValidationError) as err:
        await _call(house, service, guest, **data)
    assert err.value.translation_key == "code_required"
    assert all(calls == [] for calls in house.calls.values())
    assert house.manager.data["theme"] == "80er"


async def test_entities_refuse_a_guest(house: House) -> None:
    hass = house.hass
    guest = await _guest(hass)
    for domain, service, key, extra in (
        ("switch", "turn_on", "party", {}),
        ("switch", "turn_on", f"speaker_{BATH}", {}),
        ("select", "select_option", "theme", {"option": "80'er"}),
    ):
        with pytest.raises(ServiceValidationError):
            await hass.services.async_call(
                domain, service, {"entity_id": house.entity_id(key), **extra}, blocking=True, context=guest
            )
    assert house.manager.data["on"] is False
    assert house.manager.selected_speakers() == [KITCHEN]


async def test_admin_and_automations_pass(house: House) -> None:
    hass = house.hass
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": house.entity_id("party")}, blocking=True, context=await _admin(hass)
    )
    assert house.manager.data["on"] is True
    # No user at all: an automation or Home Assistant itself.
    await _call(house, "stop")
    assert house.manager.data["on"] is False


async def test_open_actions_stay_open(house: House) -> None:
    hass = house.hass
    await house.start(theme="80'er")
    guest = await _guest(hass)
    house.clear()
    # The jukebox, the theme lights, the volume and next song are not locked by default.
    await _call(house, "request", guest, media_id="tidal://track/1")
    await _call(house, "set_lights", guest, on=True)
    await _call(house, "set_volume", guest, speaker=KITCHEN, volume=40)
    assert house.data("play")[0]["media_id"] == "tidal://track/1"
    assert house.manager.data["lights_on"] is True
    assert house.data("volume") == [{"entity_id": [KITCHEN], "volume_level": 0.4}]
    await _call(house, "media", guest, command="next")
    assert house.data("next") == [{"entity_id": [KITCHEN]}]


async def test_clear_queue(house: House) -> None:
    await house.start(theme="80'er")
    guest = await _guest(house.hass)
    await _call(house, "clear_queue", guest, code=CODE)
    assert house.data("clear") == [{"entity_id": [KITCHEN]}]


async def test_unlock_and_too_many_wrong_codes(house: House) -> None:
    assert await _call(house, "unlock", code=CODE) == {"ok": True, "minutes": 5}
    for _ in range(5):
        assert (await _call(house, "unlock", code="0000"))["ok"] is False
    # Now even the right code has to wait.
    with pytest.raises(ServiceValidationError) as err:
        await _call(house, "unlock", code=CODE)
    assert err.value.translation_key == "too_many_tries"
    house.manager._blocked_until = 0
    assert (await _call(house, "unlock", code=CODE))["ok"] is True


async def test_themes_are_changed_by_admins_only(house: House) -> None:
    with pytest.raises(Unauthorized):
        await _call(house, "set_theme", await _guest(house.hass), name="Polka")
    assert len(house.entry.options["themes"]) == 19


async def test_options_set_and_remove_the_code(house: House) -> None:
    hass, flow = house.hass, house.hass.config_entries.options

    async def lock(**data: Any) -> None:
        result = await flow.async_init(house.entry.entry_id)
        result = await flow.async_configure(result["flow_id"], {"next_step_id": "lock"})
        assert result["type"] is FlowResultType.FORM
        result = await flow.async_configure(result["flow_id"], {"remove_code": False, "unlock_minutes": 10, **data})
        assert result["type"] is FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()

    await lock(new_code="1357", locked=["party", "volume"])
    options = house.entry.options
    assert options["locked"] == ["party", "volume"]
    assert options["unlock_minutes"] == 10
    assert "1357" not in str(dict(options))
    assert options["code_hash"] == hash_code("1357", options["code_salt"])
    assert options["code_salt"] != SALT
    assert await _call(house, "unlock", code="1357") == {"ok": True, "minutes": 10}
    assert (await _call(house, "unlock", code=CODE))["ok"] is False
    # An empty field keeps the code.
    await lock(locked=["party"])
    assert (await _call(house, "unlock", code="1357"))["ok"] is True
    await lock(remove_code=True, locked=["party"])
    assert house.entry.options["code_hash"] is None
    assert house.hass.states.get(house.entity_id("party")).attributes["locked"] == []
    await _call(house, "start", await _guest(hass), theme="80'er")
    assert house.manager.data["on"] is True


async def test_no_code_means_nothing_is_locked(hass: HomeAssistant, house: House) -> None:
    hass.config_entries.async_update_entry(
        house.entry, options={**house.entry.options, "code_hash": None, "code_salt": None}
    )
    await hass.async_block_till_done()
    assert await _call(house, "unlock", code="anything") == {"ok": True, "minutes": 5}
    await _call(house, "start", await _guest(hass), theme="80'er")
    assert house.manager.data["on"] is True
