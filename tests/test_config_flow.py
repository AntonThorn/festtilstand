"""Setting up and the options: settings and themes."""

from __future__ import annotations

import json
from pathlib import Path

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.festtilstand.const import DOMAIN, VERSION

from .conftest import BATH, KITCHEN, STRIP, House, set_states

ROOT = Path(__file__).parent.parent / "custom_components" / DOMAIN


async def test_user_flow(hass: HomeAssistant) -> None:
    set_states(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"lights": [STRIP]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    options = result["options"]
    assert options["lights"] == [STRIP]
    assert options["speakers"] == []
    assert options["follow"] == []
    assert options["shuffle"] is True
    assert [t["name"] for t in options["themes"]][:2] == ["80'er", "90'er"]
    await hass.async_block_till_done()
    # Only one Festtilstand.
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT


async def _menu(house: House, step: str) -> dict:
    flow = house.hass.config_entries.options
    result = await flow.async_init(house.entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    return await flow.async_configure(result["flow_id"], {"next_step_id": step})


async def test_settings(house: House) -> None:
    flow = house.hass.config_entries.options
    result = await _menu(house, "settings")
    assert result["type"] is FlowResultType.FORM
    # Lights and "also switch on" are emptied in the form, so they are not in the input.
    result = await flow.async_configure(
        result["flow_id"],
        {
            "speakers": [BATH],
            "shuffle": False,
            "sync": True,
            "continue_theme": False,
            "stop_music": False,
            "brightness": 60,
            "rotate_seconds": 0,
            "sidebar": False,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await house.hass.async_block_till_done()
    options = house.entry.options
    assert options["speakers"] == [BATH]
    assert options["lights"] == []
    assert options["follow"] == []
    assert options["brightness"] == 60
    assert options["continue_theme"] is False
    assert options["wish_url"] == ""
    assert len(options["themes"]) == 19
    assert house.manager.selected_speakers() == [BATH]


async def test_add_theme(house: House) -> None:
    flow = house.hass.config_entries.options
    result = await _menu(house, "add_theme")
    assert result["step_id"] == "theme"
    result = await flow.async_configure(
        result["flow_id"], {"name": "julemusik", "color1": [1, 2, 3], "rotate": True, "group": "party"}
    )
    assert result["errors"] == {"name": "name_taken"}
    result = await flow.async_configure(
        result["flow_id"],
        {
            "name": "Rock & æøå",
            "playlist": "Rock Classics",
            "color1": [1, 2, 3],
            "color3": [4, 5, 6],
            "rotate": False,
            "group": "cozy",
            "brightness": 35,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert house.entry.options["themes"][-1] == {
        "id": "rock_aeoeaa",
        "name": "Rock & æøå",
        "icon": "🎉",
        "playlist": "Rock Classics",
        "colors": [[1, 2, 3], [4, 5, 6]],
        "rotate": False,
        "group": "cozy",
        "brightness": 35,
    }


async def test_edit_theme(house: House) -> None:
    flow = house.hass.config_entries.options
    result = await _menu(house, "edit_theme")
    result = await flow.async_configure(result["flow_id"], {"theme": "jul"})
    assert result["step_id"] == "theme"
    result = await flow.async_configure(
        result["flow_id"],
        {
            "name": "Jul",
            "icon": "🎅",
            "playlist": "tidal://playlist/1",
            "color1": [255, 0, 0],
            "rotate": False,
            "group": "party",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    themes = house.entry.options["themes"]
    assert len(themes) == 19
    assert next(t for t in themes if t["id"] == "lounge")["brightness"] == 30
    jul = next(t for t in themes if t["id"] == "jul")
    assert (jul["name"], jul["icon"], jul["playlist"], jul["colors"]) == (
        "Jul",
        "🎅",
        "tidal://playlist/1",
        [[255, 0, 0]],
    )
    # The order of the themes is kept.
    assert themes.index(jul) == 5


async def test_delete_themes(house: House) -> None:
    flow = house.hass.config_entries.options
    result = await _menu(house, "delete_theme")
    result = await flow.async_configure(result["flow_id"], {"themes": ["jul", "nytaar"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    themes = [t["id"] for t in house.entry.options["themes"]]
    assert themes[:6] == ["80er", "90er", "00er", "moderne", "bodega", "sommer"]
    assert len(themes) == 17


def _keys(node: object, path: str = "") -> set[str]:
    if not isinstance(node, dict):
        return {path}
    return {key for name, child in node.items() for key in _keys(child, f"{path}/{name}")}


def test_files_agree() -> None:
    manifest = json.loads((ROOT / "manifest.json").read_text())
    assert manifest["version"] == VERSION
    en = json.loads((ROOT / "translations" / "en.json").read_text())
    da = json.loads((ROOT / "translations" / "da.json").read_text())
    assert _keys(en) == _keys(da)
    assert json.loads((ROOT / "strings.json").read_text()) == en
    assert f'const VERSION = "{VERSION}"' in (ROOT / "frontend" / "festtilstand-panel.js").read_text()
    assert KITCHEN  # keeps the shared names imported in one place
