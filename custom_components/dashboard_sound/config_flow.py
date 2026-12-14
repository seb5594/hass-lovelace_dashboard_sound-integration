"""Layer 4 – Infrastructure: UI-driven configuration.

* **ConfigFlow** – one-click setup that creates the single config entry.
* **OptionsFlow** – add, edit and remove dashboard ↔ sound mappings via
  the integration's *Configure* button in *Settings → Integrations*.

Both dashboard and sound selectors are dynamic: dashboards are discovered
from the Lovelace component, and audio files are scanned from ``/config/www/``.
Each selector allows free-text input for paths not found automatically.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import DATA_REGISTRY, DEFAULT_LOOP, DEFAULT_VOLUME, DOMAIN, MAX_VOLUME, MIN_VOLUME
from .sound_registry import SoundRegistry

_AUDIO_SUFFIXES = frozenset({".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".webm"})


# ---------------------------------------------------------------------------
#  Dynamic selector helpers
# ---------------------------------------------------------------------------


def _discover_dashboards(hass: HomeAssistant) -> list[dict[str, str]]:
    """Build a list of available Lovelace dashboards for the selector."""
    result: list[dict[str, str]] = []
    try:
        lovelace = hass.data.get("lovelace")
        if lovelace is None:
            return result

        dashboards = (
            getattr(lovelace, "dashboards", None)
            or (lovelace.get("dashboards") if isinstance(lovelace, dict) else None)
            or {}
        )

        for url_path, dash in dashboards.items():
            title = getattr(dash, "title", None)
            if not title:
                cfg = getattr(dash, "config", None)
                if isinstance(cfg, dict):
                    title = cfg.get("title")

            display = title or url_path or "Default"
            path = f"/{url_path}" if url_path else "/lovelace"
            result.append({"value": path, "label": f"{display} ({path})"})
    except Exception:  # noqa: BLE001
        pass

    return sorted(result, key=lambda o: o["label"])


def _discover_sound_files_sync(www_path: str) -> list[dict[str, str]]:
    """Scan the www directory for audio files (runs in executor)."""
    www = Path(www_path)
    result: list[dict[str, str]] = []

    if not www.is_dir():
        return result

    for item in www.rglob("*"):
        if item.is_file() and item.suffix.lower() in _AUDIO_SUFFIXES:
            rel = item.relative_to(www)
            result.append({"value": f"/local/{rel}", "label": str(rel)})

    return sorted(result, key=lambda o: o["label"])


def _build_dashboard_selector(
    options: list[dict[str, str]],
) -> SelectSelector:
    """Create a dropdown selector for dashboards (with custom value fallback)."""
    return SelectSelector(
        SelectSelectorConfig(
            options=options,
            custom_value=True,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _build_sound_selector(
    options: list[dict[str, str]],
) -> SelectSelector:
    """Create a dropdown selector for audio files (with custom value fallback)."""
    return SelectSelector(
        SelectSelectorConfig(
            options=options,
            custom_value=True,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


# ---------------------------------------------------------------------------
#  Config flow – initial setup
# ---------------------------------------------------------------------------


class DashboardSoundConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create the single Dashboard Sound config entry."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show a confirmation form; create the entry on submit."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(title="Dashboard Sound", data={})

        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Link to the options flow for mapping management."""
        return DashboardSoundOptionsFlow(config_entry)


# ---------------------------------------------------------------------------
#  Options flow – manage mappings
# ---------------------------------------------------------------------------

_VOLUME_SELECTOR = NumberSelector(
    NumberSelectorConfig(
        min=MIN_VOLUME,
        max=MAX_VOLUME,
        step=5,
        unit_of_measurement="%",
        mode=NumberSelectorMode.SLIDER,
    )
)


class DashboardSoundOptionsFlow(OptionsFlow):
    """Multi-step flow: menu → add / edit / remove mappings."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        super().__init__()
        self._entry = config_entry
        self._edit_mapping_id: str | None = None

    @property
    def _registry(self) -> SoundRegistry:
        return self.hass.data[DOMAIN][DATA_REGISTRY]

    # -- step 1: main menu ---------------------------------------------------

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show a menu with available actions."""
        menu_options = ["add_mapping"]
        if self._registry.get_all():
            menu_options.extend(["edit_mapping", "remove_mapping"])
        return self.async_show_menu(step_id="init", menu_options=menu_options)

    # -- step 2a: add a new mapping ------------------------------------------

    async def async_step_add_mapping(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Collect dashboard path, sound URL, volume and loop preference."""
        errors: dict[str, str] = {}

        if user_input is not None:
            path = user_input.get("dashboard_path", "").strip()
            url = user_input.get("sound_url", "").strip()

            if not path:
                errors["dashboard_path"] = "path_required"
            if not url:
                errors["sound_url"] = "url_required"

            if not errors:
                await self._registry.async_add(
                    dashboard_path=path,
                    sound_url=url,
                    volume=int(user_input.get("volume", DEFAULT_VOLUME)),
                    loop=user_input.get("loop", DEFAULT_LOOP),
                )
                return self.async_create_entry(data={})

        dashboard_opts = _discover_dashboards(self.hass)
        sound_opts = await self.hass.async_add_executor_job(
            _discover_sound_files_sync, self.hass.config.path("www")
        )

        schema = vol.Schema(
            {
                vol.Required("dashboard_path"): _build_dashboard_selector(dashboard_opts),
                vol.Required("sound_url"): _build_sound_selector(sound_opts),
                vol.Optional("volume", default=DEFAULT_VOLUME): _VOLUME_SELECTOR,
                vol.Optional("loop", default=DEFAULT_LOOP): BooleanSelector(),
            }
        )
        return self.async_show_form(
            step_id="add_mapping",
            data_schema=schema,
            errors=errors,
        )

    # -- step 2b: edit an existing mapping (select) --------------------------

    async def async_step_edit_mapping(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick a mapping to edit."""
        mappings = self._registry.get_all()

        if user_input is not None:
            self._edit_mapping_id = user_input["mapping_id"]
            return await self.async_step_edit_mapping_detail()

        options = {
            m["id"]: f"{m['dashboard_path']}  →  {m['sound_url']}"
            for m in mappings
        }
        schema = vol.Schema(
            {vol.Required("mapping_id"): vol.In(options)}
        )
        return self.async_show_form(
            step_id="edit_mapping",
            data_schema=schema,
        )

    # -- step 2b-detail: edit mapping fields ---------------------------------

    async def async_step_edit_mapping_detail(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the editable fields of the selected mapping."""
        errors: dict[str, str] = {}
        current = self._registry.get(self._edit_mapping_id)  # type: ignore[arg-type]

        if current is None:
            return self.async_abort(reason="mapping_not_found")

        if user_input is not None:
            path = user_input.get("dashboard_path", "").strip()
            url = user_input.get("sound_url", "").strip()

            if not path:
                errors["dashboard_path"] = "path_required"
            if not url:
                errors["sound_url"] = "url_required"

            if not errors:
                await self._registry.async_update(
                    self._edit_mapping_id,  # type: ignore[arg-type]
                    dashboard_path=path,
                    sound_url=url,
                    volume=int(user_input.get("volume", current["volume"])),
                    loop=user_input.get("loop", current["loop"]),
                )
                return self.async_create_entry(data={})

        dashboard_opts = _discover_dashboards(self.hass)
        sound_opts = await self.hass.async_add_executor_job(
            _discover_sound_files_sync, self.hass.config.path("www")
        )

        schema = vol.Schema(
            {
                vol.Required("dashboard_path", default=current["dashboard_path"]): _build_dashboard_selector(dashboard_opts),
                vol.Required("sound_url", default=current["sound_url"]): _build_sound_selector(sound_opts),
                vol.Optional("volume", default=current["volume"]): _VOLUME_SELECTOR,
                vol.Optional("loop", default=current["loop"]): BooleanSelector(),
            }
        )
        return self.async_show_form(
            step_id="edit_mapping_detail",
            data_schema=schema,
            errors=errors,
        )

    # -- step 2c: remove an existing mapping ---------------------------------

    async def async_step_remove_mapping(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick a mapping to delete."""
        mappings = self._registry.get_all()

        if user_input is not None:
            await self._registry.async_remove(user_input["mapping_id"])
            return self.async_create_entry(data={})

        options = {
            m["id"]: f"{m['dashboard_path']}  →  {m['sound_url']}"
            for m in mappings
        }
        schema = vol.Schema(
            {vol.Required("mapping_id"): vol.In(options)}
        )
        return self.async_show_form(
            step_id="remove_mapping",
            data_schema=schema,
        )
