# Privacy policy (Reaction Paper)

Reaction Paper is a **local-only** party game. It is designed so gameplay, camera frames used for expression matching, and saved reaction photos stay on your device unless **you** export or copy files elsewhere.

## What we collect

- **Nothing is sent to Reaction Paper developers by default.** There is no account, no analytics pipeline, and no cloud sync in the stock configuration.
- **Camera video** is processed in memory for face detection and expression matching. We do **not** build face embeddings or upload frames to third-party recognition services.
- **Reaction photos** are saved only when you (or each multiplayer player) grant **capture consent**. Files live under the app’s managed storage directory (or your configured XDG data path in production builds).
- **PDF reports** embed face images only when consent rules allow; otherwise placeholders are used.
- **Match history** (multiplayer) is stored in a local SQLite database and optional session JSON files—still on disk only.
- **UI preferences** are saved as a small JSON file in managed storage when enabled.

## Your choices

- Decline capture consent and play without storing photos.
- Delete session photos, reports, match history, or all managed data from **Settings → Data & privacy**.
- Open the managed storage folder from the same screen to inspect or back up files.
- Exported PDFs saved to Downloads or other folders are **outside** app control; delete them manually if needed.

## Retention

Automatic report cleanup (when enabled) removes managed PDFs older than `report_retention_days`. Captures persist until you delete them or clear storage from settings.

## Telemetry

`ENABLE_TELEMETRY` defaults to off. Keep it disabled for offline, privacy-first deployments.

## Contact

This is open-source software. For privacy questions about your own deployment, contact whoever packaged or distributes your build.