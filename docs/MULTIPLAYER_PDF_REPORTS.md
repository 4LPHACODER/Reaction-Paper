# Multiplayer PDF Reports (Phase 5)

## Report types

- **Individual** — per-player A4 gallery + stats (only that player’s consented photos)
- **Group gallery** — rankings + round photos; placeholders when group consent is declined
- **Winner summary** — compact champion / joint-winner sheet

Generated under `storage/reports/multiplayer/session_<uuid>/` via `generate_multiplayer_reports()`.

## Consent

- Individual consent ≠ group consent
- Unauthorized photos are never embedded
- Players can compete without photo consent

## Privacy

Local-only ReportLab generation. Deleting managed reports does not remove user-exported copies.
