# Accessibility (Phase 6)

## Keyboard shortcuts

| Shortcut | Action | Gated by |
|----------|--------|----------|
| **F11** | Toggle fullscreen | `ENABLE_FULLSCREEN` |
| **F10** | Toggle presentation mode (fullscreen + `_presentation_mode`) | `ENABLE_PRESENTATION_MODE` |
| **Escape** | Exit presentation mode or fullscreen | — |
| **F1** / **H** | Open How to Play (from home only) | `ENABLE_HOW_TO_PLAY` |
| **Ctrl+,** | Open Settings | — |

Shortcuts are installed on `MainWindow` via `QShortcut` in `_setup_keyboard_shortcuts()`.

## Settings (Accessibility tab + Appearance)

Persisted in `UIPreferences` when `SAVE_USER_PREFERENCES=true`:

- **Reduced motion** — `enable_reduced_motion`; updates `ThemeManager` QSS and recreates `AnimationManager` with `reduced_motion=True` on save.
- **High contrast** — `enable_high_contrast_mode`; stronger borders in QSS (best-effort; not a full high-contrast theme).
- **Keyboard navigation hints** / **Flash effects** — stored for future UX; flash effects default off.

## Focus

Global QSS includes `QWidget:focus` and `QPushButton:focus` outlines using the theme primary accent.

## Screen reader names

When `ENABLE_ACCESSIBILITY_LABELS=true`, home menu buttons expose `accessibleName` / `accessibleDescription`.

## Window size

Minimum size defaults to **1024×640**. Smaller viewports are not supported.

## Limitations (honest)

- No automated screen-reader test suite; offscreen Qt tests cover construction and wiring only.
- High contrast augments borders; full Windows/macOS high-contrast integration is not implemented.
- Webcam, audio device, and printer accessibility depend on OS drivers — **not verified** in CI.