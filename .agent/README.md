# .agent — portable session context bundle

Snapshot of the working session on `open-cytomat-plus`, so work can resume on
another machine with the same technical context.

## Contents
| Path | Purpose |
| --- | --- |
| `README.md` | restore + resume instructions (this file) |
| `state.json` | machine-readable snapshot: git state, active task, blockers |
| `context/architecture.md` | how `open-cytomat-plus` extends `open-cytomat` |
| `context/hardware-protocol.md` | Cytomat serial telegrams + observed device behavior |
| `decisions.md` | decision log (what was tried, why, trade-offs) |
| `handoff.md` | "resume here": next steps, files to open, commands |
| `artifacts/git-status-and-diff-summary.txt` | compact repo / diff summary |

Read order on a new machine: `handoff.md` → `state.json` → `decisions.md` →
`context/*.md`.

## Restore on a new machine
1. Clone this repository, check out `main` @ the commit from `state.json`
   (`c72a94b` at snapshot time).
2. Clone the sibling base library `open-cytomat` (branch `umg`) next to it —
   test scripts add its `src` folder to `sys.path`.
3. Python ≥ 3.10 with `pyserial` (verified with Python 3.14.10 + pyserial 3.5).
   The in-repo `.venv/` is **broken** (its `pyvenv.cfg` points at a Windows
   Store Python that no longer exists) — create a fresh venv or use a
   system/conda interpreter.
4. Hardware config (never commit real values): `%ProgramData%\Cytomat\config.json`
   and `%ProgramData%\Cytomat\slots.db` (paths hardcoded in the source).
   Set `COM_port` to your local `<COM_PORT>`. `post_install()` (called from
   `src/run_gui.py`) creates the folder and seeds `slots.db` if missing.
5. The serial port must be free — only one process can hold a COM port. Stop
   any GUI / watcher before starting a script.

## Verification checklist (offline, no hardware)
```bat
python -m py_compile src/cytomat_plus/*.py test/*.py
python test/run_foc_from_transfer.py --dry-run --resume-from-handler   :: planned steps only
python test/stacker_view.py                                            :: DB-driven ASCII view
```
`pyproject.toml` declares `pytest`/`mypy` but `test/` holds ad-hoc hardware
scripts, not pytest test-cases. There is no CI check script.

## Verification checklist (with hardware)
- `ch:bs` → `bs 00` (idle), `ch:be` → `be 00` (no error latched)
- `python test/stacker_view.py --live` (read-only; needs the port free)
- `python test/inventory.py --slots 2-11` (moves the handler; see handoff)

## Session scripts added (untracked at snapshot time)
- `test/run_foc_from_transfer.py` — transfer → camera → FOC48 → storage flow
- `test/auto_store.py` — watcher: store every arriving plate into the lowest
  DB-free slot (2–11), DB booking ledger via `cytomat_plus.db.DB`
- `test/stacker_view.py` — ASCII stacker view (DB or live probe)
- `test/inventory.py` — physical inventory by picking each slot and checking
  the shovel sensor

## Git tracking
Verified at snapshot time: `.agent/` is **untracked and NOT ignored**
(`git check-ignore -v .agent/README.md` → no match, `git status` shows
`?? .agent/`). To track the bundle in Git, simply:

```bat
git add .agent/
git commit -m "Add .agent session context bundle"
```

Recommendation: **track it** — it is text-only and sanitized; exclude it from
release artifacts (or via `export-ignore`) instead of ignoring it. Some
repository templates contain a `.agent/` ignore entry — re-verify with
`git check-ignore -v .agent/README.md` if the folder does not show up in
`git status`.

Note: the repository `.gitignore` contains a generic `artifacts/` rule
(line 63). A negation for `.agent/artifacts/` was added to `.gitignore` so the
artifact files in this bundle are tracked.

## Sanitization
No COM port numbers, device/USB serial numbers, credentials, tokens, plate
barcodes or hostnames are stored here. Placeholders used: `<COM_PORT>`,
`<DEVICE_ID>`, `<PLATE_ID>`, `<USERPROFILE>`.
