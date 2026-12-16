"""MediaPilot catalog sensor."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MediaPilotCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up the catalog sensor."""
    coordinator: MediaPilotCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MediaPilotCatalogSensor(coordinator, entry)])


class MediaPilotCatalogSensor(CoordinatorEntity[MediaPilotCoordinator], SensorEntity):
    """Expose the catalog and live player metadata as sensor attributes."""

    _attr_has_entity_name = True
    _attr_name = "Source catalog"
    _attr_icon = "mdi:playlist-music"

    def __init__(self, coordinator: MediaPilotCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_catalog"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="MediaPilot",
            manufacturer="MediaPilot",
            model="Media source manager",
            configuration_url="https://github.com/TomaszWojakowski/MediaPilot",
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to player state changes for responsive now-playing data."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                [self.coordinator.player_entity],
                self._handle_player_state_change,
            )
        )

    @callback
    def _handle_player_state_change(self, event: Event) -> None:
        """Refresh sensor attributes when the selected player changes."""
        self.async_write_ha_state()

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data.get("sources", [])) if self.coordinator.data else 0

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        player = self.coordinator.hass.states.get(self.coordinator.player_entity)
        attrs = player.attributes if player else {}
        return {
            "sources": data.get("sources", []),
            "preferences": data.get("preferences", {}),
            "player_entity": self.coordinator.player_entity,
            "playback": {
                "state": player.state if player else "unavailable",
                "title": attrs.get("media_title"),
                "artist": attrs.get("media_artist"),
                "album": attrs.get("media_album_name"),
                "image": attrs.get("entity_picture"),
                "content_id": attrs.get("media_content_id"),
            },
        }
