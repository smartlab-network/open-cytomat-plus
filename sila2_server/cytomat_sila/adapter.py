"""High-level Cytomat operations used by the SiLA feature implementation.

Everything here is driver-agnostic and hardware-pluggable: pass a
``SerialTransport`` in production or ``FakeTransport`` for tests / dry runs.
All operations are serialized by one RLock so concurrent gRPC calls cannot
interleave telegrams (the PSS is a single-command state machine).

Telegrams and semantics are the ones verified in this workspace
(cytomat/serial_port.py + bench sessions); see .agent/context/hardware-protocol.md.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Protocol

from .errors import (CytomatError, ProcedureTimeoutError, PlateNotReturnedError,
                     SlotOccupiedError, TransferStationEmptyError, from_response)
from .transport import Transport


@dataclass
class Status:
    raw: str
    in_process: bool
    busy: bool
    warning: bool
    error: bool
    shovel_occupied: bool
    lift_door_open: bool
    device_door_open: bool
    transfer_occupied: bool

    @classmethod
    def parse(cls, response: str) -> "Status":
        value = int(response.split()[-1], 16)
        return cls(
            raw=response,
            in_process=bool(value & 0x01),
            busy=bool(value & 0x02),
            warning=bool(value & 0x04),
            error=bool(value & 0x08),
            shovel_occupied=bool(value & 0x10),
            lift_door_open=bool(value & 0x20),
            device_door_open=bool(value & 0x40),
            transfer_occupied=bool(value & 0x80),
        )

    @property
    def idle(self) -> bool:
        return not (self.in_process or self.busy)


class Ledger(Protocol):
    """Slot booking ledger (implemented by cytomat_sila.ledger or SQLite)."""

    def is_occupied(self, slot: int) -> bool: ...
    def book(self, slot: int, plate_id: str) -> None: ...
    def release(self, slot: int) -> None: ...


class InMemoryLedger:
    def __init__(self, occupied: dict[int, str] | None = None):
        self._slots: dict[int, str] = dict(occupied or {})
        self._lock = threading.RLock()

    def is_occupied(self, slot: int) -> bool:
        with self._lock:
            return slot in self._slots

    def book(self, slot: int, plate_id: str) -> None:
        with self._lock:
            self._slots[slot] = plate_id

    def release(self, slot: int) -> None:
        with self._lock:
            self._slots.pop(slot, None)

    def snapshot(self) -> dict[int, str]:
        with self._lock:
            return dict(self._slots)


class CytomatDevice:
    def __init__(self, transport: Transport, *, settle_s: float = 3.0,
                 busy_timeout_s: float = 150.0, retries: int = 3,
                 poll_s: float = 0.25, ledger: Ledger | None = None):
        self._t = transport
        self._lock = threading.RLock()
        self.settle_s = settle_s
        self.busy_timeout_s = busy_timeout_s
        self.retries = retries
        self.poll_s = poll_s
        self.ledger: Ledger = ledger or InMemoryLedger()

    # -- low level -------------------------------------------------------------
    def query(self, command: str) -> str:
        with self._lock:
            return self._t.exchange(command)

    def status(self) -> Status:
        return Status.parse(self.query("ch:bs"))

    def wait_idle(self, timeout_s: float | None = None) -> Status:
        timeout = self.busy_timeout_s if timeout_s is None else timeout_s
        deadline = time.monotonic() + timeout
        status = self.status()
        while not status.idle:
            if time.monotonic() > deadline:
                raise ProcedureTimeoutError(
                    f"device still busy after {timeout}s ({status.raw!r})")
            time.sleep(self.poll_s)
            status = self.status()
        return status

    def action(self, command: str, *, settle: bool = True) -> Status:
        """Send an action telegram; retry on 'er 01'; translate 'er XX'."""
        with self._lock:
            for attempt in range(1, self.retries + 1):
                self.wait_idle()
                if settle:
                    time.sleep(self.settle_s)
                response = self.query(command)
                if response.startswith("ok"):
                    self.wait_idle()
                    return self.status()
                error = from_response(response)
                from .errors import DeviceBusyError
                if isinstance(error, DeviceBusyError) and attempt < self.retries:
                    time.sleep(1.0)
                    continue
                raise error
            raise CytomatError(f"action {command!r} failed after {self.retries} attempts")

    # -- lifecycle -------------------------------------------------------------
    def initialize(self) -> Status:
        """ll:in - (re-)initialize the plate handler; clears simple faults."""
        return self.action("ll:in")

    def reset_errors(self) -> int:
        """rs:be - clear latched error bit + code; returns the error code after."""
        self.action("rs:be")
        return self.error_code()

    def error_code(self) -> int:
        response = self.query("ch:be")
        return int(response.split()[-1], 16)

    # -- plate movements ---------------------------------------------------------
    def move_transfer_to_handler(self) -> Status:
        return self.action("mv:tw")

    def move_handler_to_slot(self, slot: int) -> Status:
        return self.action(f"mv:ws {slot:03d}")

    def move_slot_to_handler(self, slot: int) -> Status:
        return self.action(f"mv:sw {slot:03d}")

    def store_transfer_plate(self, slot: int, plate_id: str) -> str:
        """Store the plate currently on the transfer station into <slot>.

        The ledger is booked BEFORE the move (the PSS would force a plate into
        an occupied slot without any error - see hardware notes) and rolled
        back only if the command was rejected.
        """
        if self.ledger.is_occupied(slot):
            raise SlotOccupiedError(f"slot {slot:03d} is booked as occupied")
        status = self.status()
        if not status.transfer_occupied:
            raise TransferStationEmptyError("no plate on the transfer station")
        if status.shovel_occupied:
            raise CytomatError("shovel is occupied - cannot take a plate in")
        self.ledger.book(slot, f"RESERVED:{plate_id}")
        try:
            self.action(f"mv:ts {slot:03d}")
        except Exception:
            self.ledger.release(slot)   # 'er XX' -> nothing moved
            raise
        barcode = self.read_barcode(slot)
        stored_id = barcode or plate_id
        self.ledger.book(slot, stored_id)
        return stored_id

    def eject_slot_to_transfer(self, slot: int) -> Status:
        """Move the plate from <slot> to the transfer station; frees the slot."""
        if self.status().shovel_occupied:
            raise CytomatError("shovel is occupied - cannot eject a plate")
        status = self.action(f"mv:st {slot:03d}")
        self.ledger.release(slot)
        return status

    # -- observation -------------------------------------------------------------
    def read_barcode(self, slot: int) -> str | None:
        """ch:sc NNN - 'sc -' means nothing readable (this unit cannot see
        stored plates reliably; never use this for occupancy decisions)."""
        response = self.query(f"ch:sc {slot:03d}")
        if response.startswith("sc ") and response != "sc -":
            return response[3:].strip() or None
        return None

    def temperature(self) -> tuple[float, float]:
        setpoint, actual = self.query("ch:it").split()[:2]
        return float(setpoint), float(actual)

    def co2(self) -> tuple[float, float]:
        setpoint, actual = self.query("ch:ic").split()[:2]
        return float(setpoint), float(actual)

    def probe_slot_occupancy(self, slot: int) -> tuple[bool, str | None]:
        """Physical occupancy test: pick the plate and put it straight back.

        Returns (occupied, plate_id). The shovel sensor (bit 0x10) is the only
        reliable detector on this unit - see hardware notes.
        """
        if self.status().shovel_occupied:
            raise CytomatError("shovel is occupied - cannot probe a slot")
        self.action(f"mv:sw {slot:03d}")
        picked = self.status().shovel_occupied
        if not picked:
            self.ledger.release(slot)
            return False, None
        plate_id = self.read_barcode(slot)
        self.action(f"mv:ws {slot:03d}")
        if self.status().shovel_occupied:
            raise PlateNotReturnedError(
                f"plate from slot {slot:03d} could not be put back - shovel still occupied")
        self.ledger.book(slot, plate_id or f"UNKNOWN:{slot:03d}")
        return True, plate_id

    def inventory(self, slots: list[int],
                  progress: Callable[[int, int, bool, str | None], None] | None = None
                  ) -> dict[int, bool]:
        result: dict[int, bool] = {}
        for index, slot in enumerate(slots, start=1):
            try:
                occupied, plate_id = self.probe_slot_occupancy(slot)
            except CytomatError:
                raise
            result[slot] = occupied
            if progress:
                progress(index, len(slots), occupied, plate_id)
        return result

