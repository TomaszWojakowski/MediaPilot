"""Coordinator and playback logic for MediaPilot."""
from __future__ import annotations

import hashlib
import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceNotFound
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_PLAYER, CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL, DOMAIN,
    MUSIC_ASSISTANT_CONFIG_DOMAIN, MUSIC_ASSISTANT_DOMAIN,
)

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1


class MediaPilotCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Maintain the provider catalog and user preferences."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.player_entity = entry.data[CONF_PLAYER]
        self.store = Store(hass, STORAGE_VERSION, f"{DOMAIN}_{entry.entry_id}")
        self.preferences: dict[str, list[str]] = {
            "order": [], "pinned": [], "hidden": []
        }
        self.sources: list[dict[str, Any]] = []
        self._preferences_loaded = False
        self._last_source_id: str | None = None
        interval = int(entry.options.get(CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL))
        super().__init__(
            hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=interval)
        )

    async def async_load_preferences(self) -> None:
        """Load persisted organization preferences and last known catalog."""
        if self._preferences_loaded:
            return
        stored = await self.store.async_load() or {}
        for key in ("order", "pinned", "hidden"):
            value = stored.get(key, [])
            self.preferences[key] = value if isinstance(value, list) else []
        cached_sources = stored.get("sources", [])
        if isinstance(cached_sources, list):
            self.sources = [
                source for source in cached_sources
                if isinstance(source, dict) and source.get("source_id")
            ]
        self._preferences_loaded = True

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch favorites from Music Assistant, falling back to the stored catalog."""
        await self.async_load_preferences()
        entries = self.hass.config_entries.async_entries(MUSIC_ASSISTANT_CONFIG_DOMAIN)
        if not entries:
            if self.sources:
                _LOGGER.warning("Music Assistant is unavailable; using the cached source catalog")
                return self._build_data()
            raise UpdateFailed(
                "Music Assistant integration (mass) is not configured in Home Assistant"
            )

        fetched: list[dict[str, Any]] = []
        try:
            for media_type in ("radio", "playlist"):
                response = await self.hass.services.async_call(
                    MUSIC_ASSISTANT_DOMAIN, "get_library",
                    {
                        "config_entry_id": entries[0].entry_id,
                        "media_type": media_type, "favorite": True,
                        "limit": 500, "order_by": "name",
                    },
                    blocking=True, return_response=True,
                )
                items = response.get("items", []) if isinstance(response, dict) else []
                for item in items:
                    source = self._normalize_source(item, media_type)
                    if source:
                        fetched.append(source)
        except (HomeAssistantError, ServiceNotFound, TypeError, ValueError) as err:
            if self.sources:
                _LOGGER.warning(
                    "Music Assistant refresh failed; retaining cached catalog: %s", err
                )
                return self._build_data()
            raise UpdateFailed(
                f"Could not retrieve Music Assistant favorites: {err}"
            ) from err

        # An empty result can mean that the user removed all favorites, so it is
        # accepted as a valid catalog. Provider errors are handled above.
        self.sources = fetched
        self._reconcile_preferences()
        await self._async_save_store()
        return self._build_data()

    async def _async_save_store(self) -> None:
        """Persist preferences and last successfully fetched catalog."""
        await self.store.async_save({
            **self.preferences,
            "sources": self.sources,
        })

    @staticmethod
    def _normalize_source(item: dict[str, Any], media_type: str) -> dict[str, Any] | None:
        """Convert a Music Assistant library item to the provider-neutral model."""
        uri = item.get("uri") or item.get("media_content_id")
        name = str(item.get("name") or "").strip()
        if not uri or not name:
            return None
        provider_id = str(uri)
        source_id = hashlib.sha256(
            f"music_assistant:{provider_id}".encode()
        ).hexdigest()[:16]
        image = item.get("image") or item.get("image_url")
        if isinstance(image, list):
            image = image[0] if image else None
        if isinstance(image, dict):
            image = image.get("path") or image.get("url")
        if not isinstance(image, str):
            image = None
        return {
            "source_id": source_id, "provider": "music_assistant",
            "provider_id": provider_id, "media_type": media_type,
            "name": name, "image": image,
        }

    def _reconcile_preferences(self) -> None:
        valid = {source["source_id"] for source in self.sources}
        previous = [item for item in self.preferences["order"] if item in valid]
        additions = [
            source["source_id"] for source in self.sources
            if source["source_id"] not in previous
        ]
        self.preferences["order"] = previous + additions
        for key in ("pinned", "hidden"):
            self.preferences[key] = [
                item for item in self.preferences[key] if item in valid
            ]

    def _build_data(self) -> dict[str, Any]:
        """Build the public coordinator data."""
        by_id = {source["source_id"]: source for source in self.sources}
        ordered = [by_id[item] for item in self.preferences["order"] if item in by_id]
        ordered_ids = set(self.preferences["order"])
        ordered.extend(
            source for source in self.sources if source["source_id"] not in ordered_ids
        )
        pinned = set(self.preferences["pinned"])
        ordered.sort(key=lambda source: source["source_id"] not in pinned)
        return {
            "sources": ordered,
            "preferences": {key: list(value) for key, value in self.preferences.items()},
            "player_entity": self.player_entity,
        }

    async def async_set_preferences(
        self, *, order: list[str] | None = None,
        pinned: list[str] | None = None, hidden: list[str] | None = None,
    ) -> None:
        """Persist card organization preferences."""
        source_ids = [source["source_id"] for source in self.sources]
        valid = set(source_ids)
        if order is not None:
            selected = list(dict.fromkeys(x for x in order if x in valid))
            self.preferences["order"] = selected + [x for x in source_ids if x not in selected]
        if pinned is not None:
            self.preferences["pinned"] = list(dict.fromkeys(x for x in pinned if x in valid))
        if hidden is not None:
            self.preferences["hidden"] = list(dict.fromkeys(x for x in hidden if x in valid))
        await self._async_save_store()
        self.async_set_updated_data(self._build_data())

    async def async_play_source(self, source_id: str) -> None:
        """Play a source on the configured media player."""
        source = next((s for s in self.sources if s["source_id"] == source_id), None)
        if source is None:
            raise HomeAssistantError(f"Unknown MediaPilot source: {source_id}")
        await self.hass.services.async_call(
            "media_player", "play_media",
            {
                "entity_id": self.player_entity,
                "media_content_id": source["provider_id"],
                "media_content_type": "music",
            },
            blocking=True,
        )
        self._last_source_id = source_id

    async def async_stop(self) -> None:
        """Stop the configured player."""
        await self.hass.services.async_call(
            "media_player", "media_stop",
            {"entity_id": self.player_entity}, blocking=True
        )

    async def async_step_source(self, step: int) -> None:
        """Play the next or previous source in the effective order."""
        visible = [
            source for source in self._build_data()["sources"]
            if source["source_id"] not in self.preferences["hidden"]
        ]
        if not visible:
            raise HomeAssistantError("There are no visible MediaPilot sources")

        player = self.hass.states.get(self.player_entity)
        content_id = player.attributes.get("media_content_id") if player else None
        current = next((s for s in visible if s["provider_id"] == content_id), None)
        current_id = current["source_id"] if current else self._last_source_id

        current_index = next(
            (i for i, item in enumerate(visible) if item["source_id"] == current_id),
            -1 if step > 0 else 0,
        )
        await self.async_play_source(
            visible[(current_index + step) % len(visible)]["source_id"]
        )
