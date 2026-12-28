"""Tests for DroneScanner."""

import unittest

from warehouse_sim.enums import CellType, LoadSize
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.drone_scanner import DroneScanner


class DroneScannerTests(unittest.TestCase):
    def cell(self, cell_type: CellType) -> GridCell:
        return GridCell(1, 1, cell_type)

    def robot(self, **overrides: object) -> DroneScanner:
        values: dict[str, object] = {
            "robot_id": "drone-1",
            "position": self.cell(CellType.FLOOR),
            "battery": 80,
            "scan_range": 5,
        }
        values.update(overrides)
        return DroneScanner(**values)  # type: ignore[arg-type]

    def test_uses_air_layer_and_preserves_scan_range(self) -> None:
        robot = self.robot()
        self.assertEqual(robot.movement_layer, "air")
        self.assertEqual(robot.scan_range, 5)

    def test_scan_range_requires_positive_integer(self) -> None:
        with self.assertRaises(TypeError):
            self.robot(scan_range=True)
        with self.assertRaises(TypeError):
            self.robot(scan_range=2.5)
        with self.assertRaises(ValueError):
            self.robot(scan_range=0)
        with self.assertRaises(ValueError):
            self.robot(scan_range=-1)

    def test_cannot_carry_packages(self) -> None:
        robot = self.robot()
        self.assertFalse(robot.can_carry(LoadSize.SMALL))
        self.assertFalse(robot.can_carry(LoadSize.LARGE))
        with self.assertRaises(TypeError):
            robot.can_carry("small")  # type: ignore[arg-type]

    def test_air_access_excludes_only_blocked_cells(self) -> None:
        robot = self.robot()
        self.assertTrue(robot.can_enter(self.cell(CellType.FLOOR)))
        self.assertTrue(robot.can_enter(self.cell(CellType.SHELF)))
        self.assertTrue(robot.can_enter(self.cell(CellType.CHARGING_DOCK)))
        self.assertTrue(robot.can_enter(self.cell(CellType.NARROW_AISLE)))
        self.assertFalse(robot.can_enter(self.cell(CellType.BLOCKED)))

    def test_rejects_invalid_cell_type(self) -> None:
        with self.assertRaises(TypeError):
            self.robot().can_enter((1, 1))  # type: ignore[arg-type]

    def test_scanning_requires_warehouse_context(self) -> None:
        robot = self.robot()
        with self.assertRaises(TypeError):
            robot.perform_task()
        with self.assertRaises(TypeError):
            robot.scan_area()

    def test_type_and_repr_are_meaningful(self) -> None:
        robot = self.robot()
        self.assertEqual(robot.get_type(), "DroneScanner")
        self.assertIn("DroneScanner", repr(robot))
        self.assertIn("scan_range=5", repr(robot))


if __name__ == "__main__":
    unittest.main()
