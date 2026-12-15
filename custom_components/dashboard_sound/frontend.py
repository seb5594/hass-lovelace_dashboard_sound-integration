"""Layer 4 – Infrastructure: register the browser-side JavaScript module.

The module is served as a static file and injected into every Home Assistant
page via *add_extra_js_url*.  It runs silently in the background and only
activates when the user navigates to a configured dashboard.
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.core import HomeAssistant

from .const import FRONTEND_URL

_LOGGER = logging.getLogger(__name__)

_JS_FILE = Path(__file__).parent / "frontend" / "dashboard-sound.js"
_JS_PATH = str(_JS_FILE)

try:
    _JS_HASH = hashlib.sha256(_JS_FILE.read_bytes()).hexdigest()[:8]
except OSError:
    _JS_HASH = "0"


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve the JS file and register it as an extra frontend module."""

    # hass.http is None during unit tests (no HTTP server running).
    # Skip static-path registration in that case; the WebSocket API and
    # domain logic are still testable without a running server.
    if hass.http is not None:
        # Register the static path so the browser can fetch the script.
        # async_register_static_paths (HA ≥ 2024.7) is preferred; fall back
        # to the synchronous variant for HA 2024.4 – 2024.6.
        try:
            from homeassistant.components.http import StaticPathConfig

            await hass.http.async_register_static_paths(
                [StaticPathConfig(FRONTEND_URL, _JS_PATH, False)]
            )
        except (ImportError, AttributeError):
            hass.http.register_static_path(FRONTEND_URL, _JS_PATH, False)

        _LOGGER.debug("Frontend module registered at %s", FRONTEND_URL)
    else:
        _LOGGER.debug("HTTP server unavailable; skipping static path registration")

    # Tell the frontend to load the script on every page.
    # add_extra_js_url requires the frontend component's data key.  In the
    # test harness the frontend component is usually not loaded, so the key
    # is missing – catch that gracefully.
    cache_busted_url = f"{FRONTEND_URL}?v={_JS_HASH}"
    try:
        add_extra_js_url(hass, cache_busted_url)
    except KeyError:
        _LOGGER.debug("Frontend component not loaded; skipping extra JS URL")
