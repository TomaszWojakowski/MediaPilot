"""MediaPilot per-player source catalog sensors."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_MEDIA_PLAYERS, DOMAIN
from .coordinator import MediaPilotCoordinator


async def async_setup_entry(hass, entry: ConfigEntry, async_add_entities) -> None:
    """Create one catalog sensor for every configured media player."""
    coordinator: MediaPilotCoordinator = hass.data[DOMAIN][entry.entry_id]
    configured = entry.options.get(CONF_MEDIA_PLAYERS, [])
    if not isinstance(configured, list):
        configured = []

    entities = []
    for entity_id in configured:
        player = hass.states.get(entity_id)
        player_name = (
            player.name if player and player.name
            else entity_id.removeprefix("media_player.").replace("_", " ").title()
        )
        entities.append(
            MediaPilotPlayerCatalogSensor(
                coordinator, entry, entity_id, player_name
            )
        )
    async_add_entities(entities)


class MediaPilotPlayerCatalogSensor(CoordinatorEntity[MediaPilotCoordinator], SensorEntity):
    """Expose the shared catalog, associated with one configured player."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:playlist-music"

    def __init__(
        self, coordinator: MediaPilotCoordinator, entry: ConfigEntry,
        player_entity_id: str, player_name: str,
    ) -> None:
        super().__init__(coordinator)
        self._player_entity_id = player_entity_id
        self._attr_name = player_name
        self._attr_unique_id = f"{entry.entry_id}_{player_entity_id}"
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
        return {
            "media_player": self._player_entity_id,
            "sources": data.get("sources", []),
            "preferences": data.get("preferences", {}),
            "current_source_id": self.coordinator.current_sources.get(self._player_entity_id),
        }
