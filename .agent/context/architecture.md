# Architecture: open-cytomat-plus on top of open-cytomat

## Two repositories
- **open-cytomat** (`src/cytomat/`) — base library for the Cytomat 2 Lin
  plate shuttle: `Cytomat`, `SerialPort`, `PlateHandler`, `BarcodeScanner`,
  `ClimateController`, `MaintenanceController`, `ShakerController`,
  `status.py` (bit-decoding NamedTuples/enums), `errors.py` (device error
  mapping).
- **open-cytomat-plus** (`src/cytomat_plus/`) — incubator/workflow layer and
  GUI:
  - `cytomat_plus.py` — `CytomatPlus(Cytomat)`; adds `DB` and
    `PlateHandlerPlus`; `execute(list_of_lambdas, timeout)` runs a command
    list with busy-waits; `wait_until_not_busy()` override polls
    `command_executed_device_busy`.
  - `plate_handler_plus.py` — `PlateHandlerPlus(PlateHandler)`; command lists
    for media change, measurement round-trips, and `run_foc(plate)` which
    shells out to `C:/labhub/Import/FOC48.bat <plate>` (external imager).
  - `db.py` — SQLite ledger (`slots.db`): tables `Slots`, `Plates`,
    `PlateActions`; API: `assigne_plate`, `update_occupied`, `delete_plate`,
    `get_rows_role_dict`, `get_slots`, `insert_new_row`, `clear_entire_table`.
  - `cytomat_gui_v2.py` + `manager_settings.py` + `manage_settings/*` —
    tkinter GUI (one row per slot, register/insert/eject/media-change/FOC48
    buttons), settings window (theme, slots, config file editor).
  - `scripts/` — `setup_cytomat_plus.post_install()` (creates
    `%ProgramData%\Cytomat`, seeds `slots.db`), `create_db.py` (schema).
  - `src/run_gui.py` — GUI entrypoint; `src/run_gui.spec` + `src/dist/run_gui.exe`
    — PyInstaller bundle used on the lab PC.

## Transport / framing layer
- `cytomat/serial_port.py`: one lock-guarded `pyserial` handle.
  - `issue_status_command(cmd)`: writes `<cmd>\r`, reads until `\r`, strips
    and validates the echoed prefix (e.g. `ch:bs` → response `bs XX`).
    Raises `SerialCommunicationError` if bytes are already waiting in the
    input buffer ("unread bytes").
  - `issue_action_command(cmd)`: same framing; `ok XX` → `PlateShuttleSystemStatus`;
    `er XX` → raises the mapped exception from `cytomat/errors.py`.
- No checksum/BCC is used by the library (see hardware-protocol.md).

## Entrypoints
- GUI: `python src/run_gui.py` (or the prebuilt `src/dist/run_gui.exe`).
- pyproject declares only the `post_install` poetry script.
- Everything else is ad-hoc scripts under `test/` plus the session scripts
  listed in `.agent/README.md`.

## Key diffs / integration gaps (important)
1. **Stale imports in the current source tree**: `plate_handler_plus.py`
   imports `cytomat.parameters` and `cytomat.convert_steps`, and
   `scripts/setup_cytomat_plus.py` imports `cytomat.scripts.setup_cytomat`.
   Those modules were **removed from open-cytomat main** (commits
   `e67d88c`/`a314800` "swapped scripts/parameters to open-cytomat-plus") and
   only exist inside older installed `cytomat_plus` packages, so a fresh
   checkout raises `ModuleNotFoundError`. The session scripts work around this
   with a tiny `sys.modules` shim (see `test/auto_store.py` and
   `test/run_foc_from_transfer.py`). Real fix: import from `cytomat_plus.*`
   or restore the modules.
2. **Slot model**: `Slots` rows carry `Role` (0 = storage, 1 = reserved),
   `Occupied`, `AssignedPlatePlateId`, `CurrentPlateId`. The GUI lists
   role-0 rows; the DB FK constraints are not enforced by SQLite by default.
3. **Measurement**: `run_foc` calls the external Windows imager via a `.bat`;
   the PSS is not involved. Failure mode: missing `.bat` → `subprocess.run`
   returns rc=1, no exception, `run_foc` prints "done" (silent success).
4. **DB path** is hardcoded in the library: `%ProgramData%\Cytomat\slots.db`
   (+ `config.json` with `<COM_PORT>`, slots, steps/mm).
