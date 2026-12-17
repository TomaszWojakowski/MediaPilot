"""Config flow for MediaPilot."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.helpers import selector
from homeassistant.core import callback

from .const import (
    CONF_MEDIA_PLAYERS, CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL, DOMAIN,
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
        """Return the options flow for an existing entry."""
        # Home Assistant exposes the entry as OptionsFlow.config_entry.
        # Do not assign it in a custom __init__: this is a read-only property
        # in current Home Assistant releases.
        return MediaPilotOptionsFlow()


class MediaPilotOptionsFlow(config_entries.OptionsFlow):
    """Configure the catalog and the media players exposed by MediaPilot."""

    async def async_step_init(self, user_input=None):
        """Configure refresh settings and the selected media players."""
        if user_input is not None:
            selected = user_input.get(CONF_MEDIA_PLAYERS, [])
            return self.async_create_entry(
                title="",
                data={
                    CONF_REFRESH_INTERVAL: user_input[CONF_REFRESH_INTERVAL],
                    CONF_MEDIA_PLAYERS: selected,
                },
            )

        current_players = self.config_entry.options.get(CONF_MEDIA_PLAYERS)
        if current_players is None:
            current_players = []
        player_options = []
        for entity_id in self.hass.states.async_entity_ids(MEDIA_PLAYER_DOMAIN):
            state = self.hass.states.get(entity_id)
            player_options.append({
                "value": entity_id,
                "label": (state.name if state and state.name else entity_id),
            })

        schema = vol.Schema({
            vol.Required(
                CONF_REFRESH_INTERVAL,
                default=self.config_entry.options.get(
                    CONF_REFRESH_INTERVAL, DEFAULT_REFRESH_INTERVAL
                ),
            ): vol.All(
                vol.Coerce(int),
                vol.Range(min=MIN_REFRESH_INTERVAL, max=MAX_REFRESH_INTERVAL),
            ),
            vol.Optional(
                CONF_MEDIA_PLAYERS,
                default=list(current_players),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=player_options,
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
