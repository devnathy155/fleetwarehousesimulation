"""Tests for MovementCoordinator authorisation and collision handling."""

import unittest

from warehouse_sim.enums import CellType, LoadSize, OrderStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.order import Order
from warehouse_sim.robots.drone_scanner import DroneScanner
from warehouse_sim.robots.forklift_robot import ForkliftRobot
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.routing.iterative_planner import IterativePlanner
from route_helpers import make_warehouse


class MovementCoordinatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.warehouse = make_warehouse(4, 3)
        self.robot = PickerRobot("picker", self.warehouse.get_cell(0, 1), 100)
        self.coordinator = MovementCoordinator(self.warehouse, [self.robot])

    def test_valid_construction_and_controlled_access(self) -> None:
        self.assertIs(self.coordinator.warehouse, self.warehouse)
        self.assertEqual(len(self.coordinator.occupancy), 1)
        self.assertEqual(self.coordinator.reservations, {})
        self.assertIn("robots=1", repr(self.coordinator))
        with self.assertRaises(TypeError):
            self.coordinator.occupancy["x"] = "robot"  # type: ignore[index]

    def test_constructor_validates_types_and_planner(self) -> None:
        with self.assertRaises(TypeError):
            MovementCoordinator(object())  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            MovementCoordinator(self.warehouse, object())  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            MovementCoordinator(self.warehouse, route_planner=object())  # type: ignore[arg-type]

    def test_registration_validates_unique_ids_positions_and_layers(self) -> None:
        duplicate_id = PickerRobot("picker", self.warehouse.get_cell(1, 1), 100)
        with self.assertRaises(ValueError):
            self.coordinator.register_robot(duplicate_id)
        same_cell = PickerRobot("same-cell", self.robot.position, 100)
        with self.assertRaises(ValueError):
            self.coordinator.register_robot(same_cell)
        with self.assertRaises(TypeError):
            self.coordinator.register_robot(object())  # type: ignore[arg-type]

        outside = PickerRobot("outside", GridCell(99, 99, CellType.FLOOR), 100)
        with self.assertRaises(ValueError):
            self.coordinator.register_robot(outside)
        blocked_warehouse = make_warehouse(3, 3, blocked={(1, 1)})
        blocked = PickerRobot("blocked", blocked_warehouse.get_cell(1, 1), 100)
        with self.assertRaises(ValueError):
            MovementCoordinator(blocked_warehouse, [blocked])

        drone = DroneScanner("drone", self.robot.position, 100, 3)
        self.coordinator.register_robot(drone)
        self.assertEqual(len(self.coordinator.occupancy), 2)

    def test_successful_reservation_and_execution_updates_consistently(self) -> None:
        destination = self.warehouse.get_cell(1, 1)
        self.assertTrue(self.coordinator.reserve_move("picker", destination))
        self.assertEqual(len(self.coordinator.reservations), 1)
        self.assertIs(self.robot.position, self.warehouse.get_cell(0, 1))
        self.assertTrue(self.coordinator.execute_move("picker", destination))
        self.assertIs(self.robot.position, destination)
        self.assertEqual(len(self.coordinator.reservations), 0)
        self.assertIn(("ground", (1, 1)), self.coordinator.occupancy)
        self.assertNotIn(("ground", (0, 1)), self.coordinator.occupancy)

    def test_competing_reservations_and_safe_release(self) -> None:
        other = ForkliftRobot("forklift", self.warehouse.get_cell(2, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [self.robot, other])
        target = self.warehouse.get_cell(1, 1)
        self.assertTrue(coordinator.reserve_move("picker", target))
        self.assertFalse(coordinator.reserve_move("forklift", self.warehouse.get_cell(1, 1)))
        self.assertEqual(coordinator.last_conflict, (1, 1))
        coordinator.release_reservation("picker", target)
        self.assertEqual(coordinator.reservations, {})
        with self.assertRaises(ValueError):
            coordinator.release_reservation("picker", target)

    def test_unauthorised_execution_and_invalid_requests_do_not_move(self) -> None:
        original = self.robot.position
        adjacent = self.warehouse.get_cell(1, 1)
        self.assertFalse(self.coordinator.execute_move("picker", adjacent))
        self.assertIs(self.robot.position, original)
        with self.assertRaises(ValueError):
            self.coordinator.reserve_move("picker", self.warehouse.get_cell(2, 1))
        with self.assertRaises(ValueError):
            self.coordinator.request_move(
                "picker", self.warehouse.get_cell(2, 1), allow_alternative=False
            )
        with self.assertRaises(TypeError):
            self.coordinator.request_move("picker", (1, 1))  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            self.coordinator.request_move(
                "picker", GridCell(99, 99, CellType.FLOOR)
            )
        self.assertIs(self.robot.position, original)

    def test_unknown_ids_and_same_cell_requests_are_handled(self) -> None:
        with self.assertRaises(TypeError):
            self.coordinator.get_robot(4)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            self.coordinator.get_robot("missing")
        current = self.robot.position
        self.assertTrue(self.coordinator.reserve_move("picker", current))
        self.assertTrue(self.coordinator.execute_move("picker", current))
        self.assertTrue(self.coordinator.request_move("picker", current))

    def test_reservation_release_checks_ownership(self) -> None:
        other = PickerRobot("other", self.warehouse.get_cell(2, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [self.robot, other])
        target = self.warehouse.get_cell(1, 1)
        self.assertTrue(coordinator.reserve_move("picker", target))
        with self.assertRaises(ValueError):
            coordinator.release_reservation("other", target)

    def test_controlled_position_guard_rejects_invalid_value(self) -> None:
        with self.assertRaises(TypeError):
            self.robot._apply_authorized_position(object())  # type: ignore[arg-type]

    def test_blocked_and_robot_specific_restrictions_are_rejected(self) -> None:
        blocked_warehouse = make_warehouse(3, 3, blocked={(1, 1)})
        picker = PickerRobot("picker", blocked_warehouse.get_cell(0, 1), 100)
        coordinator = MovementCoordinator(blocked_warehouse, [picker])
        self.assertFalse(
            coordinator.request_move("picker", blocked_warehouse.get_cell(1, 1))
        )
        narrow_warehouse = make_warehouse(3, 3, narrow={(1, 1)})
        forklift = ForkliftRobot("forklift", narrow_warehouse.get_cell(0, 1), 100)
        forklift_coordinator = MovementCoordinator(narrow_warehouse, [forklift])
        self.assertFalse(
            forklift_coordinator.request_move("forklift", narrow_warehouse.get_cell(1, 1))
        )

    def test_head_on_swap_is_rejected(self) -> None:
        second = PickerRobot("second", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [self.robot, second])
        self.assertFalse(
            coordinator.request_move("picker", self.warehouse.get_cell(1, 1))
        )
        self.assertFalse(
            coordinator.request_move("second", self.warehouse.get_cell(0, 1))
        )
        self.assertIs(self.robot.position, self.warehouse.get_cell(0, 1))
        self.assertIs(second.position, self.warehouse.get_cell(1, 1))

    def test_ground_and_air_occupancy_are_separate(self) -> None:
        drone = DroneScanner("drone", self.robot.position, 100, 3)
        self.coordinator.register_robot(drone)
        self.assertIn(("ground", (0, 1)), self.coordinator.occupancy)
        self.assertIn(("air", (0, 1)), self.coordinator.occupancy)

    def test_alternative_route_moves_only_one_authorised_step(self) -> None:
        blocker = ForkliftRobot("blocker", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [self.robot, blocker])
        destination = self.warehouse.get_cell(3, 1)
        self.assertTrue(coordinator.request_move("picker", destination))
        self.assertGreater(len(coordinator.last_alternative_route), 1)
        self.assertNotEqual(self.robot.position, destination)
        self.assertEqual(abs(self.robot.position.x - 0) + abs(self.robot.position.y - 1), 1)

    def test_alternative_route_can_be_unavailable(self) -> None:
        warehouse = make_warehouse(3, 1)
        picker = PickerRobot("picker", warehouse.get_cell(0, 0), 100)
        blocker = ForkliftRobot("blocker", warehouse.get_cell(1, 0), 100)
        coordinator = MovementCoordinator(warehouse, [picker, blocker])
        self.assertFalse(coordinator.request_move("picker", warehouse.get_cell(2, 0)))
        self.assertIs(picker.position, warehouse.get_cell(0, 0))

    def test_refused_movement_preserves_order_state(self) -> None:
        order = Order(
            "order-1",
            self.warehouse.get_cell(0, 1),
            self.warehouse.get_cell(3, 2),
            LoadSize.SMALL,
        )
        self.robot.assign_order(order, 1)
        blocker = ForkliftRobot("blocker", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [self.robot, blocker])
        original_status = order.status
        self.assertFalse(coordinator.request_move("picker", self.warehouse.get_cell(1, 1)))
        self.assertEqual(order.status, original_status)
        self.assertIs(self.robot.current_order, order)

    def test_repeated_decisions_are_deterministic(self) -> None:
        first = MovementCoordinator(self.warehouse, [self.robot])
        first_result = first.request_move("picker", self.warehouse.get_cell(3, 1))
        second_robot = PickerRobot("picker", self.warehouse.get_cell(0, 1), 100)
        second = MovementCoordinator(self.warehouse, [second_robot])
        second_result = second.request_move("picker", self.warehouse.get_cell(3, 1))
        self.assertEqual(first_result, second_result)
        self.assertEqual(self.robot.position.get_position(), second_robot.position.get_position())

    def test_position_has_no_public_setter(self) -> None:
        with self.assertRaises(AttributeError):
            self.robot.position = self.warehouse.get_cell(1, 1)  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
