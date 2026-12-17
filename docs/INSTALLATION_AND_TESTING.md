# MediaPilot beta — installation and testing

## Installation

1. Install the repository's default beta branch (`fix/beta-release-readiness`) through HACS.
2. Restart Home Assistant.
3. Confirm Music Assistant is configured and has favorite radio stations and/or playlists.
4. Add MediaPilot once from **Settings → Devices & services → Add integration**.
5. Confirm the shared source catalog sensor contains the expected favorites.
6. Add the resource `/media_pilot/media-pilot-card.js` as a JavaScript module.
7. Add a card with `entity: sensor.mediapilot_source_catalog` and `default_player: media_player.prysznic`.

## Multi-player validation

- [ ] The integration can be added only once.
- [ ] The catalog sensor contains favorites and no player-specific playback state.
- [ ] The card lists Home Assistant media players in its selector.
- [ ] The configured default player is selected on initial load.
- [ ] Switching the selector updates now-playing metadata and artwork.
- [ ] Playing a source affects only the selected player.
- [ ] NEXT and PREVIOUS use the selected player's own current `media_content_id`.
- [ ] STOP affects only the selected player.
- [ ] Two cards can have different default players and display independent playback states.
- [ ] Reordering, pinning, and hiding sources on one card updates the shared catalog for all cards.
- [ ] Preferences survive a Home Assistant restart.

## Known limitations

- Only Music Assistant radio and playlist favorites are imported.
- A player must support Music Assistant library URIs for playback.
- Runtime player selection remains local to the card instance; set `default_player` in YAML to choose its initial device.
- The card resource is currently added manually under Dashboard Resources.
