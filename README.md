# MediaPilot

A Home Assistant custom integration and Lovelace card for managing one shared media-source catalog and controlling multiple Home Assistant media players.

## Beta 0.1.0-beta.4

- One MediaPilot integration entry owns the shared Music Assistant favorites catalog.
- One shared order, pinned list, and hidden list is used by every card.
- Each card has a default media player and an in-card selector to switch to any Home Assistant `media_player`.
- Playback metadata is read directly from the currently selected player.
- Play, stop, next, and previous always target the selected player. Next/previous resolve the current source from that player's own `media_content_id`.
- Favorite radio stations and playlists are imported from Music Assistant.
- Catalog preferences are persisted in Home Assistant storage.
- In Lovelace storage mode, MediaPilot registers and updates its card resource automatically. In YAML resource mode, add the resource manually as described below.

## Installation

Install this beta through HACS as the repository's default branch (`fix/beta-release-readiness`). The default branch is the beta testing channel; restart Home Assistant after updating.

Add MediaPilot once through **Settings → Devices & services → Add integration → MediaPilot**. No player is selected in the integration setup; player selection belongs to the Lovelace card.

The integration serves the card at `/media_pilot/media-pilot-card.js`. With Lovelace in storage resource mode, the integration adds the JavaScript module resource automatically. If Lovelace resources are configured in YAML, add this manually:

```yaml
lovelace:
  resources:
    - url: /media_pilot/media-pilot-card.js
      type: module
```

## Lovelace card

```yaml
type: custom:media-pilot-card
entity: sensor.mediapilot_source_catalog
default_player: media_player.prysznic
title: MediaPilot
```

The `default_player` is selected when the card first loads. The dropdown inside the card can switch to any other Home Assistant media player. Multiple cards can use different defaults, while sharing the same catalog and organization preferences.

## Services

Playback actions now require `entity_id`, for example:

```yaml
action: media_pilot.next
data:
  entity_id: media_player.prysznic
```

```yaml
action: media_pilot.play_source
data:
  source_id: "SOURCE_ID_FROM_SENSOR"
  entity_id: media_player.prysznic
```

`media_pilot.stop` and `media_pilot.previous` also require `entity_id`. `media_pilot.refresh` and `media_pilot.set_preferences` operate on the shared catalog and do not require a player.

## Requirements

- Home Assistant 2024.12 or newer.
- Music Assistant integration configured in Home Assistant.
- At least one Home Assistant `media_player` entity able to play Music Assistant library URIs.

## License

GNU General Public License v3.0. See [LICENSE](LICENSE).
