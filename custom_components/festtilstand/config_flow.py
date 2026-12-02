"""Config flow and options flow for Festtilstand."""

from __future__ import annotations

import copy
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    ColorRGBSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import voluptuous as vol

from .const import (
    CONF_BRIGHTNESS,
    CONF_CODE_HASH,
    CONF_CODE_SALT,
    CONF_CONTINUE,
    CONF_FOLLOW,
    CONF_LIGHTS,
    CONF_LOCKED,
    CONF_ROTATE,
    CONF_SHUFFLE,
    CONF_SIDEBAR,
    CONF_SPEAKERS,
    CONF_STOP_MUSIC,
    CONF_SYNC,
    CONF_THEMES,
    CONF_UNLOCK_MINUTES,
    CONF_WISH_URL,
    DEFAULT_OPTIONS,
    DEFAULT_THEMES,
    DOMAIN,
    LOCK_ACTIONS,
    MA_DOMAIN,
    THEME_GROUPS,
    build_theme,
    hash_code,
    name_taken,
    new_salt,
)

_LISTS = (CONF_SPEAKERS, CONF_LIGHTS, CONF_FOLLOW)
_COLOR_KEYS = ("color1", "color2", "color3", "color4")

DEVICES = {
    vol.Optional(CONF_SPEAKERS): EntitySelector(
        EntitySelectorConfig(domain="media_player", integration=MA_DOMAIN, multiple=True)
    ),
    vol.Optional(CONF_LIGHTS): EntitySelector(EntitySelectorConfig(domain="light", multiple=True)),
    vol.Optional(CONF_FOLLOW): EntitySelector(EntitySelectorConfig(domain=["input_boolean", "switch"], multiple=True)),
}

SETTINGS = {
    **DEVICES,
    vol.Required(CONF_SHUFFLE): BooleanSelector(),
    vol.Required(CONF_SYNC): BooleanSelector(),
    vol.Required(CONF_CONTINUE): BooleanSelector(),
    vol.Required(CONF_STOP_MUSIC): BooleanSelector(),
    vol.Required(CONF_BRIGHTNESS): NumberSelector(
        NumberSelectorConfig(min=1, max=100, step=1, unit_of_measurement="%", mode=NumberSelectorMode.SLIDER)
    ),
    vol.Required(CONF_ROTATE): NumberSelector(
        NumberSelectorConfig(min=0, max=300, step=1, unit_of_measurement="s", mode=NumberSelectorMode.BOX)
    ),
    vol.Required(CONF_SIDEBAR): BooleanSelector(),
    vol.Optional(CONF_WISH_URL): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
}

LOCK = {
    vol.Optional("new_code"): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
    vol.Required("remove_code"): BooleanSelector(),
    vol.Optional(CONF_LOCKED): SelectSelector(
        SelectSelectorConfig(
            options=list(LOCK_ACTIONS), multiple=True, mode=SelectSelectorMode.LIST, translation_key="locked"
        )
    ),
    vol.Required(CONF_UNLOCK_MINUTES): NumberSelector(
        NumberSelectorConfig(min=1, max=120, step=1, unit_of_measurement="min", mode=NumberSelectorMode.BOX)
    ),
}

THEME = {
    vol.Required("name"): TextSelector(),
    vol.Optional("icon"): TextSelector(),
    vol.Optional("playlist"): TextSelector(),
    vol.Required("color1"): ColorRGBSelector(),
    vol.Optional("color2"): ColorRGBSelector(),
    vol.Optional("color3"): ColorRGBSelector(),
    vol.Optional("color4"): ColorRGBSelector(),
    vol.Required("rotate"): BooleanSelector(),
    vol.Required("group"): SelectSelector(
        SelectSelectorConfig(options=list(THEME_GROUPS), mode=SelectSelectorMode.LIST, translation_key="group")
    ),
    vol.Optional("brightness"): NumberSelector(
        NumberSelectorConfig(min=1, max=100, step=1, unit_of_measurement="%", mode=NumberSelectorMode.BOX)
    ),
}


def _with_lists(user_input: dict[str, Any]) -> dict[str, Any]:
    """An emptied multi-select is left out of the input: make it an empty list."""
    return {**{key: [] for key in _LISTS}, **user_input}


class FesttilstandConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up Festtilstand: pick speakers, lights and switches to follow."""

    VERSION = 1
    MINOR_VERSION = 2

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            options = {**DEFAULT_OPTIONS, **_with_lists(user_input), CONF_THEMES: copy.deepcopy(DEFAULT_THEMES)}
            return self.async_create_entry(title="Festtilstand", data={}, options=options)
        return self.async_show_form(step_id="user", data_schema=vol.Schema(DEVICES))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> FesttilstandOptionsFlow:
        return FesttilstandOptionsFlow()


class FesttilstandOptionsFlow(OptionsFlow):
    """Change the settings and add, change or delete themes."""

    def __init__(self) -> None:
        self._theme_id: str | None = None

    @property
    def _options(self) -> dict[str, Any]:
        return {**DEFAULT_OPTIONS, **self.config_entry.options}

    @property
    def _themes(self) -> list[dict[str, Any]]:
        return list(self.config_entry.options.get(CONF_THEMES, []))

    def _theme_choices(self) -> list[SelectOptionDict]:
        return [SelectOptionDict(value=t["id"], label=f"{t.get('icon', '')} {t['name']}".strip()) for t in self._themes]

    def _save(self, **changes: Any) -> ConfigFlowResult:
        return self.async_create_entry(data={**self.config_entry.options, **changes})

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        steps = ["settings", "lock", "add_theme"]
        if self._themes:
            steps += ["edit_theme", "delete_theme"]
        return self.async_show_menu(step_id="init", menu_options=steps)

    async def async_step_lock(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The admin code. It is saved as a salted hash, so it cannot be shown again."""
        if user_input is not None:
            changes: dict[str, Any] = {
                CONF_LOCKED: user_input.get(CONF_LOCKED, []),
                CONF_UNLOCK_MINUTES: int(user_input[CONF_UNLOCK_MINUTES]),
            }
            code = (user_input.get("new_code") or "").strip()
            if user_input["remove_code"]:
                changes.update({CONF_CODE_HASH: None, CONF_CODE_SALT: None})
            elif code:
                salt = new_salt()
                digest = await self.hass.async_add_executor_job(hash_code, code, salt)
                changes.update({CONF_CODE_HASH: digest, CONF_CODE_SALT: salt})
            return self._save(**changes)
        suggested = {
            "remove_code": False,
            CONF_LOCKED: self._options[CONF_LOCKED],
            CONF_UNLOCK_MINUTES: self._options[CONF_UNLOCK_MINUTES],
        }
        return self.async_show_form(
            step_id="lock",
            data_schema=self.add_suggested_values_to_schema(vol.Schema(LOCK), suggested),
            description_placeholders={"state": "🔒" if self.config_entry.options.get(CONF_CODE_HASH) else "🔓"},
        )

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            # An emptied text field is left out of the input.
            return self._save(**{CONF_WISH_URL: "", **_with_lists(user_input)})
        schema = self.add_suggested_values_to_schema(vol.Schema(SETTINGS), self._options)
        return self.async_show_form(step_id="settings", data_schema=schema)

    async def async_step_add_theme(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        self._theme_id = None
        return await self.async_step_theme()

    async def async_step_edit_theme(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._theme_id = user_input["theme"]
            return await self.async_step_theme()
        schema = vol.Schema(
            {
                vol.Required("theme"): SelectSelector(
                    SelectSelectorConfig(options=self._theme_choices(), mode=SelectSelectorMode.LIST)
                )
            }
        )
        return self.async_show_form(step_id="edit_theme", data_schema=schema)

    async def async_step_theme(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        themes = self._themes
        old = next((t for t in themes if t["id"] == self._theme_id), None)
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input["name"].strip():
                errors["name"] = "name_missing"
            elif name_taken(themes, user_input["name"], except_id=self._theme_id):
                errors["name"] = "name_taken"
            else:
                theme = build_theme(
                    themes,
                    name=user_input["name"],
                    theme_id=old["id"] if old else None,
                    icon=user_input.get("icon"),
                    playlist=user_input.get("playlist"),
                    colors=[user_input[key] for key in _COLOR_KEYS if user_input.get(key)],
                    rotate=user_input["rotate"],
                    group=user_input["group"],
                    brightness=user_input.get("brightness"),
                )
                if old:
                    themes = [theme if t["id"] == old["id"] else t for t in themes]
                else:
                    themes.append(theme)
                return self._save(**{CONF_THEMES: themes})
            suggested = user_input
        elif old:
            suggested = {
                "name": old["name"],
                "icon": old.get("icon", ""),
                "playlist": old.get("playlist", ""),
                "rotate": old.get("rotate", True),
                "group": old.get("group") or THEME_GROUPS[0],
                **({"brightness": old["brightness"]} if old.get("brightness") else {}),
                **dict(zip(_COLOR_KEYS, old.get("colors", []), strict=False)),
            }
        else:
            suggested = {
                "icon": "🎉",
                "rotate": True,
                "group": THEME_GROUPS[0],
                "color1": [255, 0, 128],
                "color2": [0, 200, 255],
            }
        schema = self.add_suggested_values_to_schema(vol.Schema(THEME), suggested)
        return self.async_show_form(step_id="theme", data_schema=schema, errors=errors)

    async def async_step_delete_theme(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            gone = set(user_input.get("themes", []))
            return self._save(**{CONF_THEMES: [t for t in self._themes if t["id"] not in gone]})
        schema = vol.Schema(
            {
                vol.Optional("themes"): SelectSelector(
                    SelectSelectorConfig(options=self._theme_choices(), multiple=True, mode=SelectSelectorMode.LIST)
                )
            }
        )
        return self.async_show_form(step_id="delete_theme", data_schema=schema)
