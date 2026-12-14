<!-- header:begin (generated from project metadata) -->
<h1 align="center">
  <img src="https://raw.githubusercontent.com/seb5594/hass-lovelace_dashboard_sound-integration/main/custom_components/dashboard_sound/icon@2x.png" alt="Dashboard Sound" width="160" height="160">
  <br>
  Dashboard Sound
</h1>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&amp;repository=hass-lovelace_dashboard_sound-integration&amp;category=integration"><img src="https://img.shields.io/static/v1?label=HACS%20%C2%B7%20Marketplace&amp;message=Add%20integration&amp;color=41BDF5&amp;logo=homeassistantcommunitystore&amp;logoColor=white&amp;style=for-the-badge" alt="HACS · Marketplace" height="28"></a>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/actions/workflows/compat.yml"><img src="https://img.shields.io/static/v1?label=home%20assistant&amp;message=%E2%89%A5%202024.4.0&amp;color=1877A5&amp;style=for-the-badge" alt="home assistant" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/releases/tag/2026.12.14.3"><img src="https://img.shields.io/static/v1?label=integration%20version&amp;message=2026.12.14.3&amp;color=1877A5&amp;style=for-the-badge" alt="integration version" height="28"></a>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/releases"><img src="https://img.shields.io/github/downloads/seb5594/hass-lovelace_dashboard_sound-integration/2026.12.14.3/total?label=downloads&amp;color=1877A5&amp;style=for-the-badge" alt="downloads" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-lovelace_dashboard_sound-integration/ci.yml?branch=main&amp;label=checks&amp;style=flat" alt="checks" height="20"></a>
  <img src="https://img.shields.io/static/v1?label=tests&amp;message=9%20passed&amp;color=2F855A&amp;style=flat" alt="tests" height="20">
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-lovelace_dashboard_sound-integration?label=issues&amp;style=flat" alt="issues" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="PayPal" height="24"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg" alt="Buy me a beer" height="24"></a><br>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-lovelace_dashboard_sound-integration?label=license&amp;style=flat" alt="license" height="20"></a>
</p>
<!-- header:end -->

**🇬🇧 English** · [🇩🇪 Deutsch](README.de.md)

A custom Home Assistant integration that plays audio files when you navigate to a Lovelace dashboard. Perfect for welcome jingles, notification sounds, ambient audio – or for trolling your relatives with their most hated earworm on a loop.

## Features

- 🔊 **Automatic playback** – audio starts as soon as a configured dashboard is opened
- 🔁 **Loop mode** – set any sound to repeat endlessly (yes, endlessly)
- 🎚️ **Volume control** – per-mapping volume from 0 to 100 %
- ⚡ **Zero polling** – event-driven SPA navigation detection
- 🛡️ **Autoplay handling** – gracefully retries on first user interaction when the browser blocks autoplay
- 🔧 **UI configuration** – add and remove mappings through the standard options flow
- 🌐 **WebSocket API** – for automations and power users
- 🇬🇧🇩🇪 **Multilingual** – English and German translations included
- 📱 **Works everywhere** – desktop browsers, Companion App, Fully Kiosk

## Architecture

The integration follows a strict four-layer design:

```
┌──────────────────────────────────────────────┐
│  Layer 1 – Presentation (Frontend)           │
│  Browser-side audio playback & navigation    │
│  dashboard-sound.js                          │
├──────────────────────────────────────────────┤
│  Layer 2 – API (Communication)               │
│  WebSocket commands for config exchange      │
│  websocket_api.py                            │
├──────────────────────────────────────────────┤
│  Layer 3 – Domain (Business Logic)           │
│  Sound registry with CRUD & validation       │
│  sound_registry.py                           │
├──────────────────────────────────────────────┤
│  Layer 4 – Infrastructure (Platform)         │
│  HA integration, persistence, serving        │
│  __init__.py, config_flow.py, store.py       │
└──────────────────────────────────────────────┘
```

Each layer depends only on the one directly below it.

## Installation

### HACS (recommended)

1. Open HACS in Home Assistant.
2. Click **+ Explore & Download Repositories**.
3. Search for **Dashboard Sound** and install it.
4. Restart Home Assistant.

[![Add to HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&repository=hass-lovelace_dashboard_sound-integration&category=integration)

### Manual

1. Download the [latest release](https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/releases).
2. Extract `dashboard_sound/` into `config/custom_components/`.
3. Restart Home Assistant.

## Setup

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Dashboard Sound** and add it.
3. Click **Configure** on the new integration entry to add your first mapping.

### Adding a sound mapping

Each mapping consists of:

| Field | Example | Description |
|---|---|---|
| **Dashboard path** | `/lovelace/0` | The URL path of the target dashboard |
| **Sound URL** | `/local/sounds/jingle.mp3` | URL of the audio file |
| **Volume** | `80` | Playback volume (0 – 100 %) |
| **Loop** | `true` | Repeat endlessly |

## Preparing audio files

Place your audio files in the Home Assistant `www` folder:

```
config/
└── www/
    └── sounds/
        └── jingle.mp3
```

Files in `config/www/` are served at `/local/`, so `config/www/sounds/jingle.mp3` becomes `/local/sounds/jingle.mp3`.

### Trimming an audio file with ffmpeg

To extract 15 seconds starting at the 1:30 mark:

```bash
ffmpeg -i full-song.mp3 -ss 00:01:30 -t 00:00:15 -acodec copy trimmed.mp3
```

## Browser autoplay policy

Modern browsers block audio playback until the user has interacted with the page. This is how Dashboard Sound handles it:

| Scenario | Behaviour |
|---|---|
| Navigation within HA (sidebar click) | Plays immediately |
| Fresh page load (F5 / bookmark) | Deferred until first tap or click |
| Companion App (Android / iOS) | Usually plays immediately |
| Fully Kiosk Browser | Enable *Autoplay Audio* in Fully Kiosk settings |

## WebSocket API

Advanced users can manage mappings programmatically:

```json
// Get all active mappings
{"type": "dashboard_sound/config"}

// Add a mapping
{"type": "dashboard_sound/add", "dashboard_path": "/lovelace/0", "sound_url": "/local/jingle.mp3", "volume": 80, "loop": true}

// Update a mapping
{"type": "dashboard_sound/update", "mapping_id": "abc123", "volume": 50}

// Delete a mapping
{"type": "dashboard_sound/delete", "mapping_id": "abc123"}
```

## Compatibility

| Component | Requirement |
|---|---|
| Home Assistant | ≥ 2024.4.0 |
| HACS | ≥ 1.0.0 |
| Browser | Any modern browser with ES2015+ support |

<!-- support:begin (generated, shared text) -->
## Say thanks ☕

I spend a lot of my free time building these projects because I genuinely enjoy turning new Home Assistant ideas into something useful and sharing them with the community. Many of the smart home gadgets I buy end up here sooner or later – preferably local and cloud-free! As much as I enjoy it, there is still a lot of time and work behind each project.

If you like one of my projects or it makes your everyday life a little easier, a GitHub star ⭐, feedback or a hot drink for my next sleepless night would mean a lot to me. Every bit of support keeps me motivated to bring more ideas to life!

[![PayPal](https://img.shields.io/static/v1?label=Support&message=PayPal&color=0070BA&logo=paypal&logoColor=white&style=for-the-badge)](https://paypal.me/seb5594) [![Buy me a beer](https://raw.githubusercontent.com/seb5594/Home-Assistant-Apps/473dc258f963096745aac327df54950eb9b59066/.github/assets/support-beer.svg)](https://buymeacoffee.com/seb5594)
<!-- support:end -->

<!-- license:begin (generated from the license file) -->
## License

[![license](https://img.shields.io/static/v1?label=license&message=MIT&color=5B6770&style=flat)](LICENSE)

Published under the [MIT License](LICENSE).
<!-- license:end -->
