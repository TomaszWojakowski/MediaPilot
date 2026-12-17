"""Shared catalog coordinator and player-targeted playback operations."""
from __future__ import annotations

import asyncio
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
       CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL, DOMAIN,
    MUSIC_ASSISTANT_CONFIG_DOMAIN, MUSIC_ASSISTANT_DOMAIN,
)

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1
STEP_DEBOUNCE_SECONDS = 0.4


class MediaPilotCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Own one shared source catalog and its shared display order."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.store = Store(hass, STORAGE_VERSION, f"{DOMAIN}_shared")
        self.preferences: dict[str, list[str]] = {
            "order": [], "pinned": [], "hidden": []
        }
        self.sources: list[dict[str, Any]] = []
        # Last source started by MediaPilot, tracked independently per player.
        self.current_sources: dict[str, str] = {}
        # Players stopped through MediaPilot must not reuse stale media_content_id.
        self._stopped_players: set[str] = set()
        # Per-player debounced navigation state.
        self._step_targets: dict[str, str] = {}
        self._step_revisions: dict[str, int] = {}
        self._step_tasks: dict[str, asyncio.Task] = {}
        self._preferences_loaded = False
        interval = int(entry.options.get(CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL))
        super().__init__(
            hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=interval)
        )

    async def async_load_preferences(self) -> None:
        """Load the shared catalog and its saved order."""
        if self._preferences_loaded:
            return
        stored = await self.store.async_load() or {}
        for key in ("order", "pinned", "hidden"):
            value = stored.get(key, [])
            self.preferences[key] = value if isinstance(value, list) else []
        cached = stored.get("sources", [])
        if isinstance(cached, list):
            self.sources = [
                item for item in cached
                if isinstance(item, dict) and item.get("source_id")
            ]
        self._preferences_loaded = True

    async def _async_update_data(self) -> dict[str, Any]:
        """Refresh favorites while retaining the last known good catalog on errors."""
        await self.async_load_preferences()
        entries = self.hass.config_entries.async_entries(MUSIC_ASSISTANT_CONFIG_DOMAIN)
        if not entries:
            if self.sources:
                _LOGGER.warning("Music Assistant unavailable; retaining cached catalog")
                return self._build_data()
            raise UpdateFailed(
                "Music Assistant integration (music_assistant) is not configured"
            )

        fetched: list[dict[str, Any]] = []
        try:
            for media_type in ("radio", "playlist"):
                response = await self.hass.services.async_call(
                    MUSIC_ASSISTANT_DOMAIN,
                    "get_library",
                    {
                        "config_entry_id": entries[0].entry_id,
                        "media_type": media_type,
                        "favorite": True,
                        "limit": 500,
                        "order_by": "name",
                    },
                    blocking=True,
                    return_response=True,
                )
                items = response.get("items", []) if isinstance(response, dict) else []
                for item in items:
                    source = self._normalize_source(item, media_type)
                    if source:
                        fetched.append(source)
        except (HomeAssistantError, ServiceNotFound, TypeError, ValueError) as err:
            if self.sources:
                _LOGGER.warning("Music Assistant refresh failed; retaining catalog: %s", err)
                return self._build_data()
            raise UpdateFailed(f"Could not retrieve Music Assistant favorites: {err}") from err

        self.sources = fetched
        self._reconcile_preferences()
        await self._async_save_store()
        return self._build_data()

    @staticmethod
    def _normalize_source(item: dict[str, Any], media_type: str) -> dict[str, Any] | None:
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
            "source_id": source_id,
            "provider": "music_assistant",
            "provider_id": provider_id,
            "media_type": media_type,
            "name": name,
            "image": image,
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
        by_id = {source["source_id"]: source for source in self.sources}
        ordered = [by_id[item] for item in self.preferences["order"] if item in by_id]
        known = set(self.preferences["order"])
        ordered.extend(source for source in self.sources if source["source_id"] not in known)
        return {
            "sources": ordered,
            "preferences": {"order": list(self.preferences["order"])},
        }

    async def _async_save_store(self) -> None:
        await self.store.async_save({**self.preferences, "sources": self.sources})

    async def async_set_preferences(
        self, *, order: list[str] | None = None,
        pinned: list[str] | None = None, hidden: list[str] | None = None,
    ) -> None:
        """Persist the shared source order."""
        source_ids = [source["source_id"] for source in self.sources]
        valid = set(source_ids)
        if order is not None:
            selected = list(dict.fromkeys(item for item in order if item in valid))
            self.preferences["order"] = selected + [
                item for item in source_ids if item not in selected
            ]
        await self._async_save_store()
        self.async_set_updated_data(self._build_data())

    async def async_play_source(self, source_id: str, entity_id: str) -> None:
        """Play a catalog source on the explicitly selected player."""
        source = next((item for item in self.sources if item["source_id"] == source_id), None)
        if source is None:
            raise HomeAssistantError(f"Unknown MediaPilot source: {source_id}")

        # Use Music Assistant's native action so library URIs are resolved
        # with an explicit media type (radio vs playlist).
        media_type = source.get("media_type")
        if media_type not in ("radio", "playlist"):
            raise HomeAssistantError(
                f"Unsupported MediaPilot source type: {media_type}"
            )
        await self._async_call_source(source, entity_id)
        self._stopped_players.discard(entity_id)
        self.current_sources[entity_id] = source_id
        self.async_set_updated_data(self._build_data())

    async def _async_call_source(
        self, source: dict[str, Any], entity_id: str
    ) -> None:
        """Send one source to Music Assistant and wait for its result."""
        media_type = source.get("media_type")
        if media_type not in ("radio", "playlist"):
            raise HomeAssistantError(
                f"Unsupported MediaPilot source type: {media_type}"
            )
        await self.hass.services.async_call(
            MUSIC_ASSISTANT_DOMAIN, "play_media",
            {
                "entity_id": entity_id,
                "media_id": source["provider_id"],
                "media_type": media_type,
                "enqueue": "replace",
            },
            blocking=True,
        )

    async def async_stop(self, entity_id: str) -> None:
        """Stop playback and reset MediaPilot's selected catalog position."""
        # Discard any debounced navigation so it cannot start a station after STOP.
        self._step_targets.pop(entity_id, None)
        self._step_revisions[entity_id] = self._step_revisions.get(entity_id, 0) + 1
        task = self._step_tasks.pop(entity_id, None)
        if task is not None and not task.done():
            task.cancel()

        await self.hass.services.async_call(
            "media_player", "media_stop", {"entity_id": entity_id}, blocking=True
        )

        # Clear the catalog selection only after the player accepted STOP.
        # Also remember the reset explicitly: Home Assistant may retain the old
        # media_content_id while stopped, and NEXT must ignore that stale value.
        self.current_sources.pop(entity_id, None)
        self._stopped_players.add(entity_id)
        self.async_set_updated_data(self._build_data())

    async def async_step_source(self, step: int, entity_id: str) -> None:
        """Debounce rapid NEXT/PREVIOUS clicks and play only the final target."""
        visible = self._build_data()["sources"]
        if not visible:
            raise HomeAssistantError("There are no MediaPilot sources")

        # After an explicit STOP, ignore media_content_id because HA can keep
        # the previous URI in the entity attributes even though playback stopped.
        if entity_id in self._stopped_players:
            current_index = -1 if step > 0 else 0
            self._stopped_players.discard(entity_id)
        else:
            base_id = self._step_targets.get(entity_id) or self.current_sources.get(entity_id)
            current_index = next(
                (index for index, item in enumerate(visible)
                 if item["source_id"] == base_id),
                None,
            )
            if current_index is None:
                player = self.hass.states.get(entity_id)
                content_id = player.attributes.get("media_content_id") if player else None
                current_index = next(
                    (index for index, item in enumerate(visible)
                     if item["provider_id"] == content_id),
                    -1 if step > 0 else 0,
                )

        target = visible[(current_index + step) % len(visible)]
        self._step_targets[entity_id] = target["source_id"]
        self._step_revisions[entity_id] = self._step_revisions.get(entity_id, 0) + 1
        self.current_sources[entity_id] = target["source_id"]
        self.async_set_updated_data(self._build_data())

        task = self._step_tasks.get(entity_id)
        if task is None or task.done():
            self._step_tasks[entity_id] = self.hass.async_create_task(
                self._async_run_step_queue(entity_id),
                f"MediaPilot navigation {entity_id}",
            )

    async def _async_run_step_queue(self, entity_id: str) -> None:
        """Wait for a quiet period, then send only the latest requested source."""
        task = asyncio.current_task()
        try:
            while True:
                revision = self._step_revisions.get(entity_id, 0)
                await asyncio.sleep(STEP_DEBOUNCE_SECONDS)
                if revision != self._step_revisions.get(entity_id, 0):
                    continue

                source_id = self._step_targets.pop(entity_id, None)
                if source_id is None:
                    return
                source = next(
                    (item for item in self.sources if item["source_id"] == source_id),
                    None,
                )
                if source is None:
                    _LOGGER.warning("Pending MediaPilot source %s disappeared", source_id)
                    continue
                try:
                    await self._async_call_source(source, entity_id)
                    _LOGGER.debug(
                        "MediaPilot navigation played %s on %s", source_id, entity_id
                    )
                except (HomeAssistantError, ServiceNotFound) as err:
                    _LOGGER.error(
                        "Could not play MediaPilot source %s on %s: %s",
                        source_id, entity_id, err,
                    )
        finally:
            if self._step_tasks.get(entity_id) is task:
                self._step_tasks.pop(entity_id, None)
            if entity_id in self._step_targets:
                self._step_tasks[entity_id] = self.hass.async_create_task(
                    self._async_run_step_queue(entity_id),
                    f"MediaPilot navigation {entity_id}",
                )
