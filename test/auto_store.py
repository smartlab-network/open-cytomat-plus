"""
auto_store.py - watch the transfer station and auto-store incoming plates.

Whenever a plate appears on the transfer station (ch:bs bit 0x80) and the
device is idle with an empty shovel, the plate is stored with one high-level
command into the lowest slot of 2..11 that is FREE IN THE DATABASE:

    mv:ts NNN    (open lift door -> take plate from transfer station ->
                  close lift door -> store at slot NNN)

BOOKING LEDGER (v3): slots.db is the single source of truth for occupancy,
accessed through cytomat_plus.db.DB. The barcode probe (ch:sc) on this unit
does NOT reliably report stored plates, therefore it is only used as an
optional extra (to read the real barcode AFTER storing). Occupancy is only
ever ADDED when a plate is introduced - it is never cleared automatically.

  * before a move the slot is booked in the DB (Occupied=1, plate=RESERVED_...)
    so the same slot can never be chosen twice
  * on 'ok' + confirmed empty transfer station the booking is finalized
    (real barcode if readable, else AUTO_<timestamp>)
  * on 'er' rejection (nothing moved) the booking is rolled back

Usage:
    python auto_store.py                 # run forever (Ctrl+C to stop)
    python auto_store.py --once          # single cycle
    python auto_store.py --no-store      # only show the DB state, never move
    python auto_store.py --reset-db      # EMPTY the slots table and register
                                         # slots 2..11 as free, then continue
    python auto_store.py --book 3=PLATE1 # pre-book a slot for a plate that is
                                         # already inside (can be repeated)
"""

import json
import sys
import time
import types
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1, "C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from serial import Serial  # noqa: E402

CONFIG_DIR = Path(r"C:/ProgramData/Cytomat")

SLOT_MIN, SLOT_MAX = 2, 11   # usable storage slots (including 2)
POLL_S = 1.0                 # transfer-station polling interval
MOVE_TIMEOUT_S = 150         # max wait for a move to finish
RETRIES = 3                  # retries per move on 'er 01 DeviceBusy'


# --- legacy import shim: open-cytomat main moved scripts/parameters into
# --- open-cytomat-plus, but cytomat_plus.db still imports cytomat.scripts.*
def _install_legacy_cytomat_shims():
    try:
        import cytomat.scripts.setup_cytomat  # noqa: F401
        return
    except ModuleNotFoundError:
        pass

    def _cfg_dir():
        return CONFIG_DIR

    scripts_pkg = types.ModuleType("cytomat.scripts")
    setup_mod = types.ModuleType("cytomat.scripts.setup_cytomat")
    setup_mod.get_config_dir = _cfg_dir
    setup_mod.post_install = lambda: None
    scripts_pkg.setup_cytomat = setup_mod
    sys.modules["cytomat.scripts"] = scripts_pkg
    sys.modules["cytomat.scripts.setup_cytomat"] = setup_mod


_install_legacy_cytomat_shims()

from cytomat_plus.db import DB  # noqa: E402


class Link:
    """Raw ASCII telegram link: '<cmd>\\r' -> '<answer>\\r' (9600 8N1)."""

    def __init__(self, port):
        self.s = Serial(port, timeout=2, write_timeout=2)

    def q(self, cmd):
        self.s.reset_input_buffer()
        self.s.write(cmd.encode() + b"\r")
        resp = b""
        t0 = time.time()
        while not resp.endswith(b"\r") and time.time() - t0 < 3:
            ch = self.s.read()
            if ch:
                resp += ch
        self.s.reset_input_buffer()
        return resp.decode(errors="replace").strip()

    def close(self):
        self.s.close()


class Status:
    def __init__(self, raw):
        v = int(raw.split()[-1], 16)
        self.raw = raw
        self.in_process = bool(v & 0x01)
        self.busy = bool(v & 0x02)
        self.warning = bool(v & 0x04)
        self.error = bool(v & 0x08)
        self.shovel = bool(v & 0x10)
        self.lift_open = bool(v & 0x20)
        self.door_open = bool(v & 0x40)
        self.transfer = bool(v & 0x80)

    @property
    def idle(self):
        return not (self.in_process or self.busy)

    def __repr__(self):
        return (f"Status({self.raw}: idle={self.idle} shovel={self.shovel} "
                f"transfer={self.transfer} error={self.error})")


def read_status(link):
    return Status(link.q("ch:bs"))


def wait_idle(link, timeout=MOVE_TIMEOUT_S, poll=0.5):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = read_status(link)
        if st.idle:
            return st
        time.sleep(poll)
    return read_status(link)


def ensure_storage_rows(db):
    slots = set(db.get_slots())
    for slot in range(SLOT_MIN, SLOT_MAX + 1):
        if slot not in slots:
            db.insert_new_row(slot=slot, role=0)
            print(f"DB: registered slot {slot:02d}", flush=True)


def reset_db(db):
    """Empty the slots table and register 2..11 as free (fresh start)."""
    db.clear_entire_table()
    for slot in range(SLOT_MIN, SLOT_MAX + 1):
        db.insert_new_row(slot=slot, role=0)
    print(f"DB RESET: slots table emptied, {SLOT_MIN}-{SLOT_MAX} registered as free", flush=True)


def book_plate(db, slot, plate_id):
    db.assigne_plate(slot, plate_id)
    db.update_occupied(slot, 1)


def unbook(db, slot):
    db.delete_plate(slot)
    db.update_occupied(slot, 0)


def storage_state(db):
    """{slot: plate_id or None} for the storage range, from the DB ledger."""
    state = {}
    for row in db.get_rows_role_dict(role=0):
        slot = row["slot"]
        if SLOT_MIN <= slot <= SLOT_MAX:
            state[slot] = row["plate"] if row["occupied"] else None
    for slot in range(SLOT_MIN, SLOT_MAX + 1):
        state.setdefault(slot, None)
    return dict(sorted(state.items()))


def free_slots(db):
    return [s for s, plate in storage_state(db).items() if plate is None]


def print_state(db):
    state = storage_state(db)
    pretty = {s: (p if p else "free") for s, p in state.items()}
    print("  DB slots 2-11:", pretty, flush=True)


def probe_slot(link, slot):
    """Optional: read the barcode at a slot. None = '-', str = barcode, '?' = unknown."""
    r = link.q(f"ch:sc {slot:03d}")
    if r.strip() == "er 01":
        wait_idle(link, timeout=30)
        r = link.q(f"ch:sc {slot:03d}")
    if r.startswith("sc -"):
        return None
    if r.startswith("sc "):
        return r[3:].strip() or None
    return "?"


def send_move(link, slot):
    """mv:ts <slot>. Returns 'ok', 'er XX' or 'timeout'. Nothing moves on 'er'."""
    r = ""
    for attempt in range(1, RETRIES + 1):
        wait_idle(link)
        time.sleep(3)  # settle - the PSS answers 'er 01 DeviceBusy' if we are too fast
        r = link.q(f"mv:ts {slot:03d}")
        print(f"    mv:ts {slot:03d} -> {r!r} (attempt {attempt})", flush=True)
        if r.startswith("ok"):
            return "ok"
        if r.strip() == "er 01" and attempt < RETRIES:  # busy -> retry
            time.sleep(5)
            continue
        return r
    return r


def store_plate(link, db, slot):
    """Store the plate from the transfer station into <slot>. Returns plate id or None."""
    book_plate(db, slot, f"RESERVED_{slot:02d}_{datetime.now():%Y%m%d_%H%M%S}")
    result = send_move(link, slot)
    if result != "ok":
        unbook(db, slot)  # rejected -> nothing moved, free the slot again
        print(f"    move rejected ({result!r}) - slot {slot:03d} released", flush=True)
        return None
    # wait until the transfer station is empty AND the device is idle again
    t0 = time.time()
    while time.time() - t0 < MOVE_TIMEOUT_S:
        st = read_status(link)
        if st.idle and not st.transfer:
            break
        time.sleep(1)
    else:
        st = read_status(link)
        print(f"    WARNING: move not confirmed after {MOVE_TIMEOUT_S}s: {st!r}", flush=True)
        if st.transfer and not st.shovel:
            print("    transfer still occupied - treating move as failed, releasing slot",
                  flush=True)
            unbook(db, slot)
            return None
        print("    plate left the transfer station - treating move as stored", flush=True)
    # finalize: real barcode if the reader can see it, else a generated id
    barcode = probe_slot(link, slot)
    plate_id = barcode if barcode not in (None, "?") else f"AUTO_{datetime.now():%Y%m%d_%H%M%S}"
    book_plate(db, slot, plate_id)
    return plate_id


def one_cycle(link, db, do_store=True):
    st = read_status(link)
    if not st.transfer:
        return False
    print(f"[{datetime.now():%H:%M:%S}] plate on transfer station ({st!r})", flush=True)
    if not st.idle:
        st = wait_idle(link)
    if st.shovel:
        print("  ABORT: shovel occupied - cannot take a plate in", flush=True)
        return False
    print_state(db)
    slots = free_slots(db)
    if not slots:
        print(f"  ABORT: no free slot in {SLOT_MIN}-{SLOT_MAX} according to the DB", flush=True)
        return False
    if not do_store:
        print(f"  (--no-store) would store into slot {slots[0]:03d}", flush=True)
        return False
    for slot in slots:
        print(f"  trying slot {slot:03d} (booked in DB before the move)", flush=True)
        plate_id = store_plate(link, db, slot)
        if plate_id:
            print(f"  OK: stored plate '{plate_id}' in slot {slot:03d}, DB updated", flush=True)
            print_state(db)
            return True
        print(f"  slot {slot:03d} attempt failed - next free slot", flush=True)
    print("  store failed - plate left on transfer station", flush=True)
    return False


def apply_book_args(db):
    for arg in sys.argv:
        if arg.startswith("--book") and "=" in arg:
            spec = arg.split("=", 1)[1]
            slot_s, plate = spec.split(":", 1) if ":" in spec else (spec, "")
            slot = int(slot_s)
            plate_id = plate or f"AUTO_booked_{slot:02d}"
            book_plate(db, slot, plate_id)
            print(f"DB: booked slot {slot:02d} with plate '{plate_id}'", flush=True)


def main():
    once = "--once" in sys.argv
    do_store = "--no-store" not in sys.argv

    db = DB()
    if "--reset-db" in sys.argv:
        reset_db(db)
    ensure_storage_rows(db)
    apply_book_args(db)

    port = json.load(open(CONFIG_DIR / "config.json"))["COM_port"]
    link = Link(port)
    print(f"auto_store on {port}, slots {SLOT_MIN}-{SLOT_MAX}, "
          f"store={'on' if do_store else 'off'}", flush=True)
    wait_idle(link, timeout=60)
    print("startup DB state:", flush=True)
    print_state(db)
    try:
        while True:
            try:
                one_cycle(link, db, do_store=do_store)
            except Exception as e:
                print(f"  cycle error: {e!r} - continuing", flush=True)
            if once:
                break
            time.sleep(POLL_S)
    except KeyboardInterrupt:
        print("stopped by user", flush=True)
    finally:
        link.close()
        db.conn.close()


if __name__ == "__main__":
    main()

