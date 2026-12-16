"""MediaPilot integration."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import (
    CoreState,
    EVENT_HOMEASSISTANT_STARTED,
    HomeAssistant,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN, PLATFORMS
from .coordinator import MediaPilotCoordinator
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = "/media_pilot/media-pilot-card.js"
CARD_VERSION = "0.1.0-beta.4"


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up MediaPilot services and automatically register its Lovelace card."""
    async_setup_services(hass)

    card_path = Path(__file__).parent / "www" / "media-pilot-card.js"
    if not card_path.is_file():
        _LOGGER.error("MediaPilot Lovelace card file is missing: %s", card_path)
        return True

    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(card_path), cache_headers=True)]
        )
    except RuntimeError:
        # The path may already have been registered during a reload.
        _LOGGER.debug("MediaPilot card path is already registered: %s", CARD_URL)

    async def _register_card(_event: Any = None) -> None:
        """Register or update the card in Lovelace storage mode."""
        lovelace = hass.data.get("lovelace")
        if lovelace is None:
            _LOGGER.warning("Lovelace is not available; MediaPilot card was not registered")
            return

        if lovelace.mode != "storage":
            _LOGGER.info(
                "Lovelace is in YAML mode; add %s as a module resource in the YAML configuration",
                CARD_URL,
            )
            return

        resources = lovelace.resources

        async def _wait_for_resources(_now: Any = None) -> None:
            """Wait until Lovelace has loaded its resource collection."""
            if not resources.loaded:
                async_call_later(hass, 1, _wait_for_resources)
                return

            versioned_url = f"{CARD_URL}?v={CARD_VERSION}"
            existing = next(
                (
                    resource
                    for resource in resources.async_items()
                    if resource["url"].split("?", 1)[0] == CARD_URL
                ),
                None,
            )

            if existing is None:
                await resources.async_create_item(
                    {"res_type": "module", "url": versioned_url}
                )
                _LOGGER.info("Registered MediaPilot Lovelace card resource")
            elif existing["url"] != versioned_url:
                await resources.async_update_item(
                    existing["id"],
                    {"res_type": "module", "url": versioned_url},
                )
                _LOGGER.info("Updated MediaPilot Lovelace card resource to %s", CARD_VERSION)

        await _wait_for_resources()

    if hass.state == CoreState.running:
        await _register_card()
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _register_card)

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a MediaPilot config entry."""
    coordinator = MediaPilotCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            hass.data.pop(DOMAIN)
        raise
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the integration after options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a MediaPilot config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False

    hass.data[DOMAIN].pop(entry.entry_id, None)
    if not hass.data[DOMAIN]:
        hass.data.pop(DOMAIN)
    return True
