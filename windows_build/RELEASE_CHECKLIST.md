# Windows release checklist

- [ ] Version from `src.core.version` matches release tag
- [ ] `setup.ps1` succeeded on Windows x64 / Python 3.11
- [ ] `pytest` freeze regression + suite passed (or skip recorded)
- [ ] Onedir build produced `ReactionPaper.exe` PE AMD64
- [ ] `--self-test` smoke passed
- [ ] Music excluded unless redistribution authorized
- [ ] Model bundled and loads
- [ ] ZIP + `SHA256SUMS.txt` + `BUILD_REPORT.txt` present
- [ ] Optional installer preserves `%LOCALAPPDATA%\ReactionPaper`
- [ ] Manual Hard × 12 on a physical Windows webcam machine
- [ ] No private `.env`, captures, or user PDFs in the archive
- [ ] Binary marked **unsigned** unless signing completed

## Evidence status values

Use only: `PASS` / `FAIL` / `BLOCKED` / `NOT TESTED`

Do not claim physical webcam testing from GitHub-hosted runners alone.
