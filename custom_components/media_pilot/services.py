"""Register MediaPilot actions."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv

from .const import (
    ATTR_ENTITY_ID, ATTR_HIDDEN, ATTR_ORDER, ATTR_PINNED, ATTR_SOURCE_ID,
    DOMAIN, SERVICE_NEXT, SERVICE_PLAY_SOURCE, SERVICE_PREVIOUS, SERVICE_REFRESH,
    SERVICE_SET_PREFERENCES, SERVICE_STOP,
)
from .coordinator import MediaPilotCoordinator


def _entity_schema():
    return vol.Required(ATTR_ENTITY_ID): cv.entity_id


SERVICE_SCHEMAS = {
    SERVICE_PLAY_SOURCE: vol.Schema({
        vol.Required(ATTR_SOURCE_ID): cv.string,
        vol.Required(ATTR_ENTITY_ID): cv.entity_id,
    }),
    SERVICE_STOP: vol.Schema({vol.Required(ATTR_ENTITY_ID): cv.entity_id}),
    SERVICE_NEXT: vol.Schema({vol.Required(ATTR_ENTITY_ID): cv.entity_id}),
    SERVICE_PREVIOUS: vol.Schema({vol.Required(ATTR_ENTITY_ID): cv.entity_id}),
    SERVICE_REFRESH: vol.Schema({}),
    SERVICE_SET_PREFERENCES: vol.Schema({
        vol.Optional(ATTR_ORDER): [cv.string],
        vol.Optional(ATTR_PINNED): [cv.string],
        vol.Optional(ATTR_HIDDEN): [cv.string],
    }),
}


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register actions once for the integration domain."""
    def get_coordinator() -> MediaPilotCoordinator:
        coordinators = hass.data.get(DOMAIN, {})
        if not coordinators:
            raise vol.Invalid("MediaPilot is not configured")
        return next(iter(coordinators.values()))

    async def play_source(call: ServiceCall) -> None:
        await get_coordinator().async_play_source(
            call.data[ATTR_SOURCE_ID], call.data[ATTR_ENTITY_ID]
        )

    async def stop(call: ServiceCall) -> None:
        await get_coordinator().async_stop(call.data[ATTR_ENTITY_ID])

    async def next_source(call: ServiceCall) -> None:
        await get_coordinator().async_step_source(1, call.data[ATTR_ENTITY_ID])

    async def previous_source(call: ServiceCall) -> None:
        await get_coordinator().async_step_source(-1, call.data[ATTR_ENTITY_ID])

    async def refresh(call: ServiceCall) -> None:
        await get_coordinator().async_request_refresh()

    async def set_preferences(call: ServiceCall) -> None:
        await get_coordinator().async_set_preferences(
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
        if not hass.services.has_service(DOMAIN, service):
            hass.services.async_register(
                DOMAIN, service, handler, schema=SERVICE_SCHEMAS[service]
            )
