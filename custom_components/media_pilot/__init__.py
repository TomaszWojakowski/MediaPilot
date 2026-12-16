"""MediaPilot integration."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import selector

from .const import (
    ATTR_HIDDEN,
    ATTR_ORDER,
    ATTR_PINNED,
    ATTR_SOURCE_ID,
    CONF_PLAYER,
    CONF_REFRESH_INTERVAL,
    DEFAULT_REFRESH_INTERVAL,
    DOMAIN,
    PLATFORMS,
    SERVICE_NEXT,
    SERVICE_PLAY_SOURCE,
    SERVICE_PREVIOUS,
    SERVICE_REFRESH,
    SERVICE_SET_PREFERENCES,
    SERVICE_STOP,
)
from .coordinator import MediaPilotCoordinator

_LOGGER = logging.getLogger(__name__)

SERVICE_SCHEMAS = {
    SERVICE_PLAY_SOURCE: vol.Schema({vol.Required(ATTR_SOURCE_ID): cv.string}),
    SERVICE_STOP: vol.Schema({}),
    SERVICE_NEXT: vol.Schema({}),
    SERVICE_PREVIOUS: vol.Schema({}),
    SERVICE_REFRESH: vol.Schema({}),
    SERVICE_SET_PREFERENCES: vol.Schema({
        vol.Optional(ATTR_ORDER): [cv.string],
        vol.Optional(ATTR_PINNED): [cv.string],
        vol.Optional(ATTR_HIDDEN): [cv.string],
    }),
}


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up the static card route."""
    card_path = Path(__file__).parent / "www" / "media-pilot-card.js"
    if card_path.is_file():
        try:
            hass.http.register_static_path(
                "/media_pilot/media-pilot-card.js", str(card_path), cache_headers=True
            )
        except (AttributeError, RuntimeError):
            _LOGGER.debug("Could not register MediaPilot card static path")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a MediaPilot config entry."""
    coordinator = MediaPilotCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def play_source(call: ServiceCall) -> None:
        await coordinator.async_play_source(call.data[ATTR_SOURCE_ID])

    async def stop(call: ServiceCall) -> None:
        await coordinator.async_stop()

    async def next_source(call: ServiceCall) -> None:
        await coordinator.async_step_source(1)

    async def previous_source(call: ServiceCall) -> None:
        await coordinator.async_step_source(-1)

    async def refresh(call: ServiceCall) -> None:
        await coordinator.async_request_refresh()

    async def set_preferences(call: ServiceCall) -> None:
        await coordinator.async_set_preferences(
            order=call.data.get(ATTR_ORDER),
            pinned=call.data.get(ATTR_PINNED),
            hidden=call.data.get(ATTR_HIDDEN),
        )

    handlers = {
        SERVICE_PLAY_SOURCE: play_source,
        SERVICE_STOP: stop,
        SERVICE_NEXT: next_source,
        SERVICE_PREVIOUS: previous_source,
        SERVICE_REFRESH: refresh,
        SERVICE_SET_PREFERENCES: set_preferences,
    }
    for service, handler in handlers.items():
        hass.services.async_register(DOMAIN, service, handler, schema=SERVICE_SCHEMAS[service])

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        for service in SERVICE_SCHEMAS:
            if hass.services.has_service(DOMAIN, service):
                hass.services.async_remove(DOMAIN, service)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after options change."""
    await hass.config_entries.async_reload(entry.entry_id)
