# Multiplayer Game Rules (Phase 5)

Local competitive multiplayer on a **shared webcam**. All active players receive the same facial challenge each round.

## Modes

### Reaction Race (default)

- Fixed round count from difficulty (Easy 4 / Normal 8 / Hard 12)
- Shared round timer; fastest success does **not** end the round
- Points: 100 base + speed bonus + streak bonus (+25 every 3 correct)
- Winner: highest score, then most correct, then fastest average successful reaction time; otherwise joint winners

### Reaction Survival

- Starting lives (default 3)
- Fail/timeout deducts a life; 0 lives → eliminated
- Progressive duration reduction every N rounds when enabled (clamped to minimum)
- Winner: sole survivor, or survival ranking after max rounds / simultaneous elimination

## Timing

- Shared pre-match countdown, then GO
- Shared monotonic round clock with pause/recovery freeze
- Reaction time = validation timestamp − round start − paused duration

## Fair play

- No scoring before GO, after timeout, during pause, or during tracking ambiguity
- Neutral reset when enabled
- Invalidated rounds roll back provisional scores/lives and restart or return per config

## Ranking consistency

Live scoreboard, round results, winner screen, history, and PDFs use the same ranking module.
