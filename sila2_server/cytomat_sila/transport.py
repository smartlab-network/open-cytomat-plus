"""Serial telegram transport with a mandatory process-wide lock.

Framing (verified against cytomat/serial_port.py and bench sessions):
ASCII telegram, terminated by a single CR (0x0D), 9600 8N1, no handshake.
Every request/response pair is serialized through one RLock because gRPC/SiLA
may call the adapter from multiple threads.

`FakeTransport` implements the same protocol against an in-memory device model
so tests never touch a real port.
"""

from __future__ import annotations

import threading
import time
from typing import Protocol

from .errors import SerialTimeoutError


class Transport(Protocol):
    def exchange(self, command: str) -> str: ...

    def close(self) -> None: ...


class SerialTransport:
    """pyserial-backed transport. Thread-safe; one handle per process."""

    def __init__(self, port: str, baudrate: int = 9600, timeout_s: float = 2.0,
                 write_timeout_s: float = 2.0, read_timeout_s: float = 3.0):
        from serial import Serial  # imported lazily so tests need no hardware

        self._serial = Serial(port, baudrate=baudrate, timeout=timeout_s,
                              write_timeout=write_timeout_s)
        self._read_timeout_s = read_timeout_s
        self._lock = threading.RLock()

    def exchange(self, command: str) -> str:
        with self._lock:
            self._serial.reset_input_buffer()
            self._serial.write(command.encode("ascii") + b"\r")
            raw = b""
            deadline = time.monotonic() + self._read_timeout_s
            while not raw.endswith(b"\r"):
                if time.monotonic() > deadline:
                    raise SerialTimeoutError(
                        f"no CR-terminated answer for {command!r} within "
                        f"{self._read_timeout_s}s (got {raw!r})")
                char = self._serial.read()
                if char:
                    raw += char
            self._serial.reset_input_buffer()
            return raw[:-1].decode("ascii", errors="replace")

    def close(self) -> None:
        with self._lock:
            self._serial.close()


class FakeTransport:
    """In-memory PSS model for offline tests / dry-run mode.

    Behaviour mirrors what was verified on the bench:
      * ch:bs    -> 'bs XX' status byte (idle/busy/shovel/transfer/error bits)
      * ch:be    -> 'be XX'
      * ch:sc    -> 'sc -' (this unit cannot see stored plates) unless a slot
                    is explicitly marked barcode-visible
      * mv:*     -> 'ok XX' or 'er XX'; a rejected command changes nothing
      * action commands set the busy bit for `busy_ticks` status reads
    """

    def __init__(self, slots_with_plates: dict[int, str] | None = None,
                 busy_ticks: int = 2, reject_next: list[str] | None = None):
        self.plates: dict[int, str] = dict(slots_with_plates or {})
        self.busy_ticks = busy_ticks
        self._busy_left = 0
        self._shovel_plate: str | None = None
        self._transfer_plate: str | None = None
        self._error = 0x00
        self.reject_next = list(reject_next or [])
        self.calls: list[str] = []
        self._lock = threading.RLock()

    # -- helpers --------------------------------------------------------------
    def _status(self) -> str:
        value = 0x00
        if self._busy_left > 0:
            value |= 0x02
        if self._error:
            value |= 0x08
        if self._shovel_plate:
            value |= 0x10
        if self._transfer_plate:
            value |= 0x80
        return f"bs {value:02X}"

    def place_plate_on_transfer(self, plate_id: str) -> None:
        self._transfer_plate = plate_id

    # -- protocol ---------------------------------------------------------------
    def exchange(self, command: str) -> str:
        with self._lock:
            self.calls.append(command)
            if self._busy_left > 0 and command.startswith(("mv:", "ll:", "rs:")):
                self._busy_left -= 1
                return "er 01"
            if self._busy_left > 0:
                self._busy_left -= 1

            cmd = command.strip()
            # the real PSS rejects a command BEFORE executing it
            if self.reject_next and cmd.startswith(("mv:", "ll:", "rs:")):
                return self.reject_next.pop(0)
            if cmd == "ch:bs":
                return self._status()
            if cmd == "ch:be":
                return f"be {self._error:02X}"
            if cmd == "ch:bw":
                return "bw 00"
            if cmd.startswith(("ch:it", "ch:ic")):
                return "37.0 36.5" if cmd == "ch:it" else "05.0 04.9"
            if cmd.startswith("ch:sc"):
                slot = int(cmd.split()[1])
                plate = self.plates.get(slot)
                return f"sc {plate}" if plate else "sc -"
            if cmd == "rs:be":
                self._error = 0x00
                return self._accept()
            if cmd == "ll:in":
                self._error = 0x00
                return self._accept()
            if cmd.startswith("mv:ts"):
                slot = int(cmd.split()[1])
                if slot not in self._valid_slots():
                    return "er 05"
                if self._transfer_plate is None:
                    return "er 31"
                if slot in self.plates:
                    # PSS has no "slot occupied" error - it forces the plate in
                    self.plates[slot] = "STACKED"
                else:
                    self.plates[slot] = self._transfer_plate
                self._transfer_plate = None
                return self._accept()
            if cmd.startswith("mv:st"):
                slot = int(cmd.split()[1])
                if slot not in self._valid_slots():
                    return "er 05"
                if self._transfer_plate is not None:
                    return "er 32"
                if slot in self.plates:
                    self._transfer_plate = self.plates.pop(slot)
                    return self._accept()
                return "er 05"  # nothing to move; surfaced as unknown-slot for the fake
            if cmd.startswith("mv:sw"):
                slot = int(cmd.split()[1])
                if slot not in self._valid_slots():
                    return "er 05"
                if self._shovel_plate is not None:
                    return "er 21"
                if slot in self.plates:
                    self._shovel_plate = self.plates.pop(slot)
                return self._accept()
            if cmd.startswith("mv:ws"):
                slot = int(cmd.split()[1])
                if slot not in self._valid_slots():
                    return "er 05"
                if self._shovel_plate is None:
                    return "er 22"
                self.plates[slot] = self._shovel_plate
                self._shovel_plate = None
                return self._accept()
            if cmd == "mv:tw":
                if self._transfer_plate is None:
                    return "er 31"
                if self._shovel_plate is not None:
                    return "er 21"
                self._shovel_plate = self._transfer_plate
                self._transfer_plate = None
                return self._accept()
            if cmd == "mv:wt":
                if self._shovel_plate is None:
                    return "er 22"
                self._transfer_plate = self._shovel_plate
                self._shovel_plate = None
                return self._accept()
            return "er 02"

    def _accept(self) -> str:
        self._busy_left = self.busy_ticks
        return self._status().replace("bs", "ok", 1)

    @staticmethod
    def _valid_slots() -> range:
        return range(1, 22)  # verified on the lab unit: 022+ -> er 05

    def close(self) -> None:
        pass

