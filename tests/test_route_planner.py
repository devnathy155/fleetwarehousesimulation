"""Tests for the shared RoutePlanner contract and validation."""

import unittest

from warehouse_sim.grid import GridCell
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.routing.iterative_planner import IterativePlanner
from warehouse_sim.routing.recursive_planner import RecursivePlanner
from warehouse_sim.routing.route_planner import RoutePlanner
from route_helpers import make_warehouse


class RoutePlannerContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.warehouse = make_warehouse(3, 3)
        self.start = self.warehouse.get_cell(0, 0)
        self.destination = self.warehouse.get_cell(2, 2)
        self.robot = PickerRobot("p", self.start, 100)
        self.planner = RecursivePlanner()

    def test_abstract_interface_body_is_not_an_implementation(self) -> None:
        with self.assertRaises(NotImplementedError):
            RoutePlanner.find_route(
                self.planner,
                self.start,
                self.destination,
                self.warehouse,
                self.robot,
            )

    def test_invalid_warehouse_and_robot_types_are_rejected(self) -> None:
        with self.assertRaises(TypeError):
            self.planner.find_route(
                self.start, object(), self.warehouse, self.robot  # type: ignore[arg-type]
            )
        with self.assertRaises(TypeError):
            self.planner.find_route(
                self.start, self.destination, object(), self.robot  # type: ignore[arg-type]
            )
        with self.assertRaises(TypeError):
            self.planner.find_route(
                self.start, self.destination, self.warehouse, object()  # type: ignore[arg-type]
            )

    def test_invalid_excluded_container_and_coordinate_are_rejected(self) -> None:
        with self.assertRaises(TypeError):
            self.planner.find_route(
                self.start, self.destination, self.warehouse, self.robot, excluded=5  # type: ignore[arg-type]
            )
        with self.assertRaises(TypeError):
            self.planner.find_route(
                self.start, self.destination, self.warehouse, self.robot, excluded="(1, 1)"
            )
        with self.assertRaises(TypeError):
            self.planner.find_route(
                self.start,
                self.destination,
                self.warehouse,
                self.robot,
                excluded={(1, 2, 3)},
            )

    def test_excluded_start_or_destination_is_unreachable(self) -> None:
        self.assertIsNone(
            self.planner.find_route(
                self.start,
                self.destination,
                self.warehouse,
                self.robot,
                excluded={(0, 0)},
            )
        )
        self.assertIsNone(
            self.planner.find_route(
                self.start,
                self.destination,
                self.warehouse,
                self.robot,
                excluded={(2, 2)},
            )
        )

    def test_inaccessible_start_is_unreachable(self) -> None:
        warehouse = make_warehouse(3, 3, blocked={(1, 1)})
        blocked_start = warehouse.get_cell(1, 1)
        destination = warehouse.get_cell(2, 2)
        robot = PickerRobot("p", blocked_start, 100)
        self.assertIsNone(
            self.planner.find_route(blocked_start, destination, warehouse, robot)
        )

    def test_out_of_bounds_start_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.planner.find_route(
                GridCell(99, 99, self.start.cell_type),
                self.destination,
                self.warehouse,
                self.robot,
            )

    def test_iterative_planner_handles_preparation_failure(self) -> None:
        self.assertIsNone(
            IterativePlanner().find_route(
                self.start,
                self.destination,
                self.warehouse,
                self.robot,
                excluded={(0, 0)},
            )
        )

    def test_accepts_generator_of_exclusions(self) -> None:
        exclusions = ((x, 1) for x in (1,))
        route = self.planner.find_route(
            self.start,
            self.destination,
            self.warehouse,
            self.robot,
            excluded=exclusions,
        )
        self.assertIsNotNone(route)
        self.assertNotIn((1, 1), [cell.get_position() for cell in route])

    def test_detached_but_in_bounds_cells_are_canonicalised(self) -> None:
        detached_start = GridCell(0, 0, self.start.cell_type)
        detached_destination = GridCell(2, 2, self.destination.cell_type)
        route = self.planner.find_route(
            detached_start,
            detached_destination,
            self.warehouse,
            self.robot,
        )
        self.assertIsNotNone(route)
        self.assertIs(route[0], self.start)
        self.assertIs(route[-1], self.destination)


if __name__ == "__main__":
    unittest.main()
