# PDF Generation

Phase 3 produces printable A4 Reaction Paper PDFs from authoritative Phase 2 session results. Scores are never recomputed in the report layer.

## Pipeline

1. `GameResult` / `RoundResult` → `ReportData` via `from_game_result` / `from_round_result`
2. Optional image load/orient/resize (`image_optimizer`) when consent allows embedding
3. Template render (ReportLab) via `generate_round_report` / `generate_game_report`
4. Atomic persist under `storage/reports/` + metadata JSON
5. UI preview / Save As / print / history

```text
Engine / finish_and_save
        │
        ▼
 ReportManager (idempotent enqueue)
        │
        ▼
 ReportBuilder → ImageOptimizer → PDFGenerator → Templates
        │
        ▼
 ReportRepository → Results UI / Preview / Exporter
```

## Templates

| Template | Style |
|---|---|
| `photobooth` (default) | Branding header + 2×2 photo gallery (`PDF_PHOTOS_PER_PAGE=4`) |
| `classic` | Denser tables + gallery |
| `minimal` | Grayscale, ink-light |

Shared helpers live under `src/reports/components/` (header, footer, photo card, score card, page layout).

## Consent and privacy

- Face images embed **only** when `capture_consent=True` **and** `PDF_INCLUDE_FACE_IMAGES_WITHOUT_CONSENT=false` does not force exclusion (default: never embed without consent)
- Presence of a JPEG file is **not** consent
- Missing / corrupt / unauthorized images become placeholders (`PHOTO CAPTURE NOT AUTHORIZED`, `NO FACE DETECTED`, `PHOTO NOT AVAILABLE`)
- Session report settings dialog cannot override consent rules
- Managed PDF delete only touches paths under configured report roots (no symlink escape)

## Storage layout

```text
storage/reports/rounds/session_<uuid>/round_XXX_<expr>.pdf
storage/reports/games/session_<uuid>/reaction_paper_complete.pdf  (or generated unique name)
storage/report_metadata/report_<uuid>.json
storage/temp/   # optional; cleaned when DELETE_TEMP_REPORTS=true
```

Filenames never include player-name path segments.

## Async generation

- `ReportWorker` (`QThread`) with a size-bounded queue (max 2 pending)
- Round PDFs enqueue after drained `round_success` / `round_timeout` when enabled
- Consolidated game PDF enqueues **after** `SinglePlayerGame.finish_and_save()` returns (not bare `game_over`)
- Idempotent keys: `session_id|round_id|round` and `session_id|game`
- Stale session callbacks are ignored; shutdown joins the worker

## Preview, export, print

- Prefer `PySide6.QtPdf` + widgets for in-app preview
- If QtPdf is unavailable at runtime, fall back to `QDesktopServices.openUrl` with an explicit UI message
- Print uses Qt print dialog when available; otherwise open the system PDF viewer
- Save As copies from managed storage with overwrite confirmation

## Config precedence

1. Report settings dialog (session override)
2. `.env` / `Settings`
3. Template hard defaults

Key flags: `ENABLE_PDF_EXPORT`, `ENABLE_PDF_GENERATION`, `PDF_AFTER_EACH_ROUND`, `PDF_AFTER_GAME`, `PDF_TEMPLATE`, `PDF_PHOTOS_PER_PAGE`, image size/quality caps.

## Validation

`report_validator.validate_pdf` uses `pypdf` to assert readable text and A4 media box (~595.28 × 841.89 pt).

## Dependencies

- Generation: `reportlab==5.1.2`
- Validation/tests: `pypdf` (pinned in requirements)
- Images: Pillow
- Preview: QtPdf shipped with PySide6
