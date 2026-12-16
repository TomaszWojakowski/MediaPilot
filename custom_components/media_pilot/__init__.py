"""MediaPilot integration."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.components import lovelace
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, PLATFORMS
from .coordinator import MediaPilotCoordinator
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = "/media_pilot/media-pilot-card.js"
CARD_RESOURCE_URL = f"{CARD_URL}?v=0.1.0-beta.4"


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up MediaPilot services, its static card file, and Lovelace resource."""
    async_setup_services(hass)

    card_path = Path(__file__).parent / "www" / "media-pilot-card.js"
    if not card_path.is_file():
        _LOGGER.error("MediaPilot Lovelace card file is missing: %s", card_path)
        return True

    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(card_path), cache_headers=True)]
    )

    lovelace_data = hass.data.get(lovelace.LOVELACE_DATA)
    if lovelace_data is None:
        _LOGGER.warning(
            "Lovelace is not available; MediaPilot card resource was not registered"
        )
        return True

    resources = lovelace_data.resources
    if not isinstance(resources, lovelace.resources.ResourceStorageCollection):
        _LOGGER.info(
            "Lovelace resources use YAML mode; add %s manually as a module resource",
            CARD_URL,
        )
        return True

    if resources.store.key != "lovelace_resources" or resources.store.version != 1:
        _LOGGER.warning(
            "Unsupported Lovelace resource storage; MediaPilot card was not registered"
        )
        return True

    # async_get_info loads the collection when necessary and marks it as loaded.
    await resources.async_get_info()

    for resource in resources.async_items():
        if resource["url"].split("?", 1)[0] == CARD_URL:
            if resource["url"] != CARD_RESOURCE_URL:
                await resources.async_update_item(
                    resource["id"], {"url": CARD_RESOURCE_URL}
                )
                _LOGGER.info("Updated MediaPilot Lovelace card resource")
            break
    else:
        await resources.async_create_item(
            {"res_type": "module", "url": CARD_RESOURCE_URL}
        )
        _LOGGER.info("Registered MediaPilot Lovelace card resource")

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
