# MediaPilot — shared catalog and multi-player design

**Status:** beta implementation target  
**Last updated:** 2026-12-16

## Core model

MediaPilot has one integration entry and one shared catalog. A media player is not part of the integration configuration; it is selected by each Lovelace card.

### Shared globally
- Music Assistant favorite radio and playlist sources.
- Source order.
- Pinned sources.
- Hidden sources.
- Catalog refresh and persistent storage.

### Per card / per selected player
- Default player configured with `default_player`.
- Runtime player selection from Home Assistant's `media_player` entities.
- Now-playing state, metadata, artwork, and current content ID.
- Play, stop, next, and previous operations.

The catalog sensor exposes only catalog data and preferences. Playback state is read from the selected Home Assistant player entity, so two cards can show different playback simultaneously.

## Playback behavior

Every playback service requires an explicit `entity_id`. The card passes its currently selected player to every playback action.

Next/previous:
1. Read the selected player's current `media_content_id`.
2. Find that provider ID in the shared visible catalog.
3. Move one position through the shared effective order, wrapping at either end.
4. Start that source on the same selected player.

There is no global last-played source variable. Each player resolves its own current source independently.

## Lovelace configuration

```yaml
type: custom:media-pilot-card
entity: sensor.mediapilot_source_catalog
default_player: media_player.prysznic
```

The card dropdown lists all Home Assistant `media_player` entities. A second card may use another default player. Both cards still share one catalog and the same organization preferences.

## Storage

A single Home Assistant Store key (`media_pilot_shared`) stores the catalog cache and shared preferences. No player-specific playback state is stored by MediaPilot.

## Scope and limitations

- Music Assistant radio and playlist favorites only.
- Each selected player must support the Music Assistant library URI passed to `media_player.play_media`.
- Playback metadata quality depends on the selected player's exposed state attributes.
- The card's runtime selection is local to that card instance; `default_player` defines its initial selection.
