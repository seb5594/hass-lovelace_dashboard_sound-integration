"""Layer 2 – API: WebSocket commands consumed by the frontend module.

The frontend JavaScript calls these commands to retrieve its configuration.
Management commands (add / update / delete) allow advanced users and
automations to modify mappings without the options flow.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DATA_REGISTRY, DOMAIN, MAX_VOLUME, MIN_VOLUME
from .sound_registry import SoundRegistry


def async_register(hass: HomeAssistant) -> None:
    """Register all WebSocket commands for this integration."""
    websocket_api.async_register_command(hass, handle_config)
    websocket_api.async_register_command(hass, handle_add)
    websocket_api.async_register_command(hass, handle_update)
    websocket_api.async_register_command(hass, handle_delete)


def _registry(hass: HomeAssistant) -> SoundRegistry:
    """Shortcut to the live registry instance."""
    return hass.data[DOMAIN][DATA_REGISTRY]


# -- read-only: the frontend calls this on every navigation ----------------


@websocket_api.websocket_command(
    {vol.Required("type"): "dashboard_sound/config"}
)
@callback
def handle_config(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return all enabled sound mappings to the browser."""
    registry = _registry(hass)
    connection.send_result(msg["id"], {"mappings": registry.get_enabled()})


# -- mutations: used by the options flow and power users -------------------


@websocket_api.websocket_command(
    {
        vol.Required("type"): "dashboard_sound/add",
        vol.Required("dashboard_path"): str,
        vol.Required("sound_url"): str,
        vol.Optional("volume", default=80): vol.All(
            int, vol.Range(min=MIN_VOLUME, max=MAX_VOLUME)
        ),
        vol.Optional("loop", default=False): bool,
    }
)
@websocket_api.async_response
async def handle_add(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Create a new dashboard-to-sound mapping."""
    registry = _registry(hass)
    result = await registry.async_add(
        dashboard_path=msg["dashboard_path"],
        sound_url=msg["sound_url"],
        volume=msg.get("volume", 80),
        loop=msg.get("loop", False),
    )
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "dashboard_sound/update",
        vol.Required("mapping_id"): str,
        vol.Optional("dashboard_path"): str,
        vol.Optional("sound_url"): str,
        vol.Optional("volume"): vol.All(
            int, vol.Range(min=MIN_VOLUME, max=MAX_VOLUME)
        ),
        vol.Optional("loop"): bool,
        vol.Optional("enabled"): bool,
    }
)
@websocket_api.async_response
async def handle_update(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Modify an existing mapping (partial updates allowed)."""
    registry = _registry(hass)
    changes = {
        k: v
        for k, v in msg.items()
        if k in ("dashboard_path", "sound_url", "volume", "loop", "enabled")
    }
    result = await registry.async_update(msg["mapping_id"], **changes)
    if result is None:
        connection.send_error(msg["id"], "not_found", "Mapping does not exist")
    else:
        connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "dashboard_sound/delete",
        vol.Required("mapping_id"): str,
    }
)
@websocket_api.async_response
async def handle_delete(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Remove a mapping."""
    registry = _registry(hass)
    removed = await registry.async_remove(msg["mapping_id"])
    connection.send_result(msg["id"], {"success": removed})
