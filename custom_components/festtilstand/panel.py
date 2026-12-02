"""Serves the page: a sidebar panel and a dashboard card, both from one JavaScript file."""

from __future__ import annotations

from pathlib import Path

from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, VERSION

URL_BASE = "/festtilstand_static"
PANEL_PATH = "festtilstand"
MODULE_URL = f"{URL_BASE}/festtilstand-panel.js?v={VERSION}"
_DATA = f"{DOMAIN}_frontend"


async def async_register_frontend(hass: HomeAssistant, *, sidebar: bool) -> None:
    """Register the static files, the card and the panel. Does nothing without a frontend."""
    if hass.http is None or "frontend" not in hass.config.components:
        return
    from homeassistant.components import frontend, panel_custom  # noqa: PLC0415
    from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

    if not hass.data.get(_DATA):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(URL_BASE, str(Path(__file__).parent / "frontend"), False)]
        )
        # Loads the file on every page, so the card works without adding a dashboard resource.
        frontend.add_extra_js_url(hass, MODULE_URL)
        hass.data[_DATA] = True

    async_remove_frontend(hass)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_PATH,
        webcomponent_name="festtilstand-panel",
        sidebar_title="Festtilstand" if sidebar else None,
        sidebar_icon="mdi:party-popper" if sidebar else None,
        module_url=MODULE_URL,
        require_admin=False,
        config={},
    )


@callback
def async_remove_frontend(hass: HomeAssistant) -> None:
    if "frontend" not in hass.config.components:
        return
    from homeassistant.components import frontend  # noqa: PLC0415

    if PANEL_PATH in hass.data.get(frontend.DATA_PANELS, {}):
        frontend.async_remove_panel(hass, PANEL_PATH)
