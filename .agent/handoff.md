# Handoff — resume here

## One-paragraph context
`open-cytomat-plus` drives a Cytomat 2 Lin plate hotel over a serial port
(`<COM_PORT>`) and integrates an external FOC48 imager. Earlier this session
four scripts were added under `test/` (FOC48 flow, auto-store watcher with
`slots.db` booking ledger, ASCII stacker view, physical inventory). The
watcher was verified live (plates booked in slots 003/004/005) and stopped.
The current work stream is the **SiLA 2 interface** in `sila2_server/`:
complete feature definition `CytomatPlateHotel`, hardware adapter with serial
lock + simulator, and 20 offline tests (all green). Generating the gRPC
package is the next step and requires a working Python 3.10–3.13 venv — every
existing venv on the machine is broken.

## Open files first
1. `sila2_server/README.md` — status matrix, codegen workflow, error mapping
2. `sila2_server/cytomat_sila/adapter.py` — operations + ledger booking
3. `sila2_server/cytomat_sila/transport.py` — serial link + FakeTransport
4. `sila2_server/feature_definitions/CytomatPlateHotel.sila.xml` — the FDL
5. `test/auto_store.py` + `test/inventory.py` — hardware behaviours re-used
6. `.agent/context/hardware-protocol.md` — bench-verified device quirks

## Next concrete steps (in order)
1. **Generate the SiLA package** in a fresh venv:
   `python -m venv .venv-sila && pip install "sila2[codegen]" pyserial typer pyyaml cerberus`
   then `sila2-codegen new-package feature_definitions/CytomatPlateHotel.sila.xml -n cytomat_plate_hotel -o build`
   and copy the impl template from `cytomat_sila/feature_implementations/`.
2. **SQLite ledger**: implement the `Ledger` protocol over
   `%ProgramData%\Cytomat\slots.db` (same schema as `cytomat_plus.db`) so
   bookings survive restarts.
3. **Free the COM port** if testing against hardware (re-plug FTDI adapter;
   one process per port). Run `test/inventory.py --slots 2-11` first to learn
   the physical state, then reconcile the DB (`--reset-db` / `--book`).
4. **Fix FOC48** (`run_foc` silent failure) — see decisions D6.
5. **Fix stale imports** (`cytomat.parameters`, `cytomat.convert_steps`,
   `cytomat.scripts`) so scripts can drop their `sys.modules` shims.
6. Keep `.agent/` updated: it is tracked in Git (commit 20fcb8f) and contains
   the repo landscape (GitHub smartlab-network/*, GitLab SiLA2/sila_base,
   gitlab.com/opensourcelab).

## Reproduction / verification commands
```bat
:: offline (no hardware)
python -m py_compile src/cytomat_plus/*.py test/*.py
python test/run_foc_from_transfer.py --dry-run --resume-from-handler
python test/stacker_view.py

:: SiLA 2 adapter (offline)
cd sila2_server
python run_tests.py                              :: 20 tests -> unit_out.txt, exit 0
python dev_dryrun.py                             :: simulated store/inventory demo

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
