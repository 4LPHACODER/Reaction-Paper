# Design System (Phase 6)

Reaction Paper’s desktop UI uses a token-driven Qt Style Sheet (QSS) layer under `src/ui/design_system/`.

## Tokens

| Module | Responsibility |
|--------|----------------|
| `colors.py` | Dark/light palettes, expression accents, multiplayer seat colors |
| `typography.py` | Font families and responsive type scale |
| `spacing.py` | Spacing and corner radii |
| `tokens.py` | `ThemeTokens` bundles palette + scale for one theme |

Dark and light palettes target WCAG-friendly body text contrast (see `test_theme_manager.py`).

## ThemeManager

`ThemeManager.from_settings(settings)` reads:

- `ui_theme` — `dark` or `light`
- `enable_reduced_motion` — strips CSS transitions/animations in QSS
- `enable_high_contrast_mode` — thicker borders and higher-contrast border colors

Call `apply_to(widget_or_app)` after theme or accessibility changes. Toggle at runtime with `set_theme()`, `set_reduced_motion()`, `set_high_contrast()`.

## Stylesheets

`build_qss(tokens, reduced_motion=…, high_contrast=…)` emits application-wide QSS. Object names (`#PrimaryButton`, `#Card`, `#HomeTitle`, `#GamePreviewFrame`, `#ProgressRail`, `#ScoreRail`, etc.) tie screens to shared chrome without per-widget inline styles.

Dynamic properties drive theme-safe accents:

- `ChallengeCard[expressionAccent=…]` — smile / sad / scream / angry / neutral borders
- `GamePreviewFrame[flashState=…]` — correct / incorrect / capture success pulses

## Icons & branding

SVG assets live in `assets/branding/` and `assets/expressions/`. Paths resolve via `icon_manager.py`.

## User overrides

`UIPreferences` JSON (when `SAVE_USER_PREFERENCES=true`) overlays theme, motion, contrast, audio, and gameplay chrome flags onto frozen `Settings` via `merge_preferences_into_settings()` (uses `dataclasses.replace`).