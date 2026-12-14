"""Constants for Dashboard Sound."""

DOMAIN = "dashboard_sound"

# Storage
STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1

# Data keys used in hass.data[DOMAIN]
DATA_REGISTRY = "registry"

# Frontend
FRONTEND_SCRIPT = "dashboard-sound.js"
FRONTEND_URL = f"/{DOMAIN}/frontend/{FRONTEND_SCRIPT}"

# Mapping defaults
DEFAULT_VOLUME = 80
DEFAULT_LOOP = False
MIN_VOLUME = 0
MAX_VOLUME = 100
