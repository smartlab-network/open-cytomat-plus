# sila2_server — SiLA 2 interface for open-cytomat-plus

A SiLA 2 server wrapping the local Cytomat (Linear) driver. The hardware
adapter (`cytomat_sila/`) is fully implemented and unit-tested offline; the
gRPC/SiLA layer is scaffolded around the `sila2-codegen` tool and the
conventions proven in `sila2-cytomat-plus`.

| Path | Status |
| --- | --- |
| `feature_definitions/CytomatPlateHotel.sila.xml` | complete FDL (9 commands, 9 properties, 11 DefinedExecutionErrors) |
| `cytomat_sila/transport.py` | SerialTransport (pyserial, RLock) + FakeTransport (simulator) |
| `cytomat_sila/adapter.py` | CytomatDevice: lifecycle, moves, store/eject, inventory, ledger |
| `cytomat_sila/errors.py` | adapter errors mapped 1:1 to DefinedExecutionErrors |
| `cytomat_sila/config.py` | port resolution (env → yaml → `%ProgramData%\Cytomat\config.json`) |
| `cytomat_sila/feature_implementations/*_template.py` | servicer template to copy into the generated package |
| `tests/` | 20 offline tests (unittest), all passing |
| `dev_dryrun.py` | runnable demo against the fake device |
| `run_tests.py` | writes `unit_out.txt`, exit code = pass/fail |

## Verified environment facts (2026-12)
- `sila2` 0.12.2 + `sila2-codegen` CLI exist **only** inside the
  `sila2-cytomat` venv (`sila2/code_generator/__main__.py`,
  entry point `sila2-codegen = sila2.code_generator.__main__:main`).
  Codegen needs the `sila2[codegen]` extras (black, isort, jinja2, typer).
- **All local venvs are broken** (`pyvenv.cfg` points at a Windows Store Python
  that no longer exists), so neither the generator nor a sila2 server can be
  executed on this machine as-is. Use a fresh Python 3.10–3.13 venv.
- The GitLab group `opensourcelab` (OpenLab, University Greifswald) publicly
  contains only `pythonlaborchestrator`, `gitlab-profile`, `laborchestrator`,
  `pythonlabscheduler`, `pythonLab` — **no Cytomat driver**. The local
  `sila2-cytomat` / `sila2-cytomat-plus` repos (GitHub) are the references.

## Generate the SiLA package (verified CLI flags)
```bat
:: in a fresh env:  pip install "sila2[codegen]" pyserial typer pyyaml cerberus
sila2-codegen new-package feature_definitions/CytomatPlateHotel.sila.xml ^
    -n cytomat_plate_hotel -o build
```
`new-package` arguments verified from `sila2/code_generator/__main__.py`:
`feature_definitions...`, `-n/--package-name` (required), `-o/--output-directory`,
`--overwrite`, `--generate-main/--no-generate-main`, `--git`, `--lock-controller`,
`--auth-features`; plus `add-features <files> -d <package_directory>`.

Then wire the servicer:
1. Create the device in the generated `server.py`:
   ```python
   from cytomat_sila.adapter import CytomatDevice
   from cytomat_sila.transport import SerialTransport
   self.device = CytomatDevice(SerialTransport(cfg_port), ledger=SqliteLedger(...))
   ```
2. Copy `cytomat_sila/feature_implementations/cytomatplatehotel_impl_template.py`
   into the generated `feature_implementations/` and adapt the generated
   import/response class names (they follow the FDL identifiers).
3. Run the generated entry point with a TLS certificate; keep
   `discovery: false` unless multicast is safe in your network.

## Configuration
`config.example.yaml` shows all keys. Serial port resolution order:
`CYTOMAT_COM_PORT` env → `comport` in the server yaml → `COM_port` in
`%ProgramData%\Cytomat\config.json`. **No COM port, serial number or host name
is hardcoded in code, XML or tests** (tests use the simulator only).

## Hardware safety
- One process per COM port; stop the GUI/watcher before starting the server.
- `StoreTransferPlateToSlot` refuses slots booked as occupied — the PSS itself
  has no slot-occupancy error and would force a second plate in.
- `ProbeSlot`/`Inventory` physically pick and put back plates (~20–40 s/slot);
  a failed put-back raises `PlateNotReturned` and stops the inventory.
- All operations serialize on one RLock (the PSS is a single-command state
  machine); `er 01 DeviceBusy` is retried `retries` times with the configured
  settle time.

## Feature → adapter mapping
| SiLA element | Adapter call | Telegram |
| --- | --- | --- |
| Command `Initialize` | `initialize()` | `ll:in` |
| Command `ResetErrors` | `reset_errors()` | `rs:be` + `ch:be` |
| Command `StoreTransferPlateToSlot` | `store_transfer_plate()` | `mv:ts NNN` (+ booking) |
| Command `EjectSlotToTransfer` | `eject_slot_to_transfer()` | `mv:st NNN` |
| Command `MoveTransferToHandler` | `move_transfer_to_handler()` | `mv:tw` |
| Command `MoveHandlerToSlot` | `move_handler_to_slot()` | `mv:ws NNN` |
| Command `MoveSlotToHandler` | `move_slot_to_handler()` | `mv:sw NNN` |
| Command `ProbeSlot` | `probe_slot_occupancy()` | `mv:sw` + shovel bit + `mv:ws` |
| Command `Inventory` (observable) | `inventory(slots, progress)` | repeated probe |
| Property `Status` / `Busy` / `ErrorState` / `*Occupied` | `status()`, `error_code()` | `ch:bs`, `ch:be` |
| Property `Temperature(Setpoint)` / `CO2` | `temperature()`, `co2()` | `ch:it`, `ch:ic` |
| Property `SlotOccupancy` | ledger snapshot | (booking ledger) |

## Error mapping
| Adapter exception | PSS 'er' code | DefinedExecutionError |
| --- | --- | --- |
| `DeviceBusyError` | 01 | `DeviceBusy` (retried first) |
| `UnknownCommandError` | 02 | `CommandRejected` |
| `InvalidTelegramError` | 03 / 04 | `CommandRejected` |
| `UnknownSlotError` | 05 | `UnknownSlot` |
| `InvalidStateError` | 11/12/21/22 | `InvalidDeviceState` |
| `TransferStationEmptyError` | 31 | `TransferStationEmpty` |
| `TransferStationOccupiedError` | 32 | `TransferStationOccupied` |
| `DoorError` | 41/42 | `InvalidDeviceState` |
| `NotAuthorizedError` | 51/52 | `CommandRejected` |
| `SerialTimeoutError` | – | `SerialCommunicationError` |
| `ProcedureTimeoutError` | – | `ProcedureTimeout` |
| `PlateNotReturnedError` | – | `PlateNotReturned` |
| `SlotOccupiedError` | (software guard) | `SlotOccupied` |

## Tests
```bat
cd sila2_server
python run_tests.py          :: 20 tests -> unit_out.txt, exit code 0 = OK
python dev_dryrun.py         :: simulated store/inventory demo
```
Covered: status bit parsing, CR framing, busy retry (`er 01`), unknown slot
(`er 05`), occupied-slot guard, rejected-store rollback, store success +
barcode read-back, eject, inventory pick/report/put-back, put-back failure,
procedure timeout, 20-thread concurrent status access.

## Deliberate gaps (do not fake these)
1. The generated gRPC package does not exist yet — it must be produced by
   `sila2-codegen` in a working Python 3.10–3.13 environment (see above).
2. `Inventory` observable-command iterator + IntermediateResponse calls cannot
   be written validly until the generated base classes are present; the
   adapter side (progress callback) is ready.
3. A SQLite `Ledger` implementation over `%ProgramData%\Cytomat\slots.db`
   (same schema as `cytomat_plus.db`) is not included; `InMemoryLedger` and the
   `Ledger` protocol are in place for it.
4. TLS certificate generation helper is not included; generate certs with
   `openssl req -x509 -newkey rsa:2048 ...` or the helper in `sila2-cytomat`
   (`genCerts` entry point).

## Provenance
- `[VERIFIED-LOCAL]` FDL conventions, server/impl pattern, codegen CLI and
  sila2 version were read from `sila2-cytomat` (+plus) and the installed
  `sila2` package in this workspace.
- `[VERIFIED-LOCAL]` telegram semantics and device quirks come from
  `open-cytomat` sources and the bench sessions summarised in
  `../.agent/context/hardware-protocol.md`.
- `[VERIFIED-REMOTE]` GitLab group contents via
  `https://gitlab.com/api/v4/groups/opensourcelab/projects`.
- `[ASSUMPTION]` slot 1 = camera, 2–11 = storage is user-confirmed
  configuration, not a device-reported fact.
