"""Festtilstand: party mode with themes, music, theme lights and a jukebox."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .const import CONF_SIDEBAR, DOMAIN, ENQUEUE_MODES, MEDIA_TYPES
from .manager import Manager
from .panel import async_register_frontend, async_remove_frontend

PLATFORMS = [Platform.SELECT, Platform.SWITCH]

type FesttilstandConfigEntry = ConfigEntry[Manager]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_COLOR = vol.All(vol.ExactSequence([vol.Coerce(int)] * 3), [vol.Range(min=0, max=255)])


def _manager(hass: HomeAssistant) -> Manager:
    for entry in hass.config_entries.async_entries(DOMAIN):
        manager = getattr(entry, "runtime_data", None)
        if isinstance(manager, Manager):
            return manager
    raise ServiceValidationError("Festtilstand is not set up")


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    async def _start(call: ServiceCall) -> None:
        manager = _manager(hass)
        if "speakers" in call.data:
            await manager.async_set_speakers(call.data["speakers"], call.context)
        if call.data.get("theme"):
            await manager.async_start_theme(call.data["theme"], call.context)
        else:
            await manager.async_set_party(True, call.context)
        if "lights" in call.data:
            await manager.async_set_lights(call.data["lights"], call.context)

    async def _stop(call: ServiceCall) -> None:
        await _manager(hass).async_set_party(False, call.context)

    async def _request(call: ServiceCall) -> None:
        await _manager(hass).async_request(
            call.data["media_id"], call.data.get("media_type"), call.data["position"], call.context
        )

    async def _search(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_search(
            call.data["query"], call.data["media_types"], call.data["limit"], call.context
        )

    async def _queue(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_queue(call.context)

    async def _set_theme(call: ServiceCall) -> None:
        await _manager(hass).async_save_theme(
            name=call.data["name"],
            icon=call.data.get("icon"),
            playlist=call.data.get("playlist"),
            colors=call.data.get("colors"),
            rotate=call.data.get("rotate"),
        )

    async def _delete_theme(call: ServiceCall) -> None:
        await _manager(hass).async_delete_theme(call.data["theme"])

    hass.services.async_register(
        DOMAIN,
        "start",
        _start,
        schema=vol.Schema(
            {
                vol.Optional("theme"): cv.string,
                vol.Optional("speakers"): cv.entity_ids,
                vol.Optional("lights"): cv.boolean,
            }
        ),
    )
    hass.services.async_register(DOMAIN, "stop", _stop, schema=vol.Schema({}))
    hass.services.async_register(
        DOMAIN,
        "request",
        _request,
        schema=vol.Schema(
            {
                vol.Required("media_id"): cv.string,
                vol.Optional("media_type"): vol.In(MEDIA_TYPES),
                vol.Optional("position", default="next"): vol.In(ENQUEUE_MODES),
            }
        ),
    )
    hass.services.async_register(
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
    hass.services.async_register(
        DOMAIN, "queue", _queue, schema=vol.Schema({}), supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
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
            }
        ),
    )
    hass.services.async_register(
        DOMAIN, "delete_theme", _delete_theme, schema=vol.Schema({vol.Required("theme"): cv.string})
    )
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
