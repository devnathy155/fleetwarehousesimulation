"""Comparative contract tests for both route planners."""

import unittest

from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.routing.iterative_planner import IterativePlanner
from warehouse_sim.routing.recursive_planner import RecursivePlanner
from route_helpers import make_warehouse


class RoutePlannerComparisonTests(unittest.TestCase):
    def setUp(self) -> None:
        self.planners = (RecursivePlanner(), IterativePlanner())

    def test_both_planners_return_the_same_deterministic_route(self) -> None:
        warehouse = make_warehouse(5, 4, blocked={(2, 1), (2, 2)})
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(4, 3)
        robot = PickerRobot("p", start, 100)
        routes = [
            planner.find_route(start, destination, warehouse, robot)
            for planner in self.planners
        ]
        self.assertEqual(routes[0], routes[1])
        self.assertIsNotNone(routes[0])

    def test_both_planners_return_none_for_unreachable_route(self) -> None:
        warehouse = make_warehouse(
            4, 3, blocked={(1, 0), (1, 1), (1, 2), (2, 1)}
        )
        start = warehouse.get_cell(0, 1)
        destination = warehouse.get_cell(3, 1)
        robot = PickerRobot("p", start, 100)
        for planner in self.planners:
            self.assertIsNone(planner.find_route(start, destination, warehouse, robot))

    def test_route_continuity_and_endpoints(self) -> None:
        warehouse = make_warehouse(6, 6)
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(5, 5)
        robot = PickerRobot("p", start, 100)
        for planner in self.planners:
            route = planner.find_route(start, destination, warehouse, robot)
            self.assertIsNotNone(route)
            self.assertEqual(route[0], start)
            self.assertEqual(route[-1], destination)
            for previous, current in zip(route, route[1:]):
                self.assertIn(current, warehouse.grid.get_neighbors(previous))

    def test_large_layout_completes_for_both_planners(self) -> None:
        warehouse = make_warehouse(25, 25)
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(24, 24)
        robot = PickerRobot("p", start, 100)
        for planner in self.planners:
            route = planner.find_route(start, destination, warehouse, robot)
            self.assertIsNotNone(route)
            self.assertEqual(route[0], start)
            self.assertEqual(route[-1], destination)


if __name__ == "__main__":
    unittest.main()
