"""MediaPilot shared source catalog sensor."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_MEDIA_PLAYERS, DOMAIN
from .coordinator import MediaPilotCoordinator


async def async_setup_entry(hass, entry: ConfigEntry, async_add_entities) -> None:
    coordinator: MediaPilotCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MediaPilotCatalogSensor(coordinator, entry)])


class MediaPilotCatalogSensor(CoordinatorEntity[MediaPilotCoordinator], SensorEntity):
    """Expose the shared catalog and the players assigned to MediaPilot."""

    _attr_has_entity_name = True
    _attr_name = "Source catalog"
    _attr_icon = "mdi:playlist-music"

    def __init__(self, coordinator: MediaPilotCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_catalog"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="MediaPilot",
            manufacturer="MediaPilot",
            model="Shared source catalog",
            configuration_url="https://github.com/TomaszWojakowski/MediaPilot",
        )

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data.get("sources", [])) if self.coordinator.data else 0

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        configured = self._entry.options.get(CONF_MEDIA_PLAYERS)
        if configured is None:
            configured = list(self.hass.states.async_entity_ids("media_player"))
        players = [
            entity_id for entity_id in configured
            if self.hass.states.get(entity_id) is not None
        ]
        return {
            "sources": data.get("sources", []),
            "preferences": data.get("preferences", {}),
            "players": players,
        }
