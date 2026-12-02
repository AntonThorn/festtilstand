"""The page: the sidebar panel and the file the panel and the card are loaded from.

Needs the Home Assistant frontend package (home-assistant-frontend); skipped without it.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.festtilstand.const import DOMAIN, VERSION
from custom_components.festtilstand.panel import MODULE_URL, PANEL_PATH

from .conftest import set_states

pytest.importorskip("hass_frontend")


async def test_panel_is_registered_and_served(hass: HomeAssistant, hass_client, options: dict[str, Any]) -> None:
    from homeassistant.components import frontend  # noqa: PLC0415

    set_states(hass)
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="Festtilstand", data={}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    panel = hass.data[frontend.DATA_PANELS][PANEL_PATH]
    assert panel.sidebar_title == "Festtilstand"
    assert panel.sidebar_icon == "mdi:party-popper"
    assert panel.require_admin is False
    assert panel.config["_panel_custom"]["name"] == "festtilstand-panel"
    assert panel.config["_panel_custom"]["module_url"] == MODULE_URL
    # The same file is loaded on every page, which makes the card available.
    assert MODULE_URL in hass.data[frontend.DATA_EXTRA_MODULE_URL].urls
    assert MODULE_URL.endswith(f"?v={VERSION}")

    client = await hass_client()
    response = await client.get(MODULE_URL)
    assert response.status == 200
    text = await response.text()
    assert 'customElements.define("festtilstand-panel"' in text
    assert 'customElements.define("festtilstand-card"' in text

    # Hidden from the sidebar: the page still exists, without a title.
    hass.config_entries.async_update_entry(entry, options={**entry.options, "sidebar": False})
    await hass.async_block_till_done()
    assert hass.data[frontend.DATA_PANELS][PANEL_PATH].sidebar_title is None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert PANEL_PATH not in hass.data[frontend.DATA_PANELS]
