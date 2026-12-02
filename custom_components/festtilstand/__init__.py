"""Festtilstand: party mode with themes, music, theme lights and a jukebox."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
import voluptuous as vol

from .const import (
    CONF_SIDEBAR,
    CONF_THEMES,
    CONF_UNLOCK_MINUTES,
    DOMAIN,
    ENQUEUE_MODES,
    MEDIA_TYPES,
    THEME_GROUPS,
    THEMES_ADDED_0_3,
    fail,
    with_new_themes,
)
from .manager import Manager
from .panel import async_register_frontend, async_remove_frontend

PLATFORMS = [Platform.SELECT, Platform.SWITCH]

type FesttilstandConfigEntry = ConfigEntry[Manager]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_COLOR = vol.All(vol.ExactSequence([vol.Coerce(int)] * 3), [vol.Range(min=0, max=255)])
_CODE = {vol.Optional("code"): cv.string}


def _manager(hass: HomeAssistant) -> Manager:
    for entry in hass.config_entries.async_entries(DOMAIN):
        manager = getattr(entry, "runtime_data", None)
        if isinstance(manager, Manager):
            return manager
    raise fail("not_set_up")


async def async_setup(hass: HomeAssistant, config: dict) -> bool:  # noqa: PLR0915
    async def _start(call: ServiceCall) -> None:
        manager = _manager(hass)
        needs = [
            action
            for action, wanted in (
                ("party", not manager.data["on"]),
                ("theme", bool(call.data.get("theme"))),
                ("speakers", "speakers" in call.data),
                ("lights", "lights" in call.data),
            )
            if wanted
        ]
        await manager.async_require(needs, call.context, call.data.get("code"))
        if "speakers" in call.data:
            await manager.async_set_speakers(call.data["speakers"], call.context)
        if call.data.get("theme"):
            await manager.async_start_theme(call.data["theme"], call.context)
        else:
            await manager.async_set_party(True, call.context)
        if "lights" in call.data:
            await manager.async_set_lights(call.data["lights"], call.context)

    async def _stop(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_require(["party"], call.context, call.data.get("code"))
        await manager.async_set_party(False, call.context)

    async def _stop_music(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_require(["theme"], call.context, call.data.get("code"))
        await manager.async_stop_music(call.context)

    async def _set_speaker(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_require(["speakers"], call.context, call.data.get("code"))
        await manager.async_set_speaker(call.data["speaker"], call.data["on"], call.context)

    async def _set_lights(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_require(["lights"], call.context, call.data.get("code"))
        await manager.async_set_lights(call.data["on"], call.context)

    async def _set_volume(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_require(["volume"], call.context, call.data.get("code"))
        await manager.async_set_volume(call.data["speaker"], call.data["volume"], call.context)

    async def _media(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_require(["transport"], call.context, call.data.get("code"))
        await manager.async_media(call.data["command"], call.context)

    async def _clear_queue(call: ServiceCall) -> None:
        manager = _manager(hass)
        await manager.async_require(["queue"], call.context, call.data.get("code"))
        await manager.async_clear_queue(call.context)

    async def _unlock(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass)
        return {
            "ok": await manager.async_check_code(call.data["code"]),
            "minutes": int(manager.option(CONF_UNLOCK_MINUTES)),
        }

    async def _request(call: ServiceCall) -> None:
        # A wish is open to everybody. Playing a song in front of the wishes is locked with the queue.
        if call.data["position"] in ("next", "play"):
            await _manager(hass).async_require(["queue"], call.context, call.data.get("code"))
        await _manager(hass).async_request(
            call.data["media_id"], call.data.get("media_type"), call.data["position"], call.context
        )

    async def _search(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_search(
            call.data["query"], call.data["media_types"], call.data["limit"], call.context
        )

    async def _queue(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_queue(call.context)

    async def _qr(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_qr(call.data.get("url"))

    async def _set_theme(call: ServiceCall) -> None:
        await _manager(hass).async_save_theme(
            name=call.data["name"],
            icon=call.data.get("icon"),
            playlist=call.data.get("playlist"),
            colors=call.data.get("colors"),
            rotate=call.data.get("rotate"),
            group=call.data.get("group"),
            brightness=call.data.get("brightness"),
        )

    async def _delete_theme(call: ServiceCall) -> None:
        await _manager(hass).async_delete_theme(call.data["theme"])

    register = hass.services.async_register
    register(
        DOMAIN,
        "start",
        _start,
        schema=vol.Schema(
            {
                vol.Optional("theme"): cv.string,
                vol.Optional("speakers"): cv.entity_ids,
                vol.Optional("lights"): cv.boolean,
                **_CODE,
            }
        ),
    )
    register(DOMAIN, "stop", _stop, schema=vol.Schema(_CODE))
    register(DOMAIN, "stop_music", _stop_music, schema=vol.Schema(_CODE))
    register(
        DOMAIN,
        "set_speaker",
        _set_speaker,
        schema=vol.Schema({vol.Required("speaker"): cv.entity_id, vol.Required("on"): cv.boolean, **_CODE}),
    )
    register(DOMAIN, "set_lights", _set_lights, schema=vol.Schema({vol.Required("on"): cv.boolean, **_CODE}))
    register(
        DOMAIN,
        "set_volume",
        _set_volume,
        schema=vol.Schema(
            {
                vol.Required("speaker"): cv.entity_id,
                vol.Required("volume"): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
                **_CODE,
            }
        ),
    )
    register(
        DOMAIN,
        "media",
        _media,
        schema=vol.Schema({vol.Required("command"): vol.In(("previous", "play_pause", "next")), **_CODE}),
    )
    register(DOMAIN, "clear_queue", _clear_queue, schema=vol.Schema(_CODE))
    register(
        DOMAIN,
        "unlock",
        _unlock,
        schema=vol.Schema({vol.Required("code"): cv.string}),
        supports_response=SupportsResponse.ONLY,
    )
    register(
        DOMAIN,
        "request",
        _request,
        schema=vol.Schema(
            {
                vol.Required("media_id"): cv.string,
                vol.Optional("media_type"): vol.In(MEDIA_TYPES),
                vol.Optional("position", default="wish"): vol.In(ENQUEUE_MODES),
                **_CODE,
            }
        ),
    )
    register(
        DOMAIN,
        "search",
        _search,
        schema=vol.Schema(
            {
                vol.Required("query"): vol.All(cv.string, vol.Length(min=1)),
                vol.Optional("media_types", default=["track"]): vol.All(cv.ensure_list, [vol.In(MEDIA_TYPES)]),
                vol.Optional("limit", default=10): vol.All(vol.Coerce(int), vol.Range(min=1, max=50)),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    register(DOMAIN, "queue", _queue, schema=vol.Schema({}), supports_response=SupportsResponse.ONLY)
    register(
        DOMAIN,
        "qr",
        _qr,
        schema=vol.Schema({vol.Optional("url"): vol.All(cv.string, vol.Length(max=500))}),
        supports_response=SupportsResponse.ONLY,
    )
    # Changing the themes is for administrators only.
    async_register_admin_service(
        hass,
        DOMAIN,
        "set_theme",
        _set_theme,
        schema=vol.Schema(
            {
                vol.Required("name"): vol.All(cv.string, vol.Length(min=1)),
                vol.Optional("icon"): cv.string,
                vol.Optional("playlist"): cv.string,
                vol.Optional("colors"): vol.All(cv.ensure_list, [_COLOR], vol.Length(min=1, max=8)),
                vol.Optional("rotate"): cv.boolean,
                vol.Optional("group"): vol.In(THEME_GROUPS),
                vol.Optional("brightness"): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
            }
        ),
    )
    async_register_admin_service(
        hass, DOMAIN, "delete_theme", _delete_theme, schema=vol.Schema({vol.Required("theme"): cv.string})
    )
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: FesttilstandConfigEntry) -> bool:
    """1.2 (version 0.3.0): the new themes are added once to an older installation."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        themes = with_new_themes(list(entry.options.get(CONF_THEMES, [])), THEMES_ADDED_0_3)
        hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_THEMES: themes}, minor_version=2)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: FesttilstandConfigEntry) -> bool:
    manager = Manager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await manager.async_start()
    await async_register_frontend(hass, sidebar=entry.options.get(CONF_SIDEBAR, True))
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: FesttilstandConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FesttilstandConfigEntry) -> bool:
    await entry.runtime_data.async_stop()
    async_remove_frontend(hass)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: FesttilstandConfigEntry) -> None:
    """Removing the integration puts the lights and the followed switches back first."""
    manager = Manager(hass, entry)
    await manager.async_load()
    await manager.async_reset()
    await manager.store.async_remove()
