# Security policy

## Reporting issues

If you discover a security vulnerability in Reaction Paper, please open a **private** report with the maintainers of the repository or distribution you built from. Include steps to reproduce, affected version, and impact.

We do not operate a live service; most issues will be local file permissions, dependency CVEs, or unsafe path handling.

## Threat model (high level)

- **Single-user / LAN party game** — no admin console, no remote gameplay authority, no server-side session store.
- **Sensitive data** — consented face crops, local PDFs, SQLite match history.
- **Untrusted input** — report metadata JSON, user-selected export paths, environment paths.

## Safe defaults

- Capture and PDF face embeds are **consent-gated**.
- Managed deletes use `src/utils/path_sandbox.py` so cleanup cannot escape configured storage roots via `..` or symlink tricks in metadata.
- SQL uses parameterized queries (`sqlite3` placeholders) in repositories.
- No `shell=True` subprocesses, no `eval()`, and no `pickle.loads()` on untrusted paths in application source.

## Dependency hygiene

Run before release:

```bash
python -m pip check
```

Optionally:

```bash
python -m pip install pip-audit
pip-audit
```

### Last dependency check (2026-12-01)

- `python -m pip check` — **no broken requirements** in the development environment used for this release.
- `pip-audit` — reported known advisories for **pytest 8.4.2** (fix version 9.0.3). Runtime app dependencies did not surface additional issues in that scan; re-run `pip-audit` after changing `pyproject.toml` pins.

## Path and storage practices

- Resolve paths with `Path.resolve()` before delete.
- Keep writes under `storage/` (development) or XDG data dirs (production `user_data` mode).
- Do not load report `pdf_path` from JSON without sandbox validation.

## Embeddings and cloud

Expression matching uses on-device models (e.g. MediaPipe landmarks). Do not enable undocumented cloud hooks; stock builds do not send frames off-device.