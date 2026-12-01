# UAT — Core Loop (Home → Setup → Game → Results)

Manual checklist for Reaction Paper v1.1+ after the Core Loop Polish Pass.

## Preconditions

- Webcam available; run from project root: `python main.py`
- Consent checkbox defaults **on** when reaction capture is enabled
- `SHOW_DEBUG_PANEL=false` (clean gameplay HUD)
- BGM: `ENABLE_BACKGROUND_MUSIC=true`, `MUSIC_START_OFFSET_MS=0`, track at `assets/music/witch_doctor.mp3`

## Checklist

### Home

- [ ] Brand name / logo reads as the hero (not buried under a button stack)
- [ ] **Play Single Player** is the primary CTA; Multiplayer / utilities are secondary
- [ ] Settings / How to Play / Exit still work

### Setup

- [ ] Name field + three difficulty cards (Easy / Normal / Hard) are clear
- [ ] Consent checkbox is checked by default (when capture enabled)
- [ ] Start Game begins a session with the chosen difficulty

### Gameplay (Hard recommended)

- [ ] Completes **12** Hard rounds without freeze or crash
- [ ] Webcam is the dominant surface; challenge + score are side rails
- [ ] Debug Detected/Target/FPS text is **not** burned into the webcam (unless debug enabled)
- [ ] **SCREAM** can succeed with a clear open-mouth expression (threshold ≤ 0.55)
- [ ] Success / Failed overlays appear briefly then advance to the next round
- [ ] Pause only works mid-round; Restart from pause returns to countdown without error
- [ ] BGM starts from the beginning at an audible level
- [ ] Closing the window mid-game still writes a session JSON for finished rounds

### Results

- [ ] Hero score and summary match the session
- [ ] Capture gallery shows photos when consent was on (not all “No capture”)
- [ ] Preview Report / Download (Save As `Face_Reaction_*.pdf`) work when PDF export is enabled
- [ ] Play Again / Main Menu / Exit work

### AI Test (smoke)

- [ ] AI Testing Dashboard can still enable debug-style feedback when desired via settings

## Sign-off

| Tester | Date | Pass? | Notes |
|--------|------|-------|-------|
|        |      |       |       |
