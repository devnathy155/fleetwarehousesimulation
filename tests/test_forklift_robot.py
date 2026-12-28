"""Tests for ForkliftRobot."""

import unittest

from warehouse_sim.enums import CellType, LoadSize
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.forklift_robot import ForkliftRobot


class ForkliftRobotTests(unittest.TestCase):
    def cell(self, cell_type: CellType) -> GridCell:
        return GridCell(1, 1, cell_type)

    def robot(self, **overrides: object) -> ForkliftRobot:
        values: dict[str, object] = {
            "robot_id": "forklift-1",
            "position": self.cell(CellType.FLOOR),
            "battery": 80,
        }
        values.update(overrides)
        return ForkliftRobot(**values)  # type: ignore[arg-type]

    def test_inherits_robot_state_and_uses_ground_layer(self) -> None:
        robot = self.robot()
        self.assertEqual(robot.movement_layer, "ground")
        self.assertEqual(robot.robot_id, "forklift-1")

    def test_supports_small_and_large_loads(self) -> None:
        robot = self.robot()
        self.assertTrue(robot.can_carry(LoadSize.SMALL))
        self.assertTrue(robot.can_carry(LoadSize.LARGE))
        self.assertIs(robot.max_load, LoadSize.LARGE)

    def test_rejects_invalid_load_type(self) -> None:
        with self.assertRaises(TypeError):
            self.robot().can_carry("large")  # type: ignore[arg-type]

    def test_rejects_narrow_aisles_and_non_walkable_cells(self) -> None:
        robot = self.robot()
        self.assertFalse(robot.allow_narrow)
        self.assertFalse(robot.can_enter(self.cell(CellType.NARROW_AISLE)))
        self.assertFalse(robot.can_enter(self.cell(CellType.SHELF)))
        self.assertFalse(robot.can_enter(self.cell(CellType.BLOCKED)))
        self.assertTrue(robot.can_enter(self.cell(CellType.FLOOR)))
        self.assertTrue(robot.can_enter(self.cell(CellType.CHARGING_DOCK)))

    def test_rejects_invalid_cell_type(self) -> None:
        with self.assertRaises(TypeError):
            self.robot().can_enter(None)  # type: ignore[arg-type]

    def test_task_execution_requires_engine_context(self) -> None:
        with self.assertRaises(TypeError):
            self.robot().perform_task()

    def test_type_and_repr_are_meaningful(self) -> None:
        robot = self.robot()
        self.assertEqual(robot.get_type(), "ForkliftRobot")
        self.assertIn("ForkliftRobot", repr(robot))
        self.assertIn("large", repr(robot))
        self.assertIn("allow_narrow=False", repr(robot))


if __name__ == "__main__":
    unittest.main()
