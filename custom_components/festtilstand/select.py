"""Select: the theme."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import FestEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([ThemeSelect(hass, entry)])


class ThemeSelect(FestEntity, SelectEntity):
    """Choosing a theme starts its music; the first option stops it."""

    _attr_translation_key = "theme"
    _attr_icon = "mdi:music-box-multiple"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(entry, "theme")
        self._none = "Intet" if hass.config.language.startswith("da") else "None"

    @property
    def options(self) -> list[str]:
        return [self._none, *(t["name"] for t in self.manager.themes)]

    @property
    def current_option(self) -> str:
        theme = self.manager.current_theme
        return theme["name"] if theme else self._none

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        theme = self.manager.current_theme
        return {"theme_id": theme["id"] if theme else None, "themes": self.manager.themes}

    async def async_select_option(self, option: str) -> None:
        await self.manager.async_require(["theme"], self._context)
        if option == self._none:
            await self.manager.async_clear_theme(self._context)
        else:
            await self.manager.async_start_theme(option, self._context)
