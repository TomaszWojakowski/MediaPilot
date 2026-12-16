# MediaPilot — project design and assumptions

**Status:** initial design baseline  
**Last updated:** 2026-12-16

This document records the current product assumptions for MediaPilot. It is intended to guide implementation and make architectural decisions explicit. It is not a claim that the described functionality already exists.

## 1. Purpose

MediaPilot is a Home Assistant custom integration with a dedicated Lovelace card. Its purpose is to make a collection of media sources easy to browse, organize, and play on a chosen Home Assistant media player.

The project separates three concepts:

- **Source** — the item the user wants to play, such as a radio station or playlist.
- **Provider** — the system from which a source is obtained, such as Music Assistant or a future manual/custom provider.
- **Player** — the Home Assistant `media_player` entity on which playback is started.

These concepts must remain independent. Music Assistant is the first planned provider, not the owner of the MediaPilot source model.

## 2. Initial scope

The first usable version should focus on a deliberately small, testable scope:

1. Configure one target Home Assistant `media_player` entity.
2. Retrieve the user's Music Assistant favorites.
3. Initially include favorite radio stations and playlists.
4. Present the imported sources in a MediaPilot Lovelace card.
5. Start a selected source on the configured player.
6. Read current playback state and metadata from the target player where available.
7. Refresh the source catalog and retain the last successfully retrieved catalog if Music Assistant is temporarily unavailable.

Other Music Assistant library types (for example albums, artists, tracks, podcasts, and audiobooks) are outside the initial scope until their playback and presentation behavior is designed and tested.

## 3. Source provider model

### Music Assistant

Music Assistant favorites are the initial source of truth for the imported catalog. The integration should retrieve favorites through supported Home Assistant / Music Assistant interfaces rather than depending on undocumented internal endpoints.

The initial import should cover:

- `radio`
- `playlist`

The integration should not require the user to maintain a duplicate list of the same stations in YAML or in a separate helper. Provider refresh should discover additions and removals automatically.

### Future providers and manual sources

The source model must not assume every source has a Music Assistant library URI. Future providers may include manually configured stream URLs, custom playlists, or other integrations.

Provider-specific identifiers and metadata should therefore be stored alongside a provider-neutral source identity and display model.

## 4. Player and playback

The initial configuration selects a target `media_player` entity. The integration should use Home Assistant's media-player capabilities to start and stop playback, and should avoid hard-coding a specific hardware brand or player implementation.

For Music Assistant favorites, the provider URI (for example `library://radio/4`) is the identifier used to request playback. The integration should preserve the provider's media identifier and use the appropriate media content type when calling the player.

Current title, artist, artwork, and playback state should be read from the selected player's state and attributes when available. Missing metadata must not prevent basic playback control.

The first version may target one configured player. Multi-player selection or grouped playback can be considered later without changing the source/provider separation.

## 5. Source data model

A source should have a stable MediaPilot identity and provider-specific data. The conceptual fields are:

| Field | Purpose |
| --- | --- |
| `source_id` | Stable MediaPilot identifier |
| `provider` | Provider key, initially Music Assistant |
| `provider_id` | Provider-native identifier, such as a library URI |
| `media_type` | Type such as radio or playlist |
| `name` | Display name |
| `image` | Optional artwork URL |
| `metadata` | Optional provider-specific or descriptive metadata |

The exact serialization and identity-generation strategy should be decided during implementation. Provider-native identifiers should be retained so that a source can be played without resolving it by its display name.

## 6. Ordering and user preferences

Users should be able to organize the catalog in the Lovelace card:

- Change source order, preferably with drag and drop.
- Pin frequently used sources.
- Hide sources without deleting them from the provider's favorites.
- Search the catalog.

These preferences belong to the integration (or its persistent config storage), not browser-local storage. The same organization should therefore be available on different dashboards and devices.

Provider refresh must not overwrite the user's custom order, pinned state, or hidden state. Newly discovered sources should be added using a predictable default placement. Removed provider sources should be handled without corrupting the remaining ordering.

The exact policy for reappearing sources and deleted favorites remains an implementation decision and should be covered by tests.

## 7. Integration and card responsibilities

### Home Assistant integration

The integration is responsible for:

- Configuration and validation of the target player.
- Provider communication and periodic catalog refresh.
- Persistent user organization preferences.
- Exposing source data and playback information to Home Assistant.
- Providing services for playback control and catalog refresh.
- Handling provider errors and temporary unavailability.

The integration should be usable without the Lovelace card, for example from automations and scripts.

### Lovelace card

The card is responsible for presenting and interacting with the data exposed by the integration. The planned UI includes:

- Current playback area with artwork and available metadata.
- Playback state and basic controls.
- Searchable source list.
- Clear indication of the currently selected or playing source.
- Source type indicators.
- Source organization controls (reorder, pin, hide).

The card should not independently fetch Music Assistant favorites or maintain a second copy of the source catalog. It should communicate through Home Assistant entities and services exposed by MediaPilot.

## 8. Refresh and resilience

The integration should own catalog refresh scheduling; a separate user-created automation should not be required for normal operation.

A configurable refresh interval may be considered. A default interval around five minutes is a starting assumption, not a fixed requirement.

On refresh failure, the integration should keep the last known good catalog and report the provider error through appropriate diagnostics/logging. An empty or temporarily unavailable provider response must not silently erase the user's catalog or organization settings.

A manual refresh action/service should also be available.

## 9. Candidate Home Assistant services

The following names describe intended capabilities, not finalized service contracts:

- `media_pilot.play_source` — play a source by MediaPilot source ID.
- `media_pilot.play` — play or resume on the configured player, if this proves useful as a distinct operation.
- `media_pilot.stop` — stop playback.
- `media_pilot.next` — play the next source in the effective order.
- `media_pilot.previous` — play the previous source in the effective order.
- `media_pilot.refresh` — refresh provider catalogs.

The exact service set, fields, and behavior (especially next/previous at list boundaries) must be defined before implementation and documented with examples.

## 10. Non-goals for the first iteration

To keep the first implementation focused, the following are not initial requirements:

- Replacing Music Assistant or implementing its own audio streaming engine.
- Managing Music Assistant's own favorites or shortcuts.
- Duplicating the same source catalog in YAML helpers.
- Supporting every Music Assistant media type from day one.
- Multi-room synchronization or advanced grouped playback.
- A separate mobile application.

## 11. Quality and development principles

- Keep provider, source, player, and frontend responsibilities separated.
- Prefer documented Home Assistant and Music Assistant interfaces.
- Keep the integration functional without the custom card.
- Store user preferences centrally so they are shared across clients.
- Handle unavailable providers and incomplete player metadata gracefully.
- Add tests for source refresh, preference persistence, playback calls, and error handling.
- Develop on feature branches; do not make feature changes directly on `main`.

## 12. Open decisions

The following should be resolved during implementation rather than guessed prematurely:

1. Whether MediaPilot should create one or several entities, and which entity should expose the catalog.
2. The exact persistence mechanism for order, pinned, and hidden preferences.
3. Whether refresh interval is configurable in the config flow or options flow.
4. How to identify a source consistently if a provider changes its native identifier.
5. Whether next/previous should wrap at the end of the ordered list.
6. How the card should be packaged and versioned for HACS.
7. Whether multiple target players should be supported in the first public release.

