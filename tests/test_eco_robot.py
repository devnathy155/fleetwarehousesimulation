"""Unit tests for the personalised EcoRobot variant."""

import math
import unittest

from tests.route_helpers import make_warehouse
from warehouse_sim.enums import CellType, LoadSize, RobotStatus
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.robots.eco_robot import EcoRobot


class EcoRobotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.warehouse = make_warehouse(
            5, 2, narrow={(1, 0)}, shelves={(2, 0)}, blocked={(3, 0)}, dock_positions={(0, 0)}
        )

    def test_inherits_robot_and_has_stable_type(self) -> None:
        robot = EcoRobot("eco", self.warehouse.get_cell(0, 1), 80)
        self.assertIsInstance(robot, Robot)
        self.assertEqual(robot.get_type(), "EcoRobot")
        self.assertIn("EcoRobot", repr(robot))
        self.assertEqual(robot.movement_layer, "ground")
        self.assertEqual(robot.movement_energy_cost, 0.5)

    def test_constructor_rejects_invalid_fractional_values(self) -> None:
        with self.assertRaises(ValueError):
            EcoRobot("eco", self.warehouse.get_cell(0, 1), math.nan)
        with self.assertRaises(ValueError):
            EcoRobot("eco", self.warehouse.get_cell(0, 1), math.inf)
        with self.assertRaises(TypeError):
            EcoRobot("eco", self.warehouse.get_cell(0, 1), True)
        with self.assertRaises(ValueError):
            EcoRobot("eco", self.warehouse.get_cell(0, 1), 80, movement_energy_cost=0)

    def test_load_and_cell_restrictions(self) -> None:
        robot = EcoRobot("eco", self.warehouse.get_cell(0, 1), 80)
        self.assertTrue(robot.can_carry(LoadSize.SMALL))
        self.assertFalse(robot.can_carry(LoadSize.LARGE))
        for position in ((0, 1), (1, 0), (0, 0)):
            self.assertTrue(robot.can_enter(self.warehouse.get_cell(*position)))
        self.assertFalse(robot.can_enter(self.warehouse.get_cell(2, 0)))
        self.assertFalse(robot.can_enter(self.warehouse.get_cell(3, 0)))

    def test_successful_move_consumes_half_point(self) -> None:
        robot = EcoRobot("eco", self.warehouse.get_cell(0, 1), 10.0)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        self.assertTrue(coordinator.request_move("eco", self.warehouse.get_cell(1, 1)))
        self.assertEqual(robot.battery, 9.5)

    def test_refused_move_does_not_consume_energy(self) -> None:
        robot = EcoRobot("eco", self.warehouse.get_cell(0, 1), 0.25)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        self.assertFalse(coordinator.request_move("eco", self.warehouse.get_cell(1, 1)))
        self.assertEqual(robot.battery, 0.25)

    def test_strict_threshold_boundaries(self) -> None:
        at = EcoRobot("at", self.warehouse.get_cell(0, 1), 20)
        below = EcoRobot("below", self.warehouse.get_cell(1, 1), 19.5)
        above = EcoRobot("above", self.warehouse.get_cell(2, 1), 20.5)
        self.assertFalse(at.requires_charging)
        self.assertTrue(below.requires_charging)
        self.assertFalse(above.requires_charging)

    def test_invalid_load_type_is_rejected(self) -> None:
        robot = EcoRobot("eco", self.warehouse.get_cell(0, 1), 80)
        with self.assertRaises(TypeError):
            robot.can_carry("small")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
