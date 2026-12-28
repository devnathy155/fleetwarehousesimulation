"""Tests for ChargingDock reservation ownership and validation."""

import unittest

from warehouse_sim.charging_dock import ChargingDock
from warehouse_sim.enums import CellType
from warehouse_sim.grid import GridCell


class ChargingDockTests(unittest.TestCase):
    def make_location(self) -> GridCell:
        return GridCell(4, 5, CellType.CHARGING_DOCK)

    def make_dock(self) -> ChargingDock:
        return ChargingDock(self.make_location())

    def test_valid_construction(self) -> None:
        location = self.make_location()
        dock = ChargingDock(location)
        self.assertIs(dock.location, location)

    def test_invalid_location_type_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "location must be a GridCell"):
            ChargingDock("not a cell")  # type: ignore[arg-type]

    def test_non_charging_location_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "CHARGING_DOCK"):
            ChargingDock(GridCell(4, 5, CellType.FLOOR))

    def test_dock_is_initially_available(self) -> None:
        dock = self.make_dock()
        self.assertTrue(dock.is_available())
        self.assertIsNone(dock.reserved_by)

    def test_successful_reservation(self) -> None:
        dock = self.make_dock()
        dock.reserve("robot-1")
        self.assertFalse(dock.is_available())
        self.assertEqual(dock.reserved_by, "robot-1")

    def test_reservation_owner_is_preserved(self) -> None:
        dock = self.make_dock()
        dock.reserve("robot-1")
        self.assertEqual(dock.reserved_by, "robot-1")

    def test_reservation_conflict_is_rejected(self) -> None:
        dock = self.make_dock()
        dock.reserve("robot-1")
        with self.assertRaisesRegex(ValueError, "already reserved"):
            dock.reserve("robot-2")
        self.assertEqual(dock.reserved_by, "robot-1")

    def test_repeated_reservation_by_same_robot_is_rejected(self) -> None:
        dock = self.make_dock()
        dock.reserve("robot-1")
        with self.assertRaisesRegex(ValueError, "already reserved"):
            dock.reserve("robot-1")

    def test_successful_release_by_owner(self) -> None:
        dock = self.make_dock()
        dock.reserve("robot-1")
        dock.release("robot-1")
        self.assertTrue(dock.is_available())
        self.assertIsNone(dock.reserved_by)

    def test_release_by_another_robot_is_rejected(self) -> None:
        dock = self.make_dock()
        dock.reserve("robot-1")
        with self.assertRaisesRegex(ValueError, "does not own"):
            dock.release("robot-2")
        self.assertEqual(dock.reserved_by, "robot-1")

    def test_release_of_unreserved_dock_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "not reserved"):
            self.make_dock().release("robot-1")

    def test_non_string_robot_identifier_is_rejected(self) -> None:
        dock = self.make_dock()
        with self.assertRaisesRegex(TypeError, "robot_id must be a string"):
            dock.reserve(7)  # type: ignore[arg-type]
        with self.assertRaisesRegex(TypeError, "robot_id must be a string"):
            dock.release(None)  # type: ignore[arg-type]

    def test_empty_robot_identifier_is_rejected(self) -> None:
        dock = self.make_dock()
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            dock.reserve("")
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            dock.reserve("   ")

    def test_reserved_state_is_not_publicly_assignable(self) -> None:
        dock = self.make_dock()
        with self.assertRaises(AttributeError):
            dock.reserved_by = "robot-1"  # type: ignore[misc]

    def test_location_is_immutable(self) -> None:
        dock = self.make_dock()
        with self.assertRaises(AttributeError):
            dock.location = GridCell(1, 1, CellType.CHARGING_DOCK)  # type: ignore[misc]

    def test_repr_is_meaningful_before_and_after_reservation(self) -> None:
        dock = self.make_dock()
        self.assertIn("ChargingDock", repr(dock))
        self.assertIn("(4, 5)", repr(dock))
        dock.reserve("robot-1")
        self.assertIn("robot-1", repr(dock))


if __name__ == "__main__":
    unittest.main()
