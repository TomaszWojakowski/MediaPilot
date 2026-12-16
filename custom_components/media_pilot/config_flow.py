"""Config flow for MediaPilot."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_PLAYER,
    CONF_REFRESH_INTERVAL,
    DEFAULT_REFRESH_INTERVAL,
    DOMAIN,
    MAX_REFRESH_INTERVAL,
    MIN_REFRESH_INTERVAL,
)


class MediaPilotConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for MediaPilot."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Configure the target player."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(
                title="MediaPilot", data={CONF_PLAYER: user_input[CONF_PLAYER]}
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_PLAYER): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="media_player")
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow."""
        return MediaPilotOptionsFlow(config_entry)


class MediaPilotOptionsFlow(config_entries.OptionsFlow):
    """Handle MediaPilot options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize the options flow with its config entry."""
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        """Manage catalog refresh options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_REFRESH_INTERVAL,
                    default=self.config_entry.options.get(
                        CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL
                    ),
                ): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_REFRESH_INTERVAL, max=MAX_REFRESH_INTERVAL),
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
