"""
stacker_view.py - ASCII-art view of the storage stacker (left) with taken slots.

Renders slots 11 (top) .. 2 .. 1 (bottom = camera slot) as a vertical stacker.
Slot occupancy source:
    default   -> slots.db (C:\\ProgramData\\Cytomat\\slots.db, Slots.Occupied)
    --live    -> probe the device read-only via ch:sc NNN ('sc -' = empty,
                 'sc <barcode>' = taken); also shows transfer/shovel status
    --watch   -> re-render every 2 s (with --live: re-probe)

Usage:
    python stacker_view.py              # one render from the DB
    python stacker_view.py --live       # one render from the device
    python stacker_view.py --live --watch
"""

import json
import sqlite3
import sys
import time
from pathlib import Path

CONFIG_DIR = Path(r"C:/ProgramData/Cytomat")
DB_PATH = CONFIG_DIR / "slots.db"

SLOT_TOP, SLOT_BOTTOM = 11, 2      # storage range to depict
CAMERA_SLOT = 1                    # shown at the bottom

W = 34  # inner width of the box


def render(occ, status_line=""):
    """occ: dict slot -> plate id or None (taken) / 'free' marker handled inside."""
    lines = []
    title = " STORAGE STACKER (left) "
    lines.append("+" + "-" * W + "+")
    lines.append("|" + title.center(W) + "|")
    lines.append("+" + "-" * W + "+")
    for slot in range(SLOT_TOP, SLOT_BOTTOM - 1, -1):   # top = highest number
        plate = occ.get(slot, "?")
        if plate:
            cell = f"[XX] taken: {plate}"
        else:
            cell = "[  ] free"
        lines.append("| " + f"slot {slot:02d} | {cell}".ljust(W) + "|")
    lines.append("+" + "-" * W + "+")
    lines.append("| " + f"slot {CAMERA_SLOT:02d} | [CAM] camera / FOC48".ljust(W) + "|")
    lines.append("+" + "-" * W + "+")
    lines.append("  legend: [XX] taken (plate id)   [  ] free   [CAM] camera slot 1")
    if status_line:
        lines.append("  " + status_line)
    return "\n".join(lines)


def occ_from_db():
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    rows = con.execute(
        "SELECT SlotNumber, Occupied, AssignedPlatePlateId FROM slots "
        "WHERE SlotNumber BETWEEN ? AND ?", (SLOT_BOTTOM, SLOT_TOP)).fetchall()
    con.close()
    occ = {}
    for slot, occupied, plate in rows:
        occ[slot] = plate if occupied else None
    for s in range(SLOT_BOTTOM, SLOT_TOP + 1):
        occ.setdefault(s, None)
    return occ


def occ_from_device():
    from serial import Serial
    port = json.load(open(CONFIG_DIR / "config.json"))["COM_port"]
    s = Serial(port, timeout=2, write_timeout=2)

    def q(cmd):
        s.reset_input_buffer()
        s.write(cmd.encode() + b"\r")
        resp = b""
        t0 = time.time()
        while not resp.endswith(b"\r") and time.time() - t0 < 3:
            ch = s.read()
            if ch:
                resp += ch
        s.reset_input_buffer()
        return resp.decode(errors="replace").strip()

    occ = {}
    for slot in range(SLOT_BOTTOM, SLOT_TOP + 1):
        r = q(f"ch:sc {slot:03d}")
        if r.startswith("sc -") or r.startswith("er"):
            occ[slot] = None
        elif r.startswith("sc "):
            occ[slot] = r[3:].strip() or None
        else:
            occ[slot] = None
    bs = q("ch:bs")
    s.close()
    try:
        v = int(bs.split()[-1], 16)
        status = (f"device: transfer_station_occupied={bool(v & 0x80)} "
                  f"shovel_occupied={bool(v & 0x10)} busy={bool(v & 0x02)}")
    except Exception:
        status = f"device ch:bs raw: {bs!r}"
    return occ, status


def main():
    live = "--live" in sys.argv
    watch = "--watch" in sys.argv
    while True:
        if live:
            occ, status = occ_from_device()
        else:
            occ, status = occ_from_db(), ""
        if watch:
            print("\033[2J\033[H", end="")
        print(render(occ, status))
        if not watch:
            break
        time.sleep(2)


if __name__ == "__main__":
    main()
