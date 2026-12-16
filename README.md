# MediaPilot

A Home Assistant custom integration and Lovelace card for managing media sources and controlling playback on a selected media player.

MediaPilot currently imports favorite radio stations and playlists from Music Assistant. Its provider-neutral source model is intended to support additional providers and manually defined sources in later releases.

## Current implementation

- Config flow for selecting a target Home Assistant `media_player`.
- Music Assistant favorite import for radio stations and playlists.
- Five-minute default refresh interval (configurable from 60 to 3600 seconds).
- Catalog sensor with source metadata, player state, and playback metadata.
- Playback services: play source, stop, next, previous, refresh.
- Persistent source order, pinned sources, and hidden sources.
- Lovelace card with search, playback controls, pin/hide, and drag-and-drop ordering.

## Requirements

- Home Assistant 2024.12 or newer.
- Music Assistant integration configured in Home Assistant, with favorite radio stations and/or playlists.
- A configured Home Assistant `media_player` entity able to play Music Assistant media identifiers.

## Installation

For this beta, install manually: copy `custom_components/media_pilot` from the `fix/beta-release-readiness` branch into the `custom_components` directory of your Home Assistant configuration and restart Home Assistant. A Marketplace release has not been published yet.

Add the integration through **Settings → Devices & services → Add integration → MediaPilot**, then select the target media player.

The integration discovers the first configured Music Assistant config entry. It uses Music Assistant's `music_assistant.get_library` action to retrieve favorites. If Music Assistant is not configured, the catalog sensor reports an update error and no favorites can be imported.

## Lovelace card

After installing and setting up the integration, add this resource under **Settings → Dashboards → Resources**:

- URL: `/media_pilot/media-pilot-card.js`
- Type: JavaScript module

Then add a manual card:

```yaml
type: custom:media-pilot-card
entity: sensor.media_pilot_source_catalog
title: MediaPilot
```

The exact entity ID may have a suffix if another entity already uses the suggested ID. Check the entity created by the integration.

The card provides:
- Current player title, artist, artwork, and playback state (when the player exposes them).
- Previous, stop, next, and refresh controls.
- Search across imported sources.
- Pin and hide controls.
- An Organize mode for drag-and-drop ordering.

The catalog and organization preferences are stored by the integration, so they are shared across clients.

## Services

All services are in the `media_pilot` domain.

### `media_pilot.play_source`

```yaml
action: media_pilot.play_source
data:
  source_id: "SOURCE_ID_FROM_SENSOR"
```

### `media_pilot.stop`, `media_pilot.next`, `media_pilot.previous`, `media_pilot.refresh`

```yaml
action: media_pilot.next
```

### `media_pilot.set_preferences`

Pass one or more complete preference lists. IDs not present in the current catalog are ignored.

```yaml
action: media_pilot.set_preferences
data:
  order:
    - "source-id-1"
    - "source-id-2"
  pinned:
    - "source-id-1"
  hidden:
    - "source-id-2"
```

The source catalog is exposed as attributes of the MediaPilot source catalog sensor:
- `sources`
- `preferences` (`order`, `pinned`, `hidden`)
- `player_entity`
- `playback`

## Development and design

See [docs/PROJECT_DESIGN.md](docs/PROJECT_DESIGN.md) for the architecture and [docs/INSTALLATION_AND_TESTING.md](docs/INSTALLATION_AND_TESTING.md) for validation steps and known limitations.

Development takes place on feature branches; do not make feature changes directly on `main`.

## License

GNU General Public License v3.0. See [LICENSE](LICENSE).
