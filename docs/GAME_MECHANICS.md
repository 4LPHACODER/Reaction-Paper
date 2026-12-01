# Game Mechanics — Phase 2

## Gameplay Rules

1. Enter a player name and choose Easy / Normal / Hard.
2. Optionally grant local image-capture consent (unchecked by default).
3. After camera readiness and a 3-2-1 countdown, complete timed facial challenges.
4. Hold the target expression long enough to pass the match threshold.
5. Successful rounds award points; timeouts award zero and reset the streak.
6. Mid-round wrong expressions show feedback but do not end the round.
7. After all rounds, review results and optional captured photos.

## Game State Machine

States: `IDLE` → `PLAYER_SETUP` → `CAMERA_CHECK` → `READY` → `COUNTDOWN` → `ROUND_ACTIVE` → (`ROUND_SUCCESS` | `ROUND_FAILED`) → `ROUND_TRANSITION` → next round or `GAME_OVER`.

Also: `PAUSED` (from `ROUND_ACTIVE`), `ERROR`, `EXITED`.

Invalid transitions are rejected. Each round has a unique `round_id`; completed rounds ignore further AI callbacks.

## Facial Challenges

| Challenge | Instruction |
|---|---|
| SMILE | Show your biggest smile! |
| SAD | Give us your saddest face! |
| SCREAM | Open your mouth like you're screaming! |
| ANGRY | Show your angriest face! |

`ChallengeGenerator` builds balanced sequences (Easy 1× each, Normal 2×, Hard 3×) and randomizes order. Consecutive duplicates are avoided when more than one expression is enabled.

## Difficulty

| | Easy | Normal | Hard |
|---|---:|---:|---:|
| Rounds | 4 | 8 | 12 |
| Time | 8 s | 5 s | 3 s |
| Match threshold | 0.65 | 0.80 | 0.90 |
| Hold | 300 ms | 500 ms | 800 ms |

Difficulty profile values override general gameplay defaults for the session. Classifier blendshape thresholds remain Phase 1 calibration knobs.

## Scoring

- Correct base = `CORRECT_SCORE` (100)
- Incorrect / timeout base = 0
- Speed bonus (correct only) = `floor(MAX_SPEED_BONUS × remaining / total)` clamped to `[0, MAX_SPEED_BONUS]`
- Streak bonus (correct only) = `STREAK_BONUS_POINTS` when `current_streak % STREAK_BONUS_INTERVAL == 0` after increment
- Round total = base + speed + streak
- Final score = sum of round totals
- Success rate = correct / completed × 100
- Average reaction time = mean of successful reaction times (N/A if none)

## Timer Behavior

`RoundTimer` uses monotonic time. Paused intervals are excluded from elapsed active time. Timeout fires once per round. Resume uses a short readiness countdown that does not consume remaining round duration.

## Reaction Capture

- Requires explicit consent
- Saves cropped face JPEGs under `storage/captures/session_<uuid>/`
- Success captures the validation frame; timeout uses the best in-round target-score frame when available
- No raw video; overlays excluded by default

## Result Categories

Terminal round statuses are mutually exclusive: `CORRECT`, `TIMEOUT`, `ABORTED`.

For timeouts, `failure_reason` records the last validation condition (`incorrect_expression`, `insufficient_score`, `no_face`, `ambiguous`, …).
