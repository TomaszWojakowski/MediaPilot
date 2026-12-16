# MediaPilot — installation and testing

## Installation

1. For this beta, copy `custom_components/media_pilot` from the `fix/beta-release-readiness` branch into Home Assistant's `config/custom_components/` directory. No Marketplace release has been published yet.
2. Restart Home Assistant if you installed the files manually.
3. Confirm Music Assistant is configured and its Home Assistant integration is loaded.
4. Add MediaPilot from **Settings → Devices & services → Add integration**.
5. Select the target `media_player`.
6. Open the created MediaPilot source catalog sensor and inspect its `sources` attribute.
7. Add the Lovelace resource `/media_pilot/media-pilot-card.js` as a JavaScript module.
8. Add a `custom:media-pilot-card` and set its catalog entity.

## Suggested validation checklist

- [ ] Config flow only offers a `media_player` entity.
- [ ] Radio favorites are imported.
- [ ] Playlist favorites are imported.
- [ ] Source IDs remain stable across refreshes.
- [ ] A provider refresh does not reset order, pinned, or hidden preferences.
- [ ] A temporary Music Assistant error retains the previous catalog.
- [ ] Removing all favorites results in an empty catalog.
- [ ] A selected source plays on the configured target player.
- [ ] Stop, next, and previous work with the visible ordered list.
- [ ] Preferences survive a Home Assistant restart.
- [ ] The card renders on desktop and mobile and updates when sensor attributes change.
- [ ] Drag-and-drop ordering follows the saved order, including pinned sources.

## Known limitations in this first implementation

- The integration uses the first configured Music Assistant config entry if more than one exists.
- Only Music Assistant radio and playlist favorites are imported.
- Playback is sent through `media_player.play_media` using the provider URI and `media_content_type: music`. Actual playback support depends on the selected player and Music Assistant setup.
- The player is selected once in the config flow. Multi-player switching is not implemented.
- A successful empty provider response is treated as an empty catalog. If Music Assistant returns an error, the previous catalog is retained.
- The frontend card is dependency-free. Drag-and-drop ordering is available in Organize mode; pinning and hiding are available from each source row.
- The card JavaScript is served by the integration, but the Lovelace resource must currently be added manually.

## Troubleshooting

### No sources appear

- Confirm Music Assistant is configured and running.
- Confirm the Music Assistant integration is loaded in Home Assistant.
- Confirm there are favorite radio stations or playlists.
- Check the MediaPilot integration logs for the underlying service error.

### The card cannot load

- Confirm the resource URL is exactly `/media_pilot/media-pilot-card.js` and its type is JavaScript module.
- Clear the browser cache or reload the dashboard after an update.
- Confirm the card's `entity` points to the MediaPilot source catalog sensor.

### A source is listed but playback fails

Check whether the selected player supports Music Assistant library URIs. The source's `provider_id` attribute is the identifier passed to `media_player.play_media`.
