"""Tests for the recursive route planner."""

import unittest

from warehouse_sim.enums import CellType
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.forklift_robot import ForkliftRobot
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.routing.recursive_planner import RecursivePlanner
from route_helpers import make_warehouse


class RecursivePlannerTests(unittest.TestCase):
    def test_start_equal_destination_returns_single_cell(self) -> None:
        warehouse = make_warehouse(1, 1)
        cell = warehouse.get_cell(0, 0)
        route = RecursivePlanner().find_route(
            cell, cell, warehouse, PickerRobot("p", cell, 100)
        )
        self.assertEqual(route, [cell])

    def test_finds_connected_deterministic_route(self) -> None:
        warehouse = make_warehouse(4, 3)
        start = warehouse.get_cell(0, 1)
        destination = warehouse.get_cell(3, 1)
        robot = PickerRobot("p", start, 100)
        planner = RecursivePlanner()
        first = planner.find_route(start, destination, warehouse, robot)
        second = planner.find_route(start, destination, warehouse, robot)
        self.assertEqual(first, second)
        self.assertIsNotNone(first)
        self.assertEqual(first[0], start)
        self.assertEqual(first[-1], destination)
        self.assertTrue(all(a in warehouse.grid.get_neighbors(b) or a == b
                            for a, b in zip(first[1:], first)))

    def test_routes_around_obstacle(self) -> None:
        warehouse = make_warehouse(3, 3, blocked={(1, 1)})
        start = warehouse.get_cell(0, 1)
        destination = warehouse.get_cell(2, 1)
        route = RecursivePlanner().find_route(
            start, destination, warehouse, PickerRobot("p", start, 100)
        )
        self.assertIsNotNone(route)
        self.assertNotIn(warehouse.get_cell(1, 1), route)

    def test_unreachable_and_blocked_destination_return_none(self) -> None:
        warehouse = make_warehouse(
            3, 3, blocked={(1, 0), (1, 1), (1, 2), (2, 1)}
        )
        start = warehouse.get_cell(0, 1)
        destination = warehouse.get_cell(2, 1)
        robot = PickerRobot("p", start, 100)
        self.assertIsNone(
            RecursivePlanner().find_route(start, destination, warehouse, robot)
        )
        blocked = warehouse.get_cell(1, 1)
        self.assertIsNone(
            RecursivePlanner().find_route(start, blocked, warehouse, robot)
        )

    def test_respects_excluded_coordinates(self) -> None:
        warehouse = make_warehouse(3, 2)
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(2, 0)
        robot = PickerRobot("p", start, 100)
        route = RecursivePlanner().find_route(
            start, destination, warehouse, robot, excluded={(1, 0)}
        )
        self.assertIsNotNone(route)
        self.assertNotIn((1, 0), [cell.get_position() for cell in route])

    def test_respects_forklift_narrow_aisle_restriction(self) -> None:
        warehouse = make_warehouse(3, 2, narrow={(1, 0)})
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(2, 0)
        robot = ForkliftRobot("f", start, 100)
        route = RecursivePlanner().find_route(start, destination, warehouse, robot)
        self.assertIsNotNone(route)
        self.assertNotIn((1, 0), [cell.get_position() for cell in route])

    def test_rejects_invalid_and_out_of_bounds_inputs(self) -> None:
        warehouse = make_warehouse(2, 2)
        start = warehouse.get_cell(0, 0)
        robot = PickerRobot("p", start, 100)
        planner = RecursivePlanner()
        with self.assertRaises(TypeError):
            planner.find_route((0, 0), start, warehouse, robot)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            planner.find_route(
                start, GridCell(99, 99, CellType.FLOOR), warehouse, robot
            )


if __name__ == "__main__":
    unittest.main()
