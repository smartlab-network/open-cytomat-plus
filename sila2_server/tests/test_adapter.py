"""Offline unit tests for the Cytomat adapter (no hardware, no sila2 runtime)."""

import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cytomat_sila.adapter as adapter_mod
from cytomat_sila.adapter import CytomatDevice, InMemoryLedger
from cytomat_sila.errors import (PlateNotReturnedError, ProcedureTimeoutError,
                                 SlotOccupiedError, TransferStationEmptyError,
                                 UnknownSlotError)
from cytomat_sila.transport import FakeTransport

adapter_mod.time.sleep = lambda s: None  # keep the suite fast


def make_device(fake, **kwargs):
    kwargs.setdefault("settle_s", 0)
    kwargs.setdefault("busy_timeout_s", 1.0)
    kwargs.setdefault("retries", 2)
    kwargs.setdefault("poll_s", 0.001)
    return CytomatDevice(fake, **kwargs)


class NoReturnFake(FakeTransport):
    """Simulates a plate that cannot be dropped back into its slot."""

    def exchange(self, command):
        response = super().exchange(command)
        if command.startswith("mv:ws") and response.startswith("ok"):
            slot = int(command.split()[1])
            self.plates.pop(slot, None)
            self._shovel_plate = "LEFTOVER"
        return response


class LifecycleTests(unittest.TestCase):
    def test_initialize_retries_once_on_busy(self):
        fake = FakeTransport(busy_ticks=0, reject_next=["er 01"])
        device = make_device(fake)
        device.initialize()
        self.assertEqual(fake.calls.count("ll:in"), 2)

    def test_reset_errors_returns_error_register(self):
        fake = FakeTransport(busy_ticks=0)
        device = make_device(fake)
        self.assertEqual(device.reset_errors(), 0)

    def test_unknown_slot_raises(self):
        fake = FakeTransport(busy_ticks=0)
        device = make_device(fake)
        with self.assertRaises(UnknownSlotError):
            device.move_handler_to_slot(50)

    def test_procedure_timeout_when_never_idle(self):
        fake = FakeTransport(busy_ticks=10_000_000)
        fake.exchange("ll:in")  # arm the busy flag
        device = make_device(fake)
        with self.assertRaises(ProcedureTimeoutError):
            device.wait_idle(timeout_s=0.05)


class StoreTests(unittest.TestCase):
    def test_store_books_and_stores(self):
        fake = FakeTransport(busy_ticks=0)
        fake.place_plate_on_transfer("PLATE-X")
        device = make_device(fake)
        stored = device.store_transfer_plate(3, "PLATE-X")
        self.assertEqual(stored, "PLATE-X")
        self.assertEqual(fake.plates, {3: "PLATE-X"})
        self.assertTrue(device.ledger.is_occupied(3))

    def test_store_refuses_occupied_slot_without_moving(self):
        fake = FakeTransport(busy_ticks=0)
        fake.place_plate_on_transfer("B")
        ledger = InMemoryLedger({3: "A"})
        device = make_device(fake, ledger=ledger)
        with self.assertRaises(SlotOccupiedError):
            device.store_transfer_plate(3, "B")
        self.assertNotIn("mv:ts 003", fake.calls)

    def test_store_rejected_moves_nothing_and_rolls_back(self):
        fake = FakeTransport(busy_ticks=0, reject_next=["er 31"])
        fake.place_plate_on_transfer("B")
        device = make_device(fake)
        with self.assertRaises(TransferStationEmptyError):
            device.store_transfer_plate(3, "B")
        self.assertFalse(device.ledger.is_occupied(3))
        self.assertEqual(fake.plates, {})

    def test_store_requires_plate_on_transfer(self):
        fake = FakeTransport(busy_ticks=0)
        device = make_device(fake)
        with self.assertRaises(TransferStationEmptyError):
            device.store_transfer_plate(3, "B")
        self.assertNotIn("mv:ts 003", fake.calls)

    def test_eject_frees_slot_and_parks_on_transfer(self):
        fake = FakeTransport(slots_with_plates={2: "A"}, busy_ticks=0)
        ledger = InMemoryLedger({2: "A"})
        device = make_device(fake, ledger=ledger)
        device.eject_slot_to_transfer(2)
        self.assertFalse(device.ledger.is_occupied(2))
        self.assertEqual(fake.plates, {})
        self.assertEqual(fake._transfer_plate, "A")


class InventoryTests(unittest.TestCase):
    def test_inventory_picks_reports_and_returns_plates(self):
        fake = FakeTransport(slots_with_plates={2: "A", 4: "B"}, busy_ticks=1)
        device = make_device(fake)
        progress = []
        result = device.inventory([2, 3, 4],
                                  progress=lambda i, n, o, p: progress.append((i, n, o)))
        self.assertEqual(result, {2: True, 3: False, 4: True})
        self.assertEqual(fake.plates, {2: "A", 4: "B"})
        self.assertEqual(progress, [(1, 3, True), (2, 3, False), (3, 3, True)])
        # the plate is on the shovel while the barcode is queried, so the id is
        # unknown - this documents the real limitation of this unit's scanner
        self.assertEqual(device.ledger.snapshot(),
                         {2: "UNKNOWN:002", 4: "UNKNOWN:004"})

    def test_inventory_put_back_failure_raises(self):
        fake = NoReturnFake(slots_with_plates={2: "A"}, busy_ticks=0)
        device = make_device(fake)
        with self.assertRaises(PlateNotReturnedError):
            device.inventory([2])


class ConcurrencyTests(unittest.TestCase):
    def test_parallel_status_reads_are_serialized(self):
        fake = FakeTransport(busy_ticks=0)
        device = make_device(fake)
        results, errors = [], []

        def worker():
            try:
                results.append(device.status().idle)
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(results, [True] * 20)
        self.assertEqual(fake.calls.count("ch:bs"), 20)


if __name__ == "__main__":
    unittest.main()
