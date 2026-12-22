"""Dry-run demo of the adapter against the simulated device (no hardware).

    python dev_dryrun.py

Exercises: status, store with ledger booking, inventory with put-back,
occupied-slot guard and busy retry - the same paths covered by the tests,
but printed so the behaviour is visible.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cytomat_sila.adapter as adapter_mod
from cytomat_sila.adapter import CytomatDevice, InMemoryLedger
from cytomat_sila.errors import SlotOccupiedError
from cytomat_sila.transport import FakeTransport

adapter_mod.time.sleep = lambda s: None  # keep the demo instant


def main():
    fake = FakeTransport(slots_with_plates={2: "PLATE-2"}, busy_ticks=1)
    device = CytomatDevice(fake, settle_s=0, poll_s=0.001,
                           ledger=InMemoryLedger({2: "PLATE-2"}))
    print("status:", device.status())

    fake.place_plate_on_transfer("PLATE-NEW")
    print("store ->", device.store_transfer_plate(3, "PLATE-NEW"))
    print("ledger:", device.ledger.snapshot())

    try:
        device.store_transfer_plate(3, "PLATE-MORE")
    except SlotOccupiedError as exc:
        print("guard works:", exc)

    print("inventory 2-4:", device.inventory([2, 3, 4],
          progress=lambda i, n, o, p: print(f"  [{i}/{n}] slot probed -> occupied={o}")))


if __name__ == "__main__":
    main()
