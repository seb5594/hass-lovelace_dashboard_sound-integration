"""Layer 4 – Infrastructure: UI-driven configuration.

* **ConfigFlow** – one-click setup that creates the single config entry.
* **OptionsFlow** – add, edit and remove dashboard ↔ sound mappings via
  the integration's *Configure* button in *Settings → Integrations*.

Dashboards are discovered from the Lovelace component.  Audio files are
selected through an interactive folder browser that navigates the
``/config/www/`` directory tree one level at a time.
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
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import DATA_REGISTRY, DEFAULT_LOOP, DEFAULT_VOLUME, DOMAIN, MAX_VOLUME, MIN_VOLUME
from .sound_registry import SoundRegistry

_AUDIO_SUFFIXES = frozenset({".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".webm"})

_CUSTOM_URL = "__custom_url__"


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


def _scan_directory_sync(
    www_root: str, relative_dir: str
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Scan a single directory level for subfolders and audio files.

    Folder values use a trailing ``/`` so the caller can distinguish them
    from file selections without internal prefixes.
    """
    root = Path(www_root)
    target = root / relative_dir if relative_dir else root

    folders: list[dict[str, str]] = []
    files: list[dict[str, str]] = []

    if not target.is_dir():
        return folders, files

    try:
        entries = sorted(target.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return folders, files

    for entry in entries:
        if entry.name.startswith("."):
            continue
        if entry.is_dir():
            folders.append({
                "value": f"{entry.name}/",
                "label": f"\U0001f4c1 {entry.name}",
            })
        elif entry.is_file():
            rel = entry.relative_to(root)
            icon = "\U0001f3b5" if entry.suffix.lower() in _AUDIO_SUFFIXES else "\U0001f4c4"
            files.append({
                "value": f"/local/{rel}",
                "label": f"{icon} {entry.name}",
            })

    return folders, files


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
    """Multi-step flow: menu → add / edit / remove mappings.

    Sound file selection uses an interactive folder browser that lets the
    user navigate through ``/config/www/`` one directory at a time.
    """

    def __init__(self, config_entry: ConfigEntry) -> None:
        super().__init__()
        self._entry = config_entry
        self._edit_mapping_id: str | None = None
        self._browse_current_dir: str = ""
        self._browse_origin: str = "add"
        self._pending_data: dict[str, Any] = {}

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
        """Collect dashboard path, volume and loop – then open file browser."""
        errors: dict[str, str] = {}

        if user_input is not None:
            path = user_input.get("dashboard_path", "").strip()

            if not path:
                errors["dashboard_path"] = "path_required"

            if not errors:
                self._pending_data = {
                    "dashboard_path": path,
                    "volume": user_input.get("volume", DEFAULT_VOLUME),
                    "loop": user_input.get("loop", DEFAULT_LOOP),
                }
                self._browse_origin = "add"
                self._browse_current_dir = ""
                return await self.async_step_browse_sound()

        dashboard_opts = _discover_dashboards(self.hass)

        schema = vol.Schema(
            {
                vol.Required("dashboard_path"): _build_dashboard_selector(
                    dashboard_opts
                ),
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
        schema = vol.Schema({vol.Required("mapping_id"): vol.In(options)})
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

            if not path:
                errors["dashboard_path"] = "path_required"

            if not errors:
                self._pending_data = {
                    "dashboard_path": path,
                    "volume": user_input.get("volume", current["volume"]),
                    "loop": user_input.get("loop", current["loop"]),
                }
                self._browse_origin = "edit"
                current_url = current.get("sound_url", "")
                self._browse_current_dir = ""
                if current_url.startswith("/local/"):
                    rel_path = current_url[len("/local/"):]
                    parent = str(Path(rel_path).parent)
                    if parent != ".":
                        self._browse_current_dir = parent
                return await self.async_step_browse_sound()

        dashboard_opts = _discover_dashboards(self.hass)

        schema = vol.Schema(
            {
                vol.Required(
                    "dashboard_path", default=current["dashboard_path"]
                ): _build_dashboard_selector(dashboard_opts),
                vol.Optional("volume", default=current["volume"]): _VOLUME_SELECTOR,
                vol.Optional("loop", default=current["loop"]): BooleanSelector(),
            }
        )
        return self.async_show_form(
            step_id="edit_mapping_detail",
            data_schema=schema,
            errors=errors,
        )

    # -- step: interactive file browser --------------------------------------

    async def async_step_browse_sound(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Navigate the www directory tree and select an audio file."""
        errors: dict[str, str] = {}

        if user_input is not None:
            selected = user_input.get("selected_path", "").strip()

            if selected == "..":
                parent = str(Path(self._browse_current_dir).parent)
                self._browse_current_dir = "" if parent == "." else parent
                return await self.async_step_browse_sound()

            if selected.endswith("/") and not selected.startswith("/"):
                folder_name = selected.rstrip("/")
                self._browse_current_dir = (
                    f"{self._browse_current_dir}/{folder_name}"
                    if self._browse_current_dir
                    else folder_name
                )
                return await self.async_step_browse_sound()

            if selected == _CUSTOM_URL:
                return await self.async_step_enter_custom_url()

            if selected:
                self._pending_data["sound_url"] = selected
                return await self._async_save_mapping()

            errors["selected_path"] = "url_required"

        www_path = self.hass.config.path("www")
        folders, files = await self.hass.async_add_executor_job(
            _scan_directory_sync, www_path, self._browse_current_dir
        )

        options: list[dict[str, str]] = []

        if self._browse_current_dir:
            options.append({"value": "..", "label": "⬆ .."})

        options.extend(folders)
        options.extend(files)
        options.append({"value": _CUSTOM_URL, "label": "✏ URL eingeben ..."})

        selector = SelectSelector(
            SelectSelectorConfig(
                options=options,
                custom_value=False,
                mode=SelectSelectorMode.DROPDOWN,
            )
        )

        display_path = (
            f"/config/www/{self._browse_current_dir}"
            if self._browse_current_dir
            else "/config/www"
        )

        schema = vol.Schema({vol.Required("selected_path"): selector})
        return self.async_show_form(
            step_id="browse_sound",
            data_schema=schema,
            errors=errors,
            description_placeholders={"current_path": display_path},
        )

    # -- step: manual URL entry ----------------------------------------------

    async def async_step_enter_custom_url(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Accept a manually typed sound URL or path."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = user_input.get("sound_url", "").strip()
            if not url:
                errors["sound_url"] = "url_required"
            else:
                self._pending_data["sound_url"] = url
                return await self._async_save_mapping()

        schema = vol.Schema(
            {
                vol.Required("sound_url"): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.URL)
                ),
            }
        )
        return self.async_show_form(
            step_id="enter_custom_url",
            data_schema=schema,
            errors=errors,
        )

    # -- persistence helper --------------------------------------------------

    async def _async_save_mapping(self) -> ConfigFlowResult:
        """Persist the pending mapping data to the registry."""
        data = self._pending_data

        if self._browse_origin == "edit" and self._edit_mapping_id:
            await self._registry.async_update(
                self._edit_mapping_id,
                dashboard_path=data["dashboard_path"],
                sound_url=data["sound_url"],
                volume=int(data.get("volume", DEFAULT_VOLUME)),
                loop=data.get("loop", DEFAULT_LOOP),
            )
        else:
            await self._registry.async_add(
                dashboard_path=data["dashboard_path"],
                sound_url=data["sound_url"],
                volume=int(data.get("volume", DEFAULT_VOLUME)),
                loop=data.get("loop", DEFAULT_LOOP),
            )

        return self.async_create_entry(data={})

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
        schema = vol.Schema({vol.Required("mapping_id"): vol.In(options)})
        return self.async_show_form(
            step_id="remove_mapping",
            data_schema=schema,
        )
