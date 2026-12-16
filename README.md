# MediaPilot

A Home Assistant custom integration and Lovelace card for managing one shared media-source catalog and controlling a configured set of Home Assistant media players.

## Beta 0.1.0-beta.9

- One MediaPilot integration entry owns the shared Music Assistant favorites catalog.
- One shared source order is used by every MediaPilot card.
- Choose the media players exposed by MediaPilot in **Settings → Devices & services → MediaPilot → Configure**. The card lists only explicitly selected players; the initial selection is empty.
- Each card can select one of those configured players or **To urządzenie**, which targets the current registered Browser Mod browser's media player. A card's `default_player` is used as its initial selection when it is among configured players.
- Playback metadata is read from the selected player.
- The card provides previous, play/stop, and next controls, all targeting the selected player.
- Next/previous follow the shared catalog order and resolve the current source using the selected player's own `media_content_id`.
- Favorite radio stations and playlists are imported from Music Assistant.
- Catalog order is persisted in Home Assistant storage.
- The card avoids rebuilding its DOM for unrelated Home Assistant state updates. Failed artwork URLs are remembered and replaced with a fallback.
- In Lovelace storage mode, MediaPilot registers and updates its card resource automatically. In YAML resource mode, add the resource manually as described below.

## Installation

Install this beta through HACS using the repository's default branch (`fix/beta-release-readiness`). Restart Home Assistant after updating.

Add MediaPilot once through **Settings → Devices & services → Add integration → MediaPilot**.

After setup, open the MediaPilot integration's **Configure** dialog and select the media players that should appear in MediaPilot. Only selected, currently available `media_player` entities are exposed to the card. If the selection is empty, the card has no player to control.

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

The `default_player` is selected when the card first loads, provided it is included in the integration's configured player list. The selector in the card switches only between players selected in the integration options. Multiple cards can use different defaults while sharing the same catalog and source order.

### Organizing sources

For **To urządzenie**, register the current browser as a device in Browser Mod and enable its media_player entity. Browser Mod may require a user interaction before browser audio can start.\n\nSelect **Organizuj** to show touch-friendly drag handles. Press and hold a handle, then move the source to its desired position; the list scrolls automatically when dragging near its edges. Release to save the order, then select **Zakończ**. Reordering uses Pointer Events captured by the card host, which remains stationary while rows are moved. The insertion position is calculated from row geometry rather than hit-testing under pointer capture. It supports mouse, touch, and stylus input. The order is shared by all MediaPilot cards and is used by next/previous navigation. The card does not provide pinning, hiding, or a manual refresh button.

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
