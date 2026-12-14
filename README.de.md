<!-- header:begin (generated from project metadata) -->
<p align="center">
  <img src="images/logo.png" alt="Dashboard Sound Logo" width="180">
</p>
<h1 align="center">Dashboard Sound</h1>

<p align="center">
  <em>Spielt Audiodateien ab, wenn ein Lovelace-Dashboard geöffnet wird.</em>
</p>

---

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&amp;repository=hass-lovelace_dashboard_sound-integration&amp;category=integration"><img src="https://img.shields.io/static/v1?label=HACS&amp;message=Integration%20hinzuf%C3%BCgen&amp;color=41BDF5&amp;logo=homeassistantcommunitystore&amp;logoColor=white&amp;style=for-the-badge" alt="HACS" height="28"></a>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/actions/workflows/compat.yml"><img src="https://img.shields.io/static/v1?label=home%20assistant&amp;message=%E2%89%A5%202024.4.0&amp;color=1877A5&amp;style=for-the-badge" alt="home assistant" height="28"></a>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/releases"><img src="https://img.shields.io/static/v1?label=version&amp;message=2026.12.14&amp;color=1877A5&amp;style=for-the-badge" alt="version" height="28"></a><br>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/issues"><img src="https://img.shields.io/github/issues/seb5594/hass-lovelace_dashboard_sound-integration?label=issues&amp;style=flat" alt="issues" height="20"></a>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/seb5594/hass-lovelace_dashboard_sound-integration/ci.yml?branch=main&amp;label=checks&amp;style=flat" alt="checks" height="20"></a>
  <a href="https://github.com/seb5594/hass-lovelace_dashboard_sound-integration#license"><img src="https://img.shields.io/github/license/seb5594/hass-lovelace_dashboard_sound-integration?label=license&amp;style=flat" alt="license" height="20"></a><br>
  <a href="https://paypal.me/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=PayPal&amp;color=0070BA&amp;logo=paypal&amp;logoColor=white&amp;style=for-the-badge" alt="PayPal" height="40"></a>
  <a href="https://buymeacoffee.com/seb5594"><img src="https://img.shields.io/static/v1?label=Support&amp;message=Buy%20Me%20a%20Coffee&amp;color=FFDD00&amp;logo=buy-me-a-coffee&amp;logoColor=black&amp;style=for-the-badge" alt="Buy Me a Coffee" height="40"></a>
</p>
<!-- header:end -->

[🇬🇧 English](README.md) · **🇩🇪 Deutsch**

Eine Custom Home Assistant Integration, die Audiodateien abspielt, wenn ein Lovelace-Dashboard geöffnet wird. Perfekt für Willkommensjingles, Benachrichtigungstöne, Ambient-Audio – oder um Verwandte mit ihrem meistgehassten Ohrwurm in Dauerschleife in den Wahnsinn zu treiben.

## Features

- 🔊 **Automatische Wiedergabe** – Audio startet, sobald ein konfiguriertes Dashboard geöffnet wird
- 🔁 **Dauerschleife** – jeder Sound kann endlos wiederholt werden (ja, wirklich endlos)
- 🎚️ **Lautstärkeregelung** – pro Zuordnung von 0 bis 100 %
- ⚡ **Kein Polling** – ereignisgesteuerte Navigation innerhalb der SPA
- 🛡️ **Autoplay-Handling** – automatischer Retry beim ersten Tippen, wenn der Browser blockiert
- 🔧 **UI-Konfiguration** – Zuordnungen über den Standard-Optionsfluss verwalten
- 🌐 **WebSocket-API** – für Automationen und Fortgeschrittene
- 🇬🇧🇩🇪 **Mehrsprachig** – Englisch und Deutsch
- 📱 **Überall einsetzbar** – Desktop-Browser, Companion App, Fully Kiosk

## Architektur

Die Integration folgt einer strikten Vier-Schichten-Architektur:

```
┌──────────────────────────────────────────────┐
│  Schicht 1 – Präsentation (Frontend)        │
│  Browser-seitige Audiowiedergabe & Navigation│
│  dashboard-sound.js                          │
├──────────────────────────────────────────────┤
│  Schicht 2 – API (Kommunikation)            │
│  WebSocket-Kommandos für Konfigurationsaus-  │
│  tausch · websocket_api.py                   │
├──────────────────────────────────────────────┤
│  Schicht 3 – Domäne (Geschäftslogik)        │
│  Sound-Registry mit CRUD & Validierung       │
│  sound_registry.py                           │
├──────────────────────────────────────────────┤
│  Schicht 4 – Infrastruktur (Plattform)      │
│  HA-Integration, Persistenz, Serving         │
│  __init__.py, config_flow.py, store.py       │
└──────────────────────────────────────────────┘
```

Jede Schicht hängt nur von der direkt darunter liegenden ab.

## Installation

### HACS (empfohlen)

1. HACS in Home Assistant öffnen.
2. Auf **+ Repositories durchsuchen und herunterladen** klicken.
3. Nach **Dashboard Sound** suchen und installieren.
4. Home Assistant neu starten.

[![Zu HACS hinzufügen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=seb5594&repository=hass-lovelace_dashboard_sound-integration&category=integration)

### Manuell

1. Das [neueste Release](https://github.com/seb5594/hass-lovelace_dashboard_sound-integration/releases) herunterladen.
2. `dashboard_sound/` nach `config/custom_components/` entpacken.
3. Home Assistant neu starten.

## Einrichtung

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen**.
2. Nach **Dashboard Sound** suchen und hinzufügen.
3. Auf **Konfigurieren** klicken, um die erste Zuordnung anzulegen.

### Sound-Zuordnung erstellen

Jede Zuordnung besteht aus:

| Feld | Beispiel | Beschreibung |
|---|---|---|
| **Dashboard-Pfad** | `/lovelace/0` | URL-Pfad des Ziel-Dashboards |
| **Sound-URL** | `/local/sounds/jingle.mp3` | URL der Audiodatei |
| **Lautstärke** | `80` | Wiedergabelautstärke (0 – 100 %) |
| **Dauerschleife** | `true` | Endlos wiederholen |

## Audiodateien vorbereiten

Audiodateien gehören in den `www`-Ordner von Home Assistant:

```
config/
└── www/
    └── sounds/
        └── jingle.mp3
```

Dateien in `config/www/` sind unter `/local/` erreichbar, also wird `config/www/sounds/jingle.mp3` zu `/local/sounds/jingle.mp3`.

### Audio mit ffmpeg zuschneiden

Um 15 Sekunden ab Minute 1:30 auszuschneiden:

```bash
ffmpeg -i ganzer-song.mp3 -ss 00:01:30 -t 00:00:15 -acodec copy ausschnitt.mp3
```

## Autoplay-Richtlinie des Browsers

Moderne Browser blockieren Audiowiedergabe, bis der Nutzer mit der Seite interagiert hat:

| Szenario | Verhalten |
|---|---|
| Navigation innerhalb von HA (Seitenleiste) | Sofortige Wiedergabe |
| Frischer Seitenaufruf (F5 / Lesezeichen) | Wartet auf ersten Klick oder Tipp |
| Companion App (Android / iOS) | Spielt in der Regel sofort |
| Fully Kiosk Browser | *Audio/Video Autoplay* in den Einstellungen aktivieren |

## WebSocket-API

Fortgeschrittene Nutzer können Zuordnungen programmatisch verwalten:

```json
// Alle aktiven Zuordnungen abrufen
{"type": "dashboard_sound/config"}

// Zuordnung erstellen
{"type": "dashboard_sound/add", "dashboard_path": "/lovelace/0", "sound_url": "/local/jingle.mp3", "volume": 80, "loop": true}

// Zuordnung ändern
{"type": "dashboard_sound/update", "mapping_id": "abc123", "volume": 50}

// Zuordnung löschen
{"type": "dashboard_sound/delete", "mapping_id": "abc123"}
```

## Kompatibilität

| Komponente | Voraussetzung |
|---|---|
| Home Assistant | ≥ 2024.4.0 |
| HACS | ≥ 1.0.0 |
| Browser | Jeder moderne Browser mit ES2015+-Unterstützung |

<!-- support:begin (generated, shared text) -->
## Danke sagen

Alle meine Projekte entstehen in meiner Freizeit, einfach aus Freude am Tüfteln. Trotzdem stecken viele Stunden und Herzblut drin, und einige Smart-Home-Geräte, die ich kaufe, landen hier, weil ich sie cloudfrei und smart-home-tauglich machen will. Jede Art von Unterstützung bedeutet mir viel.

Wenn dir meine Arbeit geholfen hat, spendier mir ein Heißgetränk für die nächste schlaflose Nacht.

[![PayPal](https://img.shields.io/static/v1?label=Support&message=PayPal&color=0070BA&logo=paypal&logoColor=white&style=for-the-badge)](https://paypal.me/seb5594) [![Buy Me a Coffee](https://img.shields.io/static/v1?label=Support&message=Buy%20Me%20a%20Coffee&color=FFDD00&logo=buy-me-a-coffee&logoColor=black&style=for-the-badge)](https://buymeacoffee.com/seb5594)
<!-- support:end -->

<!-- license:begin (generated from the license file) -->
## Lizenz

[![license](https://img.shields.io/static/v1?label=Lizenz&message=MIT&color=5B6770&style=flat)](LICENSE)

Veröffentlicht unter der [MIT-Lizenz](LICENSE).
<!-- license:end -->
