"""Layer 3 – Domain: sound-mapping management and validation rules.

The registry is the single source of truth for which dashboard plays which
sound.  It delegates persistence to the store (layer 4) and exposes a clean
interface that both the WebSocket API (layer 2) and the options flow consume.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from .const import DEFAULT_LOOP, DEFAULT_VOLUME, MAX_VOLUME, MIN_VOLUME
from .store import DashboardSoundStore

_LOGGER = logging.getLogger(__name__)


class SoundMapping:
    """Value object that represents a single dashboard ↔ sound binding."""

    __slots__ = ("id", "dashboard_path", "sound_url", "volume", "loop", "enabled")

    def __init__(
        self,
        *,
        mapping_id: str | None = None,
        dashboard_path: str,
        sound_url: str,
        volume: int = DEFAULT_VOLUME,
        loop: bool = DEFAULT_LOOP,
        enabled: bool = True,
    ) -> None:
        self.id: str = mapping_id or uuid.uuid4().hex[:12]
        self.dashboard_path = self._normalize_path(dashboard_path)
        self.sound_url = sound_url
        self.volume = max(MIN_VOLUME, min(MAX_VOLUME, volume))
        self.loop = loop
        self.enabled = enabled

    # -- serialisation --------------------------------------------------------

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-safe dictionary."""
        return {
            "id": self.id,
            "dashboard_path": self.dashboard_path,
            "sound_url": self.sound_url,
            "volume": self.volume,
            "loop": self.loop,
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SoundMapping:
        """Reconstruct a mapping from stored data."""
        return cls(
            mapping_id=data.get("id"),
            dashboard_path=data["dashboard_path"],
            sound_url=data["sound_url"],
            volume=data.get("volume", DEFAULT_VOLUME),
            loop=data.get("loop", DEFAULT_LOOP),
            enabled=data.get("enabled", True),
        )

    # -- helpers --------------------------------------------------------------

    @staticmethod
    def _normalize_path(path: str) -> str:
        """Strip trailing slashes so matching is consistent."""
        return path.rstrip("/") or "/"


class SoundRegistry:
    """CRUD manager for sound mappings (pure domain logic, no I/O)."""

    def __init__(self, store: DashboardSoundStore) -> None:
        self._store = store
        self._mappings: dict[str, SoundMapping] = {}

    # -- lifecycle ------------------------------------------------------------

    async def async_load(self) -> None:
        """Populate in-memory mappings from persistent storage."""
        await self._store.async_load()
        self._mappings = {}
        for raw in self._store.mappings:
            try:
                mapping = SoundMapping.from_dict(raw)
                self._mappings[mapping.id] = mapping
            except (KeyError, TypeError):
                _LOGGER.warning("Skipping malformed mapping: %s", raw)

    async def _persist(self) -> None:
        """Flush the in-memory state back to storage."""
        await self._store.async_save([m.as_dict() for m in self._mappings.values()])

    # -- queries --------------------------------------------------------------

    def get_all(self) -> list[dict[str, Any]]:
        """Return every mapping as a list of dicts (for the API layer)."""
        return [m.as_dict() for m in self._mappings.values()]

    def get_enabled(self) -> list[dict[str, Any]]:
        """Return only the active mappings (sent to the frontend)."""
        return [m.as_dict() for m in self._mappings.values() if m.enabled]

    def get(self, mapping_id: str) -> dict[str, Any] | None:
        """Look up a single mapping by its id."""
        mapping = self._mappings.get(mapping_id)
        return mapping.as_dict() if mapping else None

    # -- commands -------------------------------------------------------------

    async def async_add(
        self,
        dashboard_path: str,
        sound_url: str,
        volume: int = DEFAULT_VOLUME,
        loop: bool = DEFAULT_LOOP,
    ) -> dict[str, Any]:
        """Create a new mapping and persist it."""
        mapping = SoundMapping(
            dashboard_path=dashboard_path,
            sound_url=sound_url,
            volume=volume,
            loop=loop,
        )
        self._mappings[mapping.id] = mapping
        await self._persist()
        _LOGGER.info(
            "Added mapping %s: %s → %s", mapping.id, dashboard_path, sound_url
        )
        return mapping.as_dict()

    async def async_update(
        self, mapping_id: str, **changes: Any
    ) -> dict[str, Any] | None:
        """Modify an existing mapping.  Only the supplied keys are changed."""
        mapping = self._mappings.get(mapping_id)
        if mapping is None:
            return None

        allowed = {"dashboard_path", "sound_url", "volume", "loop", "enabled"}
        for key, value in changes.items():
            if key in allowed:
                setattr(mapping, key, value)

        # Re-clamp volume just in case
        mapping.volume = max(MIN_VOLUME, min(MAX_VOLUME, mapping.volume))
        mapping.dashboard_path = SoundMapping._normalize_path(mapping.dashboard_path)

        await self._persist()
        _LOGGER.info("Updated mapping %s", mapping_id)
        return mapping.as_dict()

    async def async_remove(self, mapping_id: str) -> bool:
        """Delete a mapping.  Returns *True* when something was removed."""
        if mapping_id not in self._mappings:
            return False
        del self._mappings[mapping_id]
        await self._persist()
        _LOGGER.info("Removed mapping %s", mapping_id)
        return True

    async def async_clear(self) -> None:
        """Remove all mappings (used on integration removal)."""
        self._mappings.clear()
        await self._store.async_remove()
