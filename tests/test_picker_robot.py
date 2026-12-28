"""Tests for PickerRobot."""

import unittest

from warehouse_sim.enums import CellType, LoadSize
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.picker_robot import PickerRobot


class PickerRobotTests(unittest.TestCase):
    def cell(self, cell_type: CellType) -> GridCell:
        return GridCell(1, 1, cell_type)

    def robot(self, **overrides: object) -> PickerRobot:
        values: dict[str, object] = {
            "robot_id": "picker-1",
            "position": self.cell(CellType.FLOOR),
            "battery": 80,
        }
        values.update(overrides)
        return PickerRobot(**values)  # type: ignore[arg-type]

    def test_inherits_robot_state_and_uses_ground_layer(self) -> None:
        robot = self.robot()
        self.assertEqual(robot.robot_id, "picker-1")
        self.assertEqual(robot.movement_layer, "ground")
        self.assertIsInstance(robot, PickerRobot)

    def test_supports_small_load_only(self) -> None:
        robot = self.robot()
        self.assertTrue(robot.can_carry(LoadSize.SMALL))
        self.assertFalse(robot.can_carry(LoadSize.LARGE))
        self.assertIs(robot.max_load, LoadSize.SMALL)

    def test_rejects_invalid_load_type(self) -> None:
        with self.assertRaises(TypeError):
            self.robot().can_carry("small")  # type: ignore[arg-type]

    def test_can_enter_walkable_ground_cells(self) -> None:
        robot = self.robot()
        self.assertTrue(robot.can_enter(self.cell(CellType.FLOOR)))
        self.assertTrue(robot.can_enter(self.cell(CellType.CHARGING_DOCK)))
        self.assertTrue(robot.can_enter(self.cell(CellType.NARROW_AISLE)))
        self.assertFalse(robot.can_enter(self.cell(CellType.SHELF)))
        self.assertFalse(robot.can_enter(self.cell(CellType.BLOCKED)))

    def test_rejects_invalid_cell_type(self) -> None:
        with self.assertRaises(TypeError):
            self.robot().can_enter((1, 1))  # type: ignore[arg-type]

    def test_task_execution_requires_engine_context(self) -> None:
        with self.assertRaises(TypeError):
            self.robot().perform_task()

    def test_type_and_repr_are_meaningful(self) -> None:
        robot = self.robot()
        self.assertEqual(robot.get_type(), "PickerRobot")
        self.assertIn("PickerRobot", repr(robot))
        self.assertIn("small", repr(robot))


if __name__ == "__main__":
    unittest.main()
