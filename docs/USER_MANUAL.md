# User Manual — Reaction Paper v1.0.0

**Tagline:** Your Face. Your Reactions. Your Score.

Reaction Paper is a **local, offline** desktop party game. Your webcam feeds on-device AI that scores facial reactions—no cloud uploads.

## Starting the app

**From source (developers):**

```bash
source .venv/bin/activate
python main.py
```

**Installed Linux build:** run `ReactionPaper` from the applications menu or `~/.local/bin/ReactionPaper`.

First launch may show **splash** → **onboarding** (skippable) → **home**.

## Home screen

- **Single Player** — timed solo challenges
- **Multiplayer** — 2–4 players, one shared webcam
- **How to Play** — rules summary
- **Settings** — themes, audio, gameplay toggles
- **Report History** — past PDFs (when enabled)
- **Credits** — version and licenses

## Single-player flow

1. Enter your name and pick **Easy / Normal / Hard**.
2. **Capture consent** — leave unchecked unless you want reaction photos saved under `storage/captures/` (local only).
3. Play rounds: match the on-screen expression within the round timer; hold the expression briefly to validate.
4. **Results** — score, streaks, optional PDF preview/download/print.
5. Delete session captures from results if you consented earlier.

### Difficulty (defaults)

| | Easy | Normal | Hard |
|---|--:|--:|--:|
| Rounds | 4 | 8 | 12 |
| Time / round | 8 s | 5 s | 3 s |

See [`GAME_MECHANICS.md`](GAME_MECHANICS.md) for scoring formulas.

## Multiplayer flow

1. **Setup** — register 2–4 player names; set per-player **photo consent** (default off).
2. **Calibration** — shared camera; assign faces to seats (auto left-to-right or manual).
3. **Detection test** — verify AI sees each player (no competitive scoring in this step).
4. Choose **Reaction Race** or **Reaction Survival** and difficulty.
5. Play shared rounds; independent scores and rankings.
6. **Winner screen** and **results**; multiplayer PDFs when export is enabled.

Rules: [`MULTIPLAYER_GAME_RULES.md`](MULTIPLAYER_GAME_RULES.md).

## PDF reports (“Reaction Paper”)

- Generated locally with ReportLab; stored under `storage/reports/`.
- Templates: photobooth, classic, minimal (see Settings / env).
- **Consent:** face images appear in PDFs only when capture consent was granted; otherwise placeholders are used.
- **Preview** in-app (QtPdf); **Save As** and **Print** from results or preview screens.
- Async generation keeps gameplay responsive (`ReportWorker`).

Details: [`PDF_GENERATION.md`](PDF_GENERATION.md), [`MULTIPLAYER_PDF_REPORTS.md`](MULTIPLAYER_PDF_REPORTS.md).

## Settings

Open **Settings** from home. Common options:

- **Theme** — dark / light (design tokens + QSS)
- **Sound effects** — synthetic UI SFX
- **Confetti** — celebration overlay (respects reduced motion)
- **Fullscreen / presentation** — gameplay chrome modes
- **PDF** — after each round / after game, template choice
- **Accessibility** — high contrast, reduced motion (also honored by animations)

Preferences persist in `storage/preferences/ui_settings.json`.

## Accessibility

- Many controls expose **accessible names** for screen readers.
- Keyboard shortcuts for navigation and gameplay (see [`ACCESSIBILITY.md`](ACCESSIBILITY.md)).
- Enable **reduced motion** in Settings or OS to shorten or disable confetti and heavy animations.

## Privacy and security

- All face inference runs **on your machine**.
- No telemetry; no video recordings; webcam stops when the app exits.
- Read [`PRIVACY.md`](../PRIVACY.md) and [`SECURITY.md`](../SECURITY.md).

## Getting help

- [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md)
- [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md) for installs