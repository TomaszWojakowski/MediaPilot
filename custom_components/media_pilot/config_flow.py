"""Config flow for MediaPilot."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback

from .const import (
    CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL, DOMAIN,
    MAX_REFRESH_INTERVAL, MIN_REFRESH_INTERVAL,
)


class MediaPilotConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up the shared MediaPilot catalog."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Create the single shared catalog entry."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="MediaPilot", data={})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MediaPilotOptionsFlow(config_entry)


class MediaPilotOptionsFlow(config_entries.OptionsFlow):
    """Configure catalog refresh options."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        schema = vol.Schema({
            vol.Required(
                CONF_REFRESH_INTERVAL,
                default=self.config_entry.options.get(
                    CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL
                ),
            ): vol.All(
                vol.Coerce(int),
                vol.Range(min=MIN_REFRESH_INTERVAL, max=MAX_REFRESH_INTERVAL),
            )
        })
        return self.async_show_form(step_id="init", data_schema=schema)
