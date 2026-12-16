"""Constants for MediaPilot."""
from homeassistant.const import Platform

DOMAIN = "media_pilot"
PLATFORMS = [Platform.SENSOR]
CONF_REFRESH_INTERVAL = "refresh_interval"
CONF_MEDIA_PLAYERS = "media_players"
DEFAULT_REFRESH_INTERVAL = 300
MIN_REFRESH_INTERVAL = 60
MAX_REFRESH_INTERVAL = 3600
MUSIC_ASSISTANT_DOMAIN = "music_assistant"
MUSIC_ASSISTANT_CONFIG_DOMAIN = "music_assistant"
SERVICE_PLAY_SOURCE = "play_source"
SERVICE_STOP = "stop"
SERVICE_NEXT = "next"
SERVICE_PREVIOUS = "previous"
SERVICE_REFRESH = "refresh"
SERVICE_SET_PREFERENCES = "set_preferences"
ATTR_SOURCE_ID = "source_id"
ATTR_ENTITY_ID = "entity_id"
ATTR_ORDER = "order"
ATTR_PINNED = "pinned"
ATTR_HIDDEN = "hidden"
