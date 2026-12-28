"""Tests for the iterative route planner."""

import unittest

from warehouse_sim.enums import CellType
from warehouse_sim.robots.drone_scanner import DroneScanner
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.routing.iterative_planner import IterativePlanner
from route_helpers import make_warehouse


class IterativePlannerTests(unittest.TestCase):
    def test_start_equal_destination_returns_single_cell(self) -> None:
        warehouse = make_warehouse(1, 1)
        cell = warehouse.get_cell(0, 0)
        route = IterativePlanner().find_route(
            cell, cell, warehouse, PickerRobot("p", cell, 100)
        )
        self.assertEqual(route, [cell])

    def test_finds_route_without_recursion(self) -> None:
        warehouse = make_warehouse(5, 1)
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(4, 0)
        route = IterativePlanner().find_route(
            start, destination, warehouse, PickerRobot("p", start, 100)
        )
        self.assertEqual([cell.get_position() for cell in route or []],
                         [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)])

    def test_unreachable_destination_returns_none(self) -> None:
        warehouse = make_warehouse(3, 3, blocked={(1, 0), (1, 1), (1, 2)})
        start = warehouse.get_cell(0, 1)
        destination = warehouse.get_cell(2, 1)
        self.assertIsNone(
            IterativePlanner().find_route(
                start, destination, warehouse, PickerRobot("p", start, 100)
            )
        )

    def test_respects_exclusions_and_robot_restrictions(self) -> None:
        warehouse = make_warehouse(3, 2, narrow={(1, 0)})
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(2, 0)
        planner = IterativePlanner()
        route = planner.find_route(
            start,
            destination,
            warehouse,
            PickerRobot("p", start, 100),
            excluded={(1, 0)},
        )
        self.assertIsNotNone(route)
        self.assertNotIn((1, 0), [cell.get_position() for cell in route])
        drone = DroneScanner("d", start, 100, scan_range=2)
        self.assertIsNotNone(planner.find_route(start, destination, warehouse, drone))

    def test_rejects_invalid_excluded_coordinates(self) -> None:
        warehouse = make_warehouse(2, 2)
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(1, 1)
        robot = PickerRobot("p", start, 100)
        with self.assertRaises(TypeError):
            IterativePlanner().find_route(
                start, destination, warehouse, robot, excluded={(True, 0)}
            )
        with self.assertRaises(ValueError):
            IterativePlanner().find_route(
                start, destination, warehouse, robot, excluded={(3, 3)}
            )


if __name__ == "__main__":
    unittest.main()
