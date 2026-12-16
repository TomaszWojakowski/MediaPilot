"""MediaPilot shared source catalog sensor."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MediaPilotCoordinator


async def async_setup_entry(hass, entry: ConfigEntry, async_add_entities) -> None:
    coordinator: MediaPilotCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MediaPilotCatalogSensor(coordinator, entry)])


class MediaPilotCatalogSensor(CoordinatorEntity[MediaPilotCoordinator], SensorEntity):
    """Expose the single shared catalog; playback state belongs to HA players."""

    _attr_has_entity_name = True
    _attr_name = "Source catalog"
    _attr_icon = "mdi:playlist-music"

    def __init__(self, coordinator: MediaPilotCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_catalog"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "shared_catalog")},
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
        return {
            "sources": data.get("sources", []),
            "preferences": data.get("preferences", {}),
        }
