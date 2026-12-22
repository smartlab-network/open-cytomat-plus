"""
run_foc_from_transfer.py

Takes the plate that is currently sitting on the transfer station, moves it to
the camera station, runs a FOC48 measurement and finally stores the plate at
storage position 2 (stacker 2).

Slot layout (current setup / firmware):
    - left stacker  = slots 1-21
    - right stacker ("stacker 2") = slots 22-42
    - stacker 2 positions 2-11 -> cytomat slots 22-31 (position n -> slot 20 + n)
    => "storage position 2" = slot 22
    - camera / FOC48 measurement station = slot 1

Sequence sent to the Cytomat:
    1. mv:tw          take plate from transfer station onto the handler
    2. mv:ws 001      move plate to the camera station (slot 1)
    3. FOC48.bat <plate_id>   run the FOC48 measurement (PC side, via PlateHandlerPlus.run_foc)
    4. mv:sw 001      take plate back from the camera slot onto the handler
    5. mv:ws 002      store the plate at storage position 2 (slot 2)

Usage:
    python run_foc_from_transfer.py [<plate_id>] [--dry-run] [--allow-missing-foc48] [--resume-from-handler]
    (if no plate_id is given, DEFAULT_PLATE_ID below is used)
    --resume-from-handler: skip the transfer-station pickup (plate already on the shovel)

Example:
    python run_foc_from_transfer.py 20261215a
    python run_foc_from_transfer.py 20261215a --dry-run     # only print the planned steps
"""

import json
import os
import sys
import time
import types
from pathlib import Path

# --- repo layout: same path setup as the other scripts in test/ --------------
sys.path.insert(0, "C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1, "C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

CONFIG_DIR = Path(r"C:/ProgramData/Cytomat")
FOC48_BAT = r"C:\labhub\Import\FOC48.bat"


# --- compatibility shim -------------------------------------------------------
# open-cytomat (main branch) moved parameters / convert_steps / scripts into
# open-cytomat-plus, but this source tree still imports them from `cytomat.*`.
# Provide minimal shims backed by the live config so the script also runs with
# the current checkouts. If a full old-style `cytomat` is installed, this is a no-op.
def _install_legacy_cytomat_shims():
    try:
        import cytomat.parameters  # noqa: F401
        import cytomat.convert_steps  # noqa: F401
        import cytomat.scripts.setup_cytomat  # noqa: F401
        return
    except ModuleNotFoundError:
        pass

    import cytomat  # noqa: F401  (base package from open-cytomat/src)

    def _load_config():
        with open(CONFIG_DIR / "config.json") as f:
            return json.load(f)

    cfg = _load_config()

    params_mod = types.ModuleType("cytomat.parameters")

    class Parameters:
        def __init__(self):
            self.load()

        def load(self):
            for key, value in _load_config().items():
                setattr(self, key, value)

    params_mod.Parameters = Parameters
    sys.modules["cytomat.parameters"] = params_mod

    cs_mod = types.ModuleType("cytomat.convert_steps")

    class ConvertSteps:
        @classmethod
        def steps_to_mm_shovel(cls, steps: int) -> float:
            return round(1 / (cfg["steps_per_mm_shovel"] / steps), 4)

    cs_mod.ConvertSteps = ConvertSteps
    sys.modules["cytomat.convert_steps"] = cs_mod

    scripts_pkg = types.ModuleType("cytomat.scripts")
    setup_mod = types.ModuleType("cytomat.scripts.setup_cytomat")
    setup_mod.get_config_dir = lambda: CONFIG_DIR
    setup_mod.post_install = lambda: None
    scripts_pkg.setup_cytomat = setup_mod
    sys.modules["cytomat.scripts"] = scripts_pkg
    sys.modules["cytomat.scripts.setup_cytomat"] = setup_mod


_install_legacy_cytomat_shims()

from cytomat.parameters import Parameters  # noqa: E402
from cytomat_plus.cytomat_plus import CytomatPlus  # noqa: E402

# --- hardware layout (current setup) ------------------------------------------
# This unit has 21 storage positions configured (slots 001-021; the device answers
# 'er 05 UnknownSlotNumber' for 022+). Slot 001 is the camera / FOC48 measurement
# station, storage slots are 002-011 ("stacker 2, slot numbers 2-11").
CAMERA_SLOT = 1     # camera / FOC48 measurement station
STORAGE_SLOT = 2    # storage position 2 = slot 002 (storage range = slots 002-011)
EXECUTE_TIMEOUT = 120  # seconds per robot command (wait_until_not_busy)
DEFAULT_PLATE_ID = "20260101x"  # assumed plate id when none is passed on the command line


class _DryRunHandler:
    """Stand-in for PlateHandlerPlus that only prints what would be called."""

    def __getattr__(self, name):
        def _call(*args, **kwargs):
            print(f"    would call: {name}({', '.join(repr(a) for a in args)})")
            return None

        return _call


def parse_args():
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    positional = [a for a in sys.argv[1:] if not a.startswith("--")]
    plate_id = positional[0] if positional else DEFAULT_PLATE_ID
    return (plate_id,
            "--dry-run" in flags,
            "--allow-missing-foc48" in flags,
            "--resume-from-handler" in flags)


def build_command_list(plate_handler, plate_id, from_handler: bool = False):
    ph = plate_handler
    steps = []
    if not from_handler:
        steps.append(
            ("take plate from transfer station onto the handler (mv:tw)",
             lambda: ph.move_plate_from_transfer_station_to_handler()))
    steps += [
        (f"move plate to camera station slot {CAMERA_SLOT:03d} (mv:ws {CAMERA_SLOT:03d})",
         lambda: ph.move_plate_from_handler_to_slot(CAMERA_SLOT)),
        (f"run FOC48 measurement for plate '{plate_id}' ({FOC48_BAT} {plate_id})",
         lambda: ph.run_foc(plate_id)),
        (f"take plate back from camera slot {CAMERA_SLOT:03d} (mv:sw {CAMERA_SLOT:03d})",
         lambda: ph.move_plate_from_slot_to_handler(CAMERA_SLOT)),
        (f"store plate at storage position 2 -> slot {STORAGE_SLOT:03d} (mv:ws {STORAGE_SLOT:03d})",
         lambda: ph.move_plate_from_handler_to_slot(STORAGE_SLOT)),
    ]
    return steps


def wait_until_idle(cy, timeout: float = EXECUTE_TIMEOUT, poll: float = 0.5) -> bool:
    """Wait until neither command_in_process nor command_executed_device_busy is set."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = cy.overview_status
        if not st.command_in_process and not st.command_executed_device_busy:
            return True
        time.sleep(poll)
    return False


def run_steps(cy, steps, retries: int = 4, settle_s: float = 4.0):
    """Run each step with idle-wait + settle time + retries (the device sometimes
    answers 'er DeviceBusy' right after a previous command finished)."""
    for description, cmd in steps:
        print(f"step: {description}", flush=True)
        last_err = None
        for attempt in range(1, retries + 1):
            wait_until_idle(cy)
            time.sleep(settle_s)
            try:
                cmd()
                last_err = None
                break
            except Exception as e:
                last_err = e
                print(f"  attempt {attempt}/{retries} failed: {e!r}", flush=True)
                time.sleep(5)
        if last_err is not None:
            raise last_err
        if not wait_until_idle(cy):
            raise TimeoutError(f"device still busy after step: {description}")
        print("  ok", flush=True)


def update_db(cy, plate_id):
    """Register the plate at the storage slot (non-fatal if it fails)."""
    try:
        db = cy.db
        if STORAGE_SLOT not in db.get_slots():
            db.insert_new_row(slot=STORAGE_SLOT, role=0)
        # if the plate was assigned to another slot before, free that slot
        row = db.conn.execute(
            "SELECT SlotNumber FROM slots WHERE AssignedPlatePlateId = ?", (plate_id,)
        ).fetchone()
        if row and row[0] != STORAGE_SLOT:
            db.update_occupied(row[0], 0)
        db.assigne_plate(STORAGE_SLOT, plate_id)
        db.update_occupied(STORAGE_SLOT, 1)
        print(f"DB updated: slot {STORAGE_SLOT} <- plate '{plate_id}', occupied=1")
    except Exception as e:
        print(f"DB update failed (non-fatal): {e}")


def main():
    plate_id, dry_run, allow_missing, resume = parse_args()
    print(f"plate id     : {plate_id}")
    print(f"camera slot  : {CAMERA_SLOT}")
    print(f"storage slot : {STORAGE_SLOT} (stacker 2, position 2)")
    print(f"resume from handler (plate already on shovel): {resume}")

    if not os.path.exists(FOC48_BAT):
        msg = (f"WARNING: {FOC48_BAT} does not exist - FOC48 cannot actually be started "
               f"(run_foc would silently print 'done').")
        if dry_run or allow_missing:
            print(msg, flush=True)
        else:
            print("ERROR: " + msg)
            print("       create the .bat wrapper for FOC48_20240815.exe, or re-run with --allow-missing-foc48")
            sys.exit(1)

    if dry_run:
        print("DRY RUN - no serial connection, no commands sent:")
        for description, cmd in build_command_list(_DryRunHandler(), plate_id, from_handler=resume):
            print(f"  [{description}]")
            cmd()
        print("dry run finished")
        return

    params = Parameters()
    cy = CytomatPlus(params.COM_port)
    ph = cy.plate_handler
    ph.measurement_slot = CAMERA_SLOT  # camera is slot 1 in the current setup

    status = cy.overview_status
    if resume:
        if not status.shovel_occupied:
            print("ERROR: --resume-from-handler given but the shovel is not occupied - aborting")
            sys.exit(1)
    else:
        if not status.transfer_station_occupied:
            print("ERROR: transfer station is not occupied - no plate to take in "
                  "(use --resume-from-handler if the plate is already on the shovel)")
            sys.exit(1)
        if status.shovel_occupied:
            print("ERROR: plate handler shovel is occupied - aborting")
            sys.exit(1)

    steps = build_command_list(ph, plate_id, from_handler=resume)
    for description, _ in steps:
        print(f"plan: {description}", flush=True)

    try:
        run_steps(cy, steps)
    except Exception as e:
        print(f"ERROR: run failed: {e!r}", flush=True)
        sys.exit(1)

    print("all commands executed", flush=True)
    update_db(cy, plate_id)


if __name__ == "__main__":
    main()
