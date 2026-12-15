# Changelog

## Unreleased

## 2026.12.15.2

- 🔧 Fix browser caching old JS — cache-busting hash appended to script URL.
- 📱 Improved mobile autoplay handling (added `click` and `touchstart` listeners).
- 🔍 Debug logging added — open browser console to see `[Dashboard Sound]` messages.
- 🌐 Fallback to `window.location.origin` when `hass.hassUrl` is unavailable.

## 2026.12.15.1

- 🔊 Fix audio not playing after adding/editing mappings (config was cached).
- 🔄 Frontend now reloads mapping configuration on every navigation event.
- 🎯 Removed session-based playback tracking that blocked replay on revisit.
- 📝 Manual URL input now accepts `/local/` paths (not just full URLs).
- 🛡️ Path separator handling hardened for cross-platform consistency.

## 2026.12.15

- 🔧 Fix file browser showing internal prefixes (`__dir__/`) instead of clean names.
- 📂 Folder values now display as readable names (e.g. `alexa_tts/`).
- ✏️ Separate "Enter URL manually" step for custom sound URLs.
- 🚫 Removed `custom_value` from browse dropdown to prevent raw value display.

## 2026.12.14.3

- 🔧 Fix `/local/` paths not resolving behind reverse proxies and ingress.
- 🌐 Audio URLs are now resolved against the HA base URL automatically.

## 2026.12.14.2

- 📂 Interactive file browser — navigate folders inside `/config/www/` step by step.
- 📄 All file types are now shown in the browser (audio files highlighted).
- ⬆️ Parent folder navigation with back button.
- 🔗 Custom URL input remains available as fallback.

## 2026.12.14.1

- ✏️ Edit existing sound mappings via the options flow.
- 📋 Dynamic dashboard selector — available dashboards are discovered automatically.
- 🎵 Dynamic sound file selector — audio files from `/config/www/` are listed automatically.
- 🔄 Both selectors support custom free-text input as fallback.

## 2026.12.14

- ✨ Initial release.
- 🏗️ Four-layer architecture: Presentation → API → Domain → Infrastructure.
- 🔊 Play audio files automatically when a Lovelace dashboard is opened.
- 🔁 Per-mapping loop mode for continuous playback.
- 🎚️ Per-mapping volume control (0 – 100 %).
- ⚙️ Options flow for adding and removing dashboard ↔ sound mappings.
- 🔌 WebSocket API for advanced users and automations.
- 🌐 Full English and German translations.
- 📱 Handles browser autoplay policy (deferred playback on first interaction).
- 🏠 Compatible with Home Assistant 2024.4+.
