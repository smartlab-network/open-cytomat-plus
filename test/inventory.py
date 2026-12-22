"""
inventory.py - physical slot inventory: try to take a plate from every slot.

For each slot NNN in the range (default 2-11):
    mv:sw NNN    move a plate from the slot onto the shovel
    ch:bs        shovel bit 0x10 tells whether anything was picked up
      -> picked up : slot NNN OCCUPIED  -> put it back with mv:ws NNN
      -> nothing   : slot NNN UNOCCUPIED
      -> error     : slot NNN UNKNOWN

Output (stdout and inventory_<timestamp>.txt):
    slot 002 occupied
    slot 003 unoccupied
    ...

Safety:
  * refuses to start / aborts if the shovel is occupied and a put-back failed
  * waits for the device to be idle before/after every move
  * retries on 'er 01 DeviceBusy'

Usage:
    python inventory.py                # slots 2-11
    python inventory.py --slots 1-21   # custom range

Requires: the COM port must be free (stop any running auto_store.py / GUI).
"""

import json
import sys
import time
from datetime import datetime

# reuse the serial link + status parsing from auto_store.py (same folder)
from auto_store import Link, read_status, wait_idle, Status, CONFIG_DIR  # noqa: F401

DEFAULT_RANGE = (2, 11)
MOVE_TIMEOUT_S = 150


def parse_range(argv):
    for i, arg in enumerate(argv):
        if arg == "--slots" and i + 1 < len(argv):
            a, b = argv[i + 1].split("-")
            return int(a), int(b)
        if arg.startswith("--slots="):
            a, b = arg.split("=", 1)[1].split("-")
            return int(a), int(b)
    return DEFAULT_RANGE


def send(link, cmd, retries=3):
    """Send an action telegram; retry on 'er 01' (DeviceBusy). Returns response."""
    r = ""
    for attempt in range(1, retries + 1):
        wait_idle(link)
        time.sleep(3)  # settle
        r = link.q(cmd)
        print(f"    {cmd} -> {r!r} (attempt {attempt})", flush=True)
        if r.startswith("ok"):
            return r
        if r.strip() == "er 01" and attempt < retries:
            time.sleep(5)
            continue
        return r
    return r


def wait_idle_after_move(link, timeout=MOVE_TIMEOUT_S):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = read_status(link)
        if st.idle:
            return st
        time.sleep(0.5)
    return read_status(link)


def inventory_slot(link, slot):
    """Returns 'occupied', 'unoccupied' or a string with the reason for 'unknown'."""
    st = read_status(link)
    if st.shovel:
        return f"unknown (shovel already occupied before probing slot {slot:03d})"
    r = send(link, f"mv:sw {slot:03d}")
    st = wait_idle_after_move(link)
    if not r.startswith("ok"):
        # command was rejected -> nothing was moved
        if st.shovel:  # ...unless a plate is on the shovel from before
            send(link, f"mv:ws {slot:03d}")
            wait_idle_after_move(link)
            return "occupied"
        return f"unknown (command rejected: {r!r})"
    if st.error:
        link.q("ch:be")  # read and ignore error code (keeps the link clean)
        # an error may still leave a plate on the shovel - put it back if so
        if st.shovel:
            send(link, f"mv:ws {slot:03d}")
            wait_idle_after_move(link)
            return "occupied"
        return f"unknown (procedure error while taking from slot {slot:03d})"
    if st.shovel:
        # something was picked up -> put it back where it came from
        send(link, f"mv:ws {slot:03d}")
        st = wait_idle_after_move(link)
        if st.shovel:
            return f"unknown (put-back to slot {slot:03d} failed - shovel still occupied!)"
        return "occupied"
    return "unoccupied"


def main():
    slot_a, slot_b = parse_range(sys.argv)
    lines = []
    out_path = f"inventory_{datetime.now():%Y%m%d_%H%M%S}.txt"

    port = json.load(open(CONFIG_DIR / "config.json"))["COM_port"]
    link = Link(port)
    try:
        st = wait_idle(link, timeout=60)
        print(f"device: {st!r}", flush=True)
        if st.shovel:
            print("ABORT: shovel is occupied - clear it first", flush=True)
            return
        print(f"inventory of slots {slot_a:03d}-{slot_b:03d}", flush=True)
        for slot in range(slot_a, slot_b + 1):
            print(f"  probing slot {slot:03d} ...", flush=True)
            try:
                result = inventory_slot(link, slot)
            except Exception as e:
                result = f"unknown (exception {e!r})"
            line = f"slot {slot:03d} {result}"
            lines.append(line)
            print("  " + line, flush=True)
            if result.startswith("unknown") and "shovel still occupied" in result:
                print("ABORT: a plate could not be put back - stopping", flush=True)
                break
    finally:
        link.close()
        with open(out_path, "w") as f:
            f.write(f"inventory {datetime.now():%Y-%m-%d %H:%M:%S}\n")
            f.write(f"slots {slot_a:03d}-{slot_b:03d}\n")
            f.write("\n".join(lines) + "\n")
        print(f"\nwritten to {out_path}", flush=True)
        print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main()
