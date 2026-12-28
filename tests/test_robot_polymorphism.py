"""Polymorphism tests for the three Phase 5 robot types."""

import unittest

from warehouse_sim.enums import CellType, LoadSize
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.robots.drone_scanner import DroneScanner
from warehouse_sim.robots.forklift_robot import ForkliftRobot
from warehouse_sim.robots.picker_robot import PickerRobot


class RobotPolymorphismTests(unittest.TestCase):
    def setUp(self) -> None:
        floor = GridCell(0, 0, CellType.FLOOR)
        self.robots: list[Robot] = [
            PickerRobot("picker", floor, 100),
            ForkliftRobot("forklift", floor, 100),
            DroneScanner("drone", floor, 100, scan_range=3),
        ]

    def test_all_types_share_the_robot_interface(self) -> None:
        for robot in self.robots:
            self.assertIsInstance(robot, Robot)
            self.assertTrue(callable(robot.perform_task))
            self.assertTrue(callable(robot.can_enter))
            self.assertTrue(callable(robot.can_carry))
            self.assertTrue(callable(robot.get_type))

    def test_overridden_behaviour_differs_by_robot_type(self) -> None:
        narrow = GridCell(0, 1, CellType.NARROW_AISLE)
        self.assertTrue(self.robots[0].can_enter(narrow))
        self.assertFalse(self.robots[1].can_enter(narrow))
        self.assertTrue(self.robots[2].can_enter(narrow))

    def test_load_capabilities_differ_polymorphically(self) -> None:
        results = [robot.can_carry(LoadSize.LARGE) for robot in self.robots]
        self.assertEqual(results, [False, True, False])

    def test_movement_layers_are_enforced(self) -> None:
        self.assertEqual(
            [robot.movement_layer for robot in self.robots],
            ["ground", "ground", "air"],
        )


if __name__ == "__main__":
    unittest.main()
