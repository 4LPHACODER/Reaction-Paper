# UI / UX Guidelines (Phase 6)

## Party-game chrome

- **One shell** — `MainWindow` stacks screens; avoid modal detours except errors and consent.
- **Primary actions** — Use `PrimaryButton` for the single strongest CTA; quieter actions use `SecondaryButton`; destructive uses `DangerButton`.
- **Core loop composition** — Home (`#HomeSurface` / `#HomeHero`): brand + tagline + one primary Play CTA first. Setup: large difficulty cards + `#SetupConsentRow`. Game: webcam in `#GamePreviewFrame` dominates; challenge + `#ProgressRail` + `#ScoreRail` are side rails (round index only in the header; no decorative “Webcam” title card). Results: `#ResultsHero` score, then gallery, then Play Again.
- **Cards** — Prefer tokenized frames (`HomeHero`, `GamePreviewFrame`, `ProgressRail`, `ScoreRail`) over generic `#Card` for core-loop surfaces.
- **Theme-safe accents** — Prefer dynamic properties (`expressionAccent`, `flashState`) over local `setStyleSheet` so light / high-contrast themes stay consistent.
- **Hero surfaces** — Results, multiplayer outcomes, and winner flows use named hero frames (`#ResultsHero`, `#WinnerHero`, etc.) for score hierarchy.
- **Gameplay HUD** — Keep OpenCV debug labels off unless `SHOW_DEBUG_PANEL` (AI Test / settings). Overlays (`#RoundOverlay`, `#PausePanel`) sit above the preview.

## Enhance in place

When polishing a screen:

1. Add or reuse object names and tokens before ad-hoc `setStyleSheet` calls.
2. Prefer `ThemeManager.apply_to` over local color literals.
3. Wire `AnimationManager` / `AudioManager` from settings; respect reduced motion (no-op animations).
4. Keep minimum window size at **1024×640** (`window_min_width` / `window_min_height`).

## Motion and sound

- Animations are cosmetic only; game logic must not depend on them.
- SFX go through `AudioManager` with master/SFX volume from settings or prefs.

## Presentation

- **F11** — user fullscreen (when `ENABLE_FULLSCREEN`).
- **F10** — presentation mode flag + fullscreen (when `ENABLE_PRESENTATION_MODE`); **Escape** exits presentation or fullscreen.

See [`ACCESSIBILITY.md`](ACCESSIBILITY.md) for keyboard shortcuts and accessibility settings.