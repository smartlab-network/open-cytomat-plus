# .agent — portable session context bundle

Snapshot of the working session on `open-cytomat-plus`, so work can resume on
another machine with the same technical context.

## Contents
| Path | Purpose |
| --- | --- |
| `README.md` | restore + resume instructions (this file) |
| `state.json` | machine-readable snapshot: git state, repositories, task, blockers |
| `context/architecture.md` | how `open-cytomat-plus` extends `open-cytomat` + SiLA 2 layer |
| `context/hardware-protocol.md` | Cytomat serial telegrams + observed device behavior |
| `decisions.md` | decision log (what was tried, why, trade-offs) |
| `handoff.md` | "resume here": next steps, files to open, commands |
| `artifacts/git-status-and-diff-summary.txt` | compact repo / diff summary |

Read order on a new machine: `handoff.md` → `state.json` → `decisions.md` →
`context/*.md`.

## Repositories & external references (refreshed 2026-12-22)
GitHub (smartlab-network unless noted):
- **open-cytomat-plus** — this repo (driver+GUI, session scripts, `sila2_server/`)
- **open-cytomat** — base library (`umg` branch): serial transport, plate handler, status/error parsing
- **sila2-cytomat** — reference SiLA 2 server for the base driver; contains the only local `sila2` 0.12.2 install + `sila2-codegen`
- **Tiagomey/sila2-cytomat-plus** — reference SiLA 2 server for the plus driver (feature XML + generated package)

GitLab:
- **gitlab.com/SiLA2/sila_base** — official SiLA 2 schemas (`FeatureDefinition.xsd`)
- **gitlab.com/opensourcelab** — OpenLab group (University Greifswald). Public projects only: pythonlaborchestrator, gitlab-profile, laborchestrator, pythonlabscheduler, pythonLab (verified via `/api/v4/groups/opensourcelab/projects`; **no Cytomat driver there**)

## SiLA 2 subproject (`sila2_server/`)
Feature `CytomatPlateHotel` (9 commands, 9 properties, 11 DefinedExecutionErrors),
hardware adapter (`cytomat_sila/`: transport with RLock + simulator, actuator-free
unit tests), generation workflow via `sila2-codegen new-package … -n … -o …`.
Status: adapter + tests complete (20/20 offline); generated gRPC package pending a
working Python 3.10–3.13 venv (all local venvs are broken). Details:
`sila2_server/README.md`.

## Restore on a new machine
1. Clone this repository, check out `main` @ the commit from `state.json`
   (`20fcb8f` at refresh time — always take the current value from `state.json`).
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
cd sila2_server && python run_tests.py     :: 20 offline adapter/simulator tests (expect exit 0)
python sila2_server/dev_dryrun.py          :: simulated store/inventory demo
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
