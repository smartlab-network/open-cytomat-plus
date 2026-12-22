# Decisions log (chronological) — session 2026-12-21/22

## D1. Session scripts talk to the PSS via a raw telegram link, not via `cytomat.SerialPort`
**Why:** the source tree's `cytomat_plus` modules fail to import
(`cytomat.parameters` / `cytomat.scripts` no longer exist in open-cytomat main),
and `SerialPort` raises "unread bytes" after `ch:sc` queries. A 30-line
`Link.q()` (write `cmd\r`, read until `\r`, drain input buffer) is stable.
**Trade-off:** we lose the library's error-code mapping; scripts parse `ok/er`
strings themselves. **Open:** fix the imports and return to the library.

## D2. `slots.db` is the single source of truth for slot occupancy
**Why:** the device cannot report per-slot occupancy. `ch:sc` returns `sc -`
even for occupied slots (verified), and the PSS has no "slot occupied" error,
so a wrong guess physically forces a plate into an occupied slot.
**History:** a first version synced the DB *from* the probe (including clearing
occupancy) — that erased a fresh booking and the next plate went into the same
slot again, causing a latched Critical error (`be FF`). Never clear occupancy
from probe results; only add bookings when a plate is introduced.
**Trade-off:** the DB can drift from reality if plates are moved manually —
mitigation: `test/inventory.py` (physical check via shovel sensor) and
`--reset-db` / `--book` options in `test/auto_store.py`.

## D3. Book-before-move reservation
`auto_store.py` writes `Occupied=1, AssignedPlatePlateId=RESERVED_<slot>_<ts>`
**before** sending `mv:ts`, finalizes with the read-back barcode (or
`AUTO_<ts>`) after the transfer station is confirmed empty, and rolls the
booking back only when the command was explicitly rejected (`er ...`, nothing
moved). Single status reads right after a move are unreliable (lagging bits) —
confirm by polling.

## D4. Shovel sensor as the inventory oracle
`mv:sw NNN` + `ch:bs` bit 0x10 is the only reliable "is there a plate"
test on this unit. `inventory.py` uses it and always puts the plate back with
`mv:ws NNN`, verifying the shovel is empty again; it aborts if a put-back
fails.

## D5. Slot layout and limits (user-confirmed)
Camera/FOC48 station = slot 001; storage range = slots 002-011; stacker range
the unit actually accepts = 001-021 (022+ → `er 05 UnknownSlotNumber`).
Storage position 2 in the user's wording = slot 002.

## D6. FOC48 integration stays a thin shell-out (for now)
`PlateHandlerPlus.run_foc` runs `C:/labhub/Import/FOC48.bat <plate>` with
`subprocess.run(..., shell=True, timeout=180)` and only catches timeouts — a
missing `.bat` is reported as success ("done"). The wrapper is currently
absent on the machine. **Open:** recreate the `.bat` (wrapper around the
imager exe; CLI contract unknown — the imager is an MFC GUI app) or call the
exe directly and check the return code.

## D7. Error recovery procedure (used once)
Interrupted manual runs left `ch:be = FF` (Critical) latched; new commands
would be refused. Cleared with the documented maintenance telegram `rs:be`
(→ `ok`, then `bs 00 / be 00`). Root cause of FF not confirmed — the theory is
the aborted double-store (plate forced into an occupied slot).

## D8. One instance only
Two watcher/GUI processes cannot share the COM port ("Access is denied").
Force-killing a holder can leave the FTDI adapter locked until re-plugged;
the program should be stopped politely (Ctrl+C) whenever possible.

## D9. SiLA 2: adapter-first, generator-based, no hand-written gRPC
**Why:** the existing sila2 servers (`sila2-cytomat`, `sila2-cytomat-plus`)
prove the `sila2-codegen` workflow; hand-writing protobuf/gRPC glue would
diverge from it. The hardware adapter (`cytomat_sila`) deliberately imports
**no** `sila2` modules so it is unit-testable offline with a simulated
transport and reusable by future interfaces (REST, scripts).
**Status:** feature FDL + adapter + 20 offline tests complete; the generated
package is pending because every local venv is broken (no working sila2
runtime). Generation command and wiring documented in `sila2_server/README.md`.
**Trade-off:** the observable `Inventory` iterator can only be finalized after
generation; the adapter exposes the progress callback it needs.

## D10. Repository landscape checked before borrowing code
GitHub: `smartlab-network/open-cytomat` (base), `smartlab-network/sila2-cytomat`,
`Tiagomey/sila2-cytomat-plus` are the real references. GitLab
`opensourcelab` (OpenLab, University Greifswald) was enumerated via its public
API and contains only pythonLab-family projects - **no Cytomat driver**.
Schema authority: `gitlab.com/SiLA2/sila_base`.

## Open questions
1. What exactly happened physically at the aborted double-store (are two
   plates stacked in a slot)? → `test/inventory.py` answers it.
2. Can the barcode reader ever read stored plates (`se:c1` / different
   plates)? If yes, occupancy could be cross-checked.
3. Root cause of `be FF`; does the PSS log it anywhere accessible?
4. Best long-term replacement for the stale `cytomat.parameters` /
   `cytomat.scripts` imports (fix imports vs. re-add modules).
5. SiLA 2: single feature vs. splitting measurement (FOC48) into its own
   feature; SQLite ledger vs. in-memory; enable LockController/auth for
   multi-client use?
