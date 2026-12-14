"""Dashboard Sound – play audio files when a Lovelace dashboard is opened.

Architecture
~~~~~~~~~~~~
The integration follows a strict four-layer design:

    ┌──────────────────────────────────────────┐
    │  Layer 1 – Presentation (Frontend)       │
    │  frontend/dashboard-sound.js             │
    ├──────────────────────────────────────────┤
    │  Layer 2 – API (Communication)           │
    │  websocket_api.py                        │
    ├──────────────────────────────────────────┤
    │  Layer 3 – Domain (Business Logic)       │
    │  sound_registry.py                       │
    ├──────────────────────────────────────────┤
    │  Layer 4 – Infrastructure (Platform)     │
    │  __init__, config_flow, store, frontend  │
    └──────────────────────────────────────────┘

Each layer only depends on the one directly below it.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DATA_REGISTRY, DOMAIN
from .frontend import async_register_frontend
from .sound_registry import SoundRegistry
from .store import DashboardSoundStore
from .websocket_api import async_register as async_register_ws

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Dashboard Sound from a config entry."""

    # Layer 4: persistence
    store = DashboardSoundStore(hass)

    # Layer 3: domain logic
    registry = SoundRegistry(store)
    await registry.async_load()

    hass.data.setdefault(DOMAIN, {})[DATA_REGISTRY] = registry

    # Layer 2: expose the WebSocket API so the frontend can read its config
    async_register_ws(hass)

    # Layer 1: inject the browser-side script into every page
    await async_register_frontend(hass)

    _LOGGER.info("Dashboard Sound is ready (%d mapping(s))", len(registry.get_all()))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    # The extra JS URL cannot be removed at runtime (HA limitation); the
    # script will silently deactivate itself when it fails to fetch its
    # config via WebSocket.
    hass.data.pop(DOMAIN, None)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clean up stored data when the integration is removed entirely."""
    store = DashboardSoundStore(hass)
    await store.async_remove()
