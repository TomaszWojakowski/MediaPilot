# MediaPilot

A Home Assistant custom integration and Lovelace card for managing media sources and controlling playback on selected media players.

MediaPilot is intended to provide one place to browse, organize, and play media sources. The initial source provider is Music Assistant; the architecture is designed so that additional providers and manually defined sources can be added later without making Music Assistant a hard dependency of the source model.

> **Project status:** design and foundation stage. The integration and Lovelace card are not implemented yet.

## Planned capabilities

- Import favorite radio stations and playlists from Music Assistant.
- Play a selected source on a configured Home Assistant `media_player`.
- Display current playback information using the target player's state and media attributes.
- Search and browse the available source catalog.
- Reorder, pin, and hide sources, with preferences stored by the integration rather than separately in each browser.
- Provide Home Assistant services so playback can also be controlled from automations and scripts.
- Keep the source model extensible for future providers and manually configured sources.

## Design

See [Project design and assumptions](docs/PROJECT_DESIGN.md) for the initial requirements, architecture boundaries, data model, and open decisions.

## Development

Development takes place on feature branches. The `main` branch is the stable integration branch.

The initial implementation is expected to contain:

- A Home Assistant custom integration under `custom_components/media_pilot/`.
- A Lovelace card distributed as a frontend JavaScript resource.
- Documentation and examples for configuration, services, and card setup.

Implementation details and service schemas will be documented as they are finalized.

## License

MediaPilot is distributed under the GNU General Public License v3.0. See [LICENSE](LICENSE).
