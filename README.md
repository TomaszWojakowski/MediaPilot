# MediaPilot

A Home Assistant custom integration and Lovelace card for managing one shared media-source catalog and controlling a configured set of Home Assistant media players.

## Beta 0.1.0-beta.21

- Fixed a JavaScript syntax error in the compact Lovelace card render method from beta.20.

- Reworked the Lovelace card into a compact remote: removed the card title, source count, and search field; reduced source-row and playback-control sizing; moved player selection into the compact header; added an always-visible volume slider using the selected Home Assistant media player volume control; and replaced the text organize button with an icon.

- Fixed the options flow crash on current Home Assistant versions; the Configure dialog now uses the config entry provided by Home Assistant.
- Configured player sensors are created even when a selected player is temporarily unavailable, so the player selection does not silently disappear.
- One MediaPilot integration entry owns the shared Music Assistant favorites catalog.
- One shared source order is used by every MediaPilot card.
- Choose the media players exposed by MediaPilot in **Settings → Devices & services → MediaPilot → Configure**. The initial selection is empty.
- MediaPilot creates one sensor per selected player (for example, `sensor.mediapilot_prysznic`). Each sensor exposes its associated `media_player` entity and the shared source catalog.
- The card discovers configured players from the `sensor.mediapilot_*` entities. A card's `default_player` is used as its initial selection when it is among configured players.
- Playback metadata is read from the selected player.
- The card only uses the player's `media_content_id` to highlight a catalog source while playback is active (`playing`, `paused`, or `buffering`), so a stale URI left by Home Assistant after STOP cannot keep a radio or playlist highlighted.
- The card provides previous, play/stop, and next controls, all targeting the selected player.
- Next/previous follow the shared catalog order and resolve the current source using the last source selected in MediaPilot, falling back to the player's `media_content_id`.
- STOP cancels pending navigation, clears the selected catalog source, and marks the player as reset. The first NEXT starts at the first catalog entry and PREVIOUS starts at the last, ignoring any stale `media_content_id` that Home Assistant may retain after stopping.
- Rapid next/previous clicks are debounced per player (400 ms). The selected destination updates immediately, and only the final destination is sent to Music Assistant after the clicks stop, so several quick clicks skip intermediate stations.
- Favorite radio stations and playlists are imported from Music Assistant.
- Catalog order is persisted in Home Assistant storage.
- The card avoids rebuilding its DOM for unrelated Home Assistant state updates. Failed artwork URLs are remembered and replaced with a fallback.
- In Lovelace storage mode, MediaPilot registers and updates its card resource automatically. In YAML resource mode, add the resource manually as described below.

## Installation

Install this beta through HACS using the repository's default branch (`fix/beta-release-readiness`). Restart Home Assistant after updating.

Add MediaPilot once through **Settings → Devices & services → Add integration → MediaPilot**.

After setup, open the MediaPilot integration's **Configure** dialog and select the media players that should appear in MediaPilot. MediaPilot creates one `sensor.mediapilot_*` entity for each selected player. The card builds its player selector from these sensors. If the selection is empty, no player sensors are created.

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
default_player: media_player.prysznic
title: MediaPilot
```

The `entity` option is no longer required. The card discovers player sensors automatically. The `default_player` is selected when the card first loads, provided it is included in the integration's configured player list. Multiple cards can use different defaults while sharing the same catalog and source order.

### Organizing sources

Select **Organizuj** to show touch-friendly drag handles. Press and hold a handle, then move the source to its desired position; the list scrolls automatically when dragging near its edges. Release to save the order, then select **Zakończ**. Reordering uses Pointer Events captured by the card host, which remains stationary while rows are moved. The insertion position is calculated from row geometry rather than hit-testing under pointer capture. It supports mouse, touch, and stylus input. The order is shared by all MediaPilot cards and is used by next/previous navigation. The card does not provide pinning, hiding, or a manual refresh button.

## Services

Playback actions require an explicit `entity_id`, for example:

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

`media_pilot.stop` and `media_pilot.previous` also require `entity_id`. `media_pilot.refresh` refreshes the shared catalog. `media_pilot.set_preferences` accepts the shared `order` list.

## Requirements

- Home Assistant 2024.12 or newer.
- Music Assistant integration configured in Home Assistant.
- At least one Home Assistant `media_player` entity able to play Music Assistant library URIs and selected in MediaPilot options.

## License

GNU General Public License v3.0. See [LICENSE](LICENSE).
