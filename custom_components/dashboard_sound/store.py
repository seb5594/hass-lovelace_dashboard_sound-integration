"""Layer 4 – Infrastructure: persistent storage for sound mappings.

Uses Home Assistant's built-in JSON store so that mappings survive restarts
without depending on config-entry options (which are limited to flat dicts).
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import STORAGE_KEY, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)


class DashboardSoundStore:
    """Read and write the dashboard-to-sound mapping list."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(
            hass,
            STORAGE_VERSION,
            STORAGE_KEY,
        )
        self._data: dict[str, Any] = {"mappings": []}

    # -- public read access ---------------------------------------------------

    @property
    def mappings(self) -> list[dict[str, Any]]:
        """Return the current list of sound mappings."""
        return list(self._data.get("mappings", []))

    # -- lifecycle ------------------------------------------------------------

    async def async_load(self) -> None:
        """Load persisted data (or start with an empty mapping list)."""
        stored: dict[str, Any] | None = await self._store.async_load()
        if stored and isinstance(stored.get("mappings"), list):
            self._data = stored
        else:
            self._data = {"mappings": []}
        _LOGGER.debug("Loaded %d mapping(s) from store", len(self._data["mappings"]))

    async def async_save(self, mappings: list[dict[str, Any]]) -> None:
        """Persist the full mapping list to disk."""
        self._data["mappings"] = mappings
        await self._store.async_save(self._data)
        _LOGGER.debug("Saved %d mapping(s) to store", len(mappings))

    async def async_remove(self) -> None:
        """Delete the store file (called on integration removal)."""
        await self._store.async_remove()
        self._data = {"mappings": []}
