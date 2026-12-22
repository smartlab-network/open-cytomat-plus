"""Offline tests for the fake PSS model (stands in for all hardware tests)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cytomat_sila.adapter import Status
from cytomat_sila.transport import FakeTransport


class StatusParsingTests(unittest.TestCase):
    def test_idle(self):
        status = Status.parse("bs 00")
        self.assertTrue(status.idle)
        self.assertFalse(status.error)
        self.assertFalse(status.transfer_occupied)

    def test_transfer_occupied(self):
        status = Status.parse("bs 80")
        self.assertTrue(status.transfer_occupied)
        self.assertTrue(status.idle)

    def test_busy_and_error(self):
        status = Status.parse("bs 0A")
        self.assertFalse(status.idle)
        self.assertTrue(status.error)

    def test_framing_is_cr_terminated_ascii(self):
        fake = FakeTransport()
        self.assertEqual(fake.exchange("ch:bs"), "bs 00")
        self.assertIn("ch:bs", fake.calls)


class FakeDeviceBehaviourTests(unittest.TestCase):
    def test_rejected_telegram_changes_nothing(self):
        fake = FakeTransport(slots_with_plates={2: "A"}, busy_ticks=0)
        response = fake.exchange("mv:ts 050")     # invalid slot
        self.assertEqual(response, "er 05")
        self.assertEqual(fake.plates, {2: "A"})

    def test_double_store_is_physically_forced(self):
        """Documents the bench finding: the PSS accepts storing into an
        occupied slot (the software layer must prevent this)."""
        fake = FakeTransport(slots_with_plates={2: "A"}, busy_ticks=0)
        fake.place_plate_on_transfer("B")
        self.assertTrue(fake.exchange("mv:ts 002").startswith("ok"))
        self.assertEqual(fake.plates[2], "STACKED")

    def test_busy_rejects_action(self):
        fake = FakeTransport(busy_ticks=3)
        fake.exchange("ll:in")                    # sets busy for 3 status reads
        self.assertEqual(fake.exchange("ll:in"), "er 01")

    def test_barcode_query(self):
        fake = FakeTransport(slots_with_plates={4: "PLATE-4"}, busy_ticks=0)
        self.assertEqual(fake.exchange("ch:sc 004"), "sc PLATE-4")
        self.assertEqual(fake.exchange("ch:sc 005"), "sc -")


if __name__ == "__main__":
    unittest.main()
