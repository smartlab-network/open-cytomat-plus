# Handoff — resume here

## One-paragraph context
`open-cytomat-plus` drives a Cytomat 2 Lin plate hotel over a serial port
(`<COM_PORT>`) and integrates an external FOC48 imager. This session added
four standalone scripts under `test/` (untracked): `run_foc_from_transfer.py`
(full transfer→camera→FOC48→storage flow), `auto_store.py` (watcher that
stores plates arriving at the transfer station into the lowest DB-free storage
slot, with `slots.db` as booking ledger), `stacker_view.py` (ASCII slot view)
and `inventory.py` (physical inventory via the shovel sensor). The watcher was
verified live (plates stored in slots 003/004/005 with DB bookings) and then
stopped at the user's request. The COM port is currently locked by the system
(FTDI handle not released after the force-kill).

## Open files first
1. `src/cytomat_plus/plate_handler_plus.py` — high-level moves + `run_foc`
2. `src/cytomat_plus/db.py` — slot/plate ledger API used by the watcher
3. `test/auto_store.py` — watcher (Link, Status, DB booking logic)
4. `test/inventory.py` — physical occupancy check
5. `src/cytomat_plus/cytomat_plus.py` — `execute()` semantics and the
   `wait_until_not_busy` override worth knowing before changing flows

## Next concrete steps (in order)
1. **Free the COM port**: re-plug the USB serial adapter (or admin:
   `pnputil /restart-device <instance-id>`). Confirm with a read-only
   `Serial('<COM_PORT>')` open.
2. **Determine real occupancy**: `python test/inventory.py --slots 2-11`.
   It picks each plate and puts it back — expect no state change.
   - Expected: `slot 002 occupied` (from the 18:27 booking), 003/004/005
     occupied, 006-011 unoccupied.
   - If slot 002 shows two stacked plates (pick works but the slot still
     reports occupied afterwards is NOT detectable this way — check visually).
3. **Reconcile the DB with reality**: `auto_store.py --reset-db` and
   `--book <slot>` for every physically occupied slot (or leave the existing
   bookings if inventory matches them).
4. **Fix FOC48**: recreate the `.bat` wrapper or change `run_foc`
   (`check=True`, list argv, `shell=False`). See decisions D6.
5. **Fix stale imports** (`cytomat.parameters`, `cytomat.convert_steps`,
   `cytomat.scripts`) so the session scripts can drop their `sys.modules`
   shims. See context/architecture.md §"Key diffs".
6. Decide whether `.agent/` is tracked in Git (see README "Git tracking").

## Reproduction / verification commands
```bat
:: offline (no hardware)
python -m py_compile src/cytomat_plus/*.py test/*.py
python test/run_foc_from_transfer.py --dry-run --resume-from-handler
python test/stacker_view.py

:: live (port free)
python test/auto_store.py --once --no-store      :: print DB state, no moves
python test/stacker_view.py --live               :: barcode probe per slot
python test/inventory.py --slots 2-11            :: picks + puts back
```

## Expected vs actual behavior (known quirks)
| Situation | Expected | Actual / observed |
| --- | --- | --- |
| `mv:*` sent <3 s after the previous one finished | accepted | `er 01 DeviceBusy` — wait/settle/retry |
| `ch:sc NNN` on an occupied slot | barcode | `sc -` (useless for occupancy) |
| `mv:ts` into an occupied slot | rejected | **accepted** — plate is forced in; software must prevent it |
| `run_foc` with missing `FOC48.bat` | error | prints "done", rc ignored |
| `import cytomat_plus.plate_handler_plus` (fresh checkout) | works | `ModuleNotFoundError: cytomat.parameters` |
| single `ch:bs` right after a move | final state | stale bits possible — poll |
| second simultaneous script run | works | `Access is denied` on the COM port |

## Safety rules for the next agent
- Never send `mv:ws`/`mv:ts` to a slot the ledger marks occupied.
- Never clear ledger occupancy automatically from probe data.
- Always verify the shovel is empty before starting a store/inventory run.
- Stop processes politely (Ctrl+C); force-kill risks a locked COM port.
