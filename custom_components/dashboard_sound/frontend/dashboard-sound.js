/**
 * Dashboard Sound – Layer 1: Presentation (Frontend Module)
 *
 * Loaded on every Home Assistant page via add_extra_js_url.
 * Retrieves the mapping configuration from the backend through WebSocket,
 * observes in-app navigation events, and plays audio when a configured
 * dashboard is visited.
 *
 * Internal architecture (mirrors the backend layers):
 *   AudioEngine          – playback, autoplay-policy handling, volume, loop
 *   NavigationObserver   – detects dashboard changes inside the HA SPA
 *   ConfigBridge         – communicates with the Python backend via WS
 *   DashboardSoundController – orchestrates the three above
 */

const _TAG = "[Dashboard Sound]";

/* -----------------------------------------------------------------------
 *  AudioEngine – manages a single <audio> element
 * -------------------------------------------------------------------- */

class AudioEngine {
  constructor() {
    /** @type {HTMLAudioElement | null} */
    this._audio = null;
    this._pendingInteraction = false;
    this._baseUrl = "";
  }

  /** @param {string} baseUrl – HA base URL (may be empty) */
  setBaseUrl(baseUrl) {
    this._baseUrl = (baseUrl || "").replace(/\/+$/, "");
    console.debug(_TAG, "Base URL set to:", this._baseUrl || "(empty)");
  }

  /**
   * Resolve a sound URL against the HA base path.  Absolute URLs (http(s))
   * are kept as-is; root-relative paths like ``/local/…`` get the HA base
   * URL prepended so they work behind reverse proxies and ingress.
   *
   * @param {string} url
   * @returns {string}
   */
  _resolveUrl(url) {
    if (!url) return url;
    if (/^https?:\/\//i.test(url)) return url;
    if (url.startsWith("/")) {
      return this._baseUrl ? this._baseUrl + url : url;
    }
    return url;
  }

  /**
   * Start playback.  If the browser blocks autoplay the engine queues a
   * retry on the very first user interaction (click / tap / key).
   *
   * @param {string} url   – absolute or root-relative audio URL
   * @param {number} volume – 0 – 100
   * @param {boolean} loop
   */
  play(url, volume, loop) {
    this.stop();

    const resolved = this._resolveUrl(url);
    console.info(_TAG, "Playing:", resolved, "| volume:", volume, "| loop:", loop);

    this._audio = new Audio(resolved);
    this._audio.volume = Math.max(0, Math.min(1, volume / 100));
    this._audio.loop = loop;
    this._audio.preload = "auto";

    this._audio.oncanplaythrough = () => {
      console.debug(_TAG, "Audio loaded and ready:", resolved);
    };

    this._audio.onerror = () => {
      const code = this._audio && this._audio.error
        ? this._audio.error.code
        : "unknown";
      console.error(_TAG, "Failed to load audio:", resolved, "| error code:", code);
    };

    const promise = this._audio.play();
    if (promise) {
      promise
        .then(() => {
          console.info(_TAG, "Playback started successfully");
        })
        .catch((err) => {
          console.warn(_TAG, "Autoplay blocked:", err.message, "– deferring until interaction");
          this._deferUntilInteraction(url, volume, loop);
        });
    }
  }

  /** Stop and release the current sound. */
  stop() {
    if (this._audio) {
      this._audio.pause();
      this._audio.removeAttribute("src");
      this._audio.load();
      this._audio = null;
    }
    this._removeInteractionListeners();
  }

  /** @returns {boolean} */
  get isPlaying() {
    return this._audio !== null && !this._audio.paused;
  }

  /* -- private --------------------------------------------------------- */

  /**
   * Browsers block autoplay until the user has interacted with the page.
   * Register one-shot listeners so the sound starts on the first tap.
   */
  _deferUntilInteraction(url, volume, loop) {
    if (this._pendingInteraction) return;
    this._pendingInteraction = true;

    const handler = () => {
      this._pendingInteraction = false;
      this._removeInteractionListeners();
      console.info(_TAG, "User interaction detected – retrying playback");
      this.play(url, volume, loop);
    };

    for (const evt of ["click", "touchstart", "pointerdown", "keydown"]) {
      window.addEventListener(evt, handler, { once: true, capture: true });
    }

    this._interactionHandler = handler;
  }

  _removeInteractionListeners() {
    if (!this._interactionHandler) return;
    for (const evt of ["click", "touchstart", "pointerdown", "keydown"]) {
      window.removeEventListener(evt, this._interactionHandler, { capture: true });
    }
    this._interactionHandler = null;
    this._pendingInteraction = false;
  }
}

/* -----------------------------------------------------------------------
 *  NavigationObserver – watches HA's SPA navigation
 * -------------------------------------------------------------------- */

class NavigationObserver {
  /**
   * @param {(path: string) => void} onChange
   */
  constructor(onChange) {
    this._onChange = onChange;
    this._currentPath = location.pathname;

    // HA fires 'location-changed' on in-app navigation.
    this._onLocationChanged = () => {
      const path = location.pathname;
      if (path !== this._currentPath) {
        this._currentPath = path;
        console.debug(_TAG, "Navigation detected (location-changed):", path);
        this._onChange(path);
      }
    };

    window.addEventListener("location-changed", this._onLocationChanged);

    // Also handle popstate (browser back / forward).
    this._onPopState = () => {
      const path = location.pathname;
      if (path !== this._currentPath) {
        this._currentPath = path;
        console.debug(_TAG, "Navigation detected (popstate):", path);
        this._onChange(path);
      }
    };
    window.addEventListener("popstate", this._onPopState);
  }

  /** Returns the current dashboard path. */
  get currentPath() {
    return this._currentPath;
  }

  destroy() {
    window.removeEventListener("location-changed", this._onLocationChanged);
    window.removeEventListener("popstate", this._onPopState);
  }
}

/* -----------------------------------------------------------------------
 *  ConfigBridge – fetches mappings from the Python backend
 * -------------------------------------------------------------------- */

class ConfigBridge {
  constructor() {
    /** @type {Array<Object>} */
    this.mappings = [];
    this._connection = null;
    this.hassUrl = "";
  }

  /**
   * Wait for the HA frontend to boot, grab its WebSocket connection,
   * and load the mapping configuration.
   *
   * @returns {Promise<void>}
   */
  async init() {
    const hass = await this._getHass();
    this._connection = hass.connection;

    this.hassUrl = hass.hassUrl
      || (hass.connection && hass.connection.options && hass.connection.options.hassUrl)
      || window.location.origin
      || "";

    console.debug(_TAG, "Resolved HA URL:", this.hassUrl);
    await this.refresh();
  }

  /** Reload the mapping list from the backend. */
  async refresh() {
    if (!this._connection) {
      console.warn(_TAG, "No WebSocket connection – cannot fetch config");
      return;
    }
    try {
      const result = await this._connection.sendMessagePromise({
        type: "dashboard_sound/config",
      });
      this.mappings = result.mappings || [];
      console.debug(_TAG, "Loaded", this.mappings.length, "mapping(s):", JSON.stringify(this.mappings));
    } catch (err) {
      console.error(_TAG, "Failed to fetch config:", err);
      this.mappings = [];
    }
  }

  /**
   * Find the mapping whose path matches the current browser location.
   * A mapping matches when the location starts with its configured path.
   *
   * @param {string} path
   * @returns {Object | undefined}
   */
  findMapping(path) {
    const normalized = path.replace(/\/+$/, "") || "/";
    return this.mappings.find((m) => {
      const target = (m.dashboard_path || "").replace(/\/+$/, "") || "/";
      return normalized === target || normalized.startsWith(target + "/");
    });
  }

  /* -- private --------------------------------------------------------- */

  /** @returns {Promise<Object>} */
  _getHass() {
    return new Promise((resolve) => {
      const check = () => {
        const el = document.querySelector("home-assistant");
        if (el && el.hass && el.hass.connection) {
          resolve(el.hass);
          return true;
        }
        return false;
      };
      if (check()) return;

      const observer = new MutationObserver(() => {
        if (check()) observer.disconnect();
      });
      observer.observe(document.documentElement, {
        childList: true,
        subtree: true,
      });

      setTimeout(() => {
        observer.disconnect();
        const el = document.querySelector("home-assistant");
        if (el && el.hass) resolve(el.hass);
      }, 30000);
    });
  }
}

/* -----------------------------------------------------------------------
 *  DashboardSoundController – ties everything together
 * -------------------------------------------------------------------- */

class DashboardSoundController {
  constructor() {
    this._audio = new AudioEngine();
    this._config = new ConfigBridge();
    this._nav = null;
    this._activeMapping = null;
  }

  async start() {
    console.info(_TAG, "Initializing...");
    await this._config.init();
    this._audio.setBaseUrl(this._config.hassUrl);

    this._nav = new NavigationObserver((path) => this._onNavigate(path));

    // Evaluate the path the user landed on.
    console.debug(_TAG, "Initial path:", this._nav.currentPath);
    this._onNavigate(this._nav.currentPath);
  }

  /* -- private --------------------------------------------------------- */

  async _onNavigate(path) {
    await this._config.refresh();

    const mapping = this._config.findMapping(path);

    if (!mapping) {
      console.debug(_TAG, "No mapping for path:", path);
      this._audio.stop();
      this._activeMapping = null;
      return;
    }

    if (
      this._activeMapping &&
      this._activeMapping.id === mapping.id &&
      this._audio.isPlaying
    ) {
      console.debug(_TAG, "Same mapping already playing – skipping");
      return;
    }

    console.info(
      _TAG,
      "Matched mapping:",
      mapping.dashboard_path,
      "→",
      mapping.sound_url
    );
    this._activeMapping = mapping;
    this._audio.play(mapping.sound_url, mapping.volume, mapping.loop);
  }
}

/* -----------------------------------------------------------------------
 *  Bootstrap
 * -------------------------------------------------------------------- */

console.info(_TAG, "Script loaded");

const controller = new DashboardSoundController();
controller.start().catch((err) => {
  console.error(_TAG, "Failed to start:", err);
});
