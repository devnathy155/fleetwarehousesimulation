"""Tests for OrderManager queueing, ownership and robot selection."""

import unittest

from warehouse_sim.enums import CellType, LoadSize, OrderStatus, RobotStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.order import Order
from warehouse_sim.order_manager import OrderManager
from warehouse_sim.robots.drone_scanner import DroneScanner
from warehouse_sim.robots.forklift_robot import ForkliftRobot
from warehouse_sim.robots.picker_robot import PickerRobot
from route_helpers import make_warehouse


class OrderManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.warehouse = make_warehouse(6, 3)
        self.picker = PickerRobot("picker", self.warehouse.get_cell(0, 1), 100)
        self.forklift = ForkliftRobot("forklift", self.warehouse.get_cell(4, 1), 100)
        self.drone = DroneScanner("drone", self.warehouse.get_cell(1, 2), 100, 3)
        self.manager = OrderManager(
            self.warehouse, [self.picker, self.forklift, self.drone]
        )

    def order(
        self,
        order_id: str = "order-1",
        pickup: tuple[int, int] = (4, 0),
        delivery: tuple[int, int] = (5, 2),
        load_size: LoadSize = LoadSize.SMALL,
    ) -> Order:
        return Order(
            order_id,
            self.warehouse.get_cell(*pickup),
            self.warehouse.get_cell(*delivery),
            load_size,
        )

    def test_constructor_validates_warehouse_robot_list_and_ids(self) -> None:
        with self.assertRaises(TypeError):
            OrderManager(object(), [])  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            OrderManager(self.warehouse, object())  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            OrderManager(self.warehouse, [object()])  # type: ignore[list-item]
        duplicate = PickerRobot("picker", self.warehouse.get_cell(2, 1), 100)
        with self.assertRaises(ValueError):
            OrderManager(self.warehouse, [self.picker, duplicate])

    def test_public_robot_and_warehouse_accessors_are_controlled(self) -> None:
        self.assertIs(self.manager.warehouse, self.warehouse)
        self.assertEqual(self.manager.robots, (self.picker, self.forklift, self.drone))

    def test_add_order_and_pending_queue_are_deterministic(self) -> None:
        first = self.order()
        second = self.order("order-2", pickup=(3, 0))
        self.manager.add_order(first)
        self.manager.add_order(second)
        self.assertIs(self.manager.get_next_order(), first)
        self.assertEqual(self.manager.pending_orders, (first, second))
        self.assertIn("pending=2", repr(self.manager))
        with self.assertRaises(ValueError):
            self.manager.add_order(self.order())

    def test_invalid_order_and_empty_queue(self) -> None:
        self.assertIsNone(self.manager.get_next_order())
        self.assertIsNone(self.manager.assign_order())
        with self.assertRaises(TypeError):
            self.manager.add_order(object())  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            self.manager.get_order(4)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            self.manager.get_order("missing")
        with self.assertRaises(TypeError):
            self.manager.select_robot(object())  # type: ignore[arg-type]
        assigned = self.order("already-assigned")
        assigned.assign("external-robot", 1)
        with self.assertRaises(ValueError):
            self.manager.add_order(assigned)

    def test_selects_closest_suitable_robot(self) -> None:
        order = self.order(pickup=(4, 0), load_size=LoadSize.LARGE)
        self.manager.add_order(order)
        self.assertIs(self.manager.select_robot(order), self.forklift)
        assigned = self.manager.assign_order(assignment_tick=2)
        self.assertIs(assigned, order)
        self.assertIs(order.assigned_robot_id, "forklift")
        self.assertIs(self.forklift.current_order, order)
        self.assertEqual(self.forklift.state, RobotStatus.PICKING)
        self.assertEqual(self.manager.get_assigned_orders(), (order,))

    def test_small_order_excludes_drone_and_busy_robot(self) -> None:
        first = self.order("order-1", pickup=(4, 0))
        second = self.order("order-2", pickup=(4, 2))
        self.manager.add_order(first)
        self.manager.add_order(second)
        self.assertIs(self.manager.assign_order(), first)
        self.assertIs(self.forklift.current_order, first)
        self.assertIs(self.manager.select_robot(second), self.picker)

    def test_equal_distance_uses_registration_order(self) -> None:
        first_robot = PickerRobot("first", self.warehouse.get_cell(1, 1), 100)
        second_robot = PickerRobot("second", self.warehouse.get_cell(3, 1), 100)
        manager = OrderManager(self.warehouse, [first_robot, second_robot])
        order = self.order(pickup=(2, 1))
        manager.add_order(order)
        self.assertIs(manager.select_robot(order), first_robot)

    def test_robot_at_pickup_has_zero_distance_priority(self) -> None:
        robot = PickerRobot("at-pickup", self.warehouse.get_cell(4, 0), 100)
        manager = OrderManager(self.warehouse, [robot, self.picker])
        order = self.order(pickup=(4, 0))
        manager.add_order(order)
        self.assertIs(manager.select_robot(order), robot)

    def test_non_pending_order_cannot_be_assigned_again(self) -> None:
        order = self.order()
        self.manager.add_order(order)
        self.manager.assign_order(order)
        with self.assertRaises(ValueError):
            self.manager.assign_order(order)

    def test_assignment_of_specific_unknown_order_is_rejected(self) -> None:
        with self.assertRaises(TypeError):
            self.manager.assign_order(object())  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            self.manager.assign_order(self.order("not-registered"))

    def test_unassigned_order_cannot_be_started_or_released(self) -> None:
        order = self.order()
        self.manager.add_order(order)
        with self.assertRaises(ValueError):
            self.manager.start_order(order.order_id, 1)
        with self.assertRaises(ValueError):
            self.manager.release_order(order.order_id)

    def test_unreachable_pickup_has_no_suitable_robot(self) -> None:
        warehouse = make_warehouse(
            5, 3, blocked={(2, 0), (2, 1), (2, 2)}
        )
        robot = PickerRobot("picker", warehouse.get_cell(0, 1), 100)
        manager = OrderManager(warehouse, [robot])
        order = Order(
            "blocked-order",
            warehouse.get_cell(3, 1),
            warehouse.get_cell(4, 1),
            LoadSize.SMALL,
        )
        manager.add_order(order)
        self.assertIsNone(manager.select_robot(order))
        self.assertIsNone(manager.assign_order())
        self.assertEqual(manager.pending_orders, (order,))

    def test_out_of_bounds_or_blocked_pickups_are_not_suitable(self) -> None:
        outside_robot = PickerRobot("outside", self.warehouse.get_cell(0, 0), 100)
        outside_manager = OrderManager(self.warehouse, [outside_robot])
        outside_order = Order(
            "outside-order",
            GridCell(99, 99, CellType.FLOOR),
            self.warehouse.get_cell(1, 1),
            LoadSize.SMALL,
        )
        self.assertIsNone(outside_manager.select_robot(outside_order))

        blocked_warehouse = make_warehouse(3, 3, blocked={(1, 1)})
        blocked_robot = PickerRobot("blocked", blocked_warehouse.get_cell(0, 0), 100)
        blocked_manager = OrderManager(blocked_warehouse, [blocked_robot])
        blocked_order = Order(
            "blocked-pickup",
            blocked_warehouse.get_cell(1, 1),
            blocked_warehouse.get_cell(2, 2),
            LoadSize.SMALL,
        )
        self.assertIsNone(blocked_manager.select_robot(blocked_order))

    def test_busy_robot_is_not_selected(self) -> None:
        first = self.order("order-1")
        second = self.order("order-2", pickup=(0, 2))
        self.manager.add_order(first)
        self.manager.add_order(second)
        self.manager.assign_order()
        self.assertIsNot(self.manager.select_robot(first), self.forklift)
        self.assertIsNotNone(self.manager.select_robot(second))

    def test_start_completion_and_duplicate_completion(self) -> None:
        order = self.order()
        self.manager.add_order(order)
        self.manager.assign_order(assignment_tick=1)
        self.manager.start_order(order.order_id, 2)
        self.assertEqual(order.status, OrderStatus.IN_PROGRESS)
        self.assertEqual(self.manager.get_in_progress_orders(), (order,))
        self.manager.mark_delivered(order.order_id, 5)
        self.assertEqual(order.status, OrderStatus.DELIVERED)
        self.assertEqual(self.manager.completed_orders, (order,))
        self.assertIsNone(self.forklift.current_order)
        with self.assertRaises(ValueError):
            self.manager.mark_delivered(order.order_id, 6)

    def test_release_requeues_and_allows_reassignment(self) -> None:
        order = self.order()
        self.manager.add_order(order)
        self.manager.assign_order()
        owner = order.assigned_robot_id
        self.manager.release_order(order.order_id)
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertIsNone(order.assigned_robot_id)
        self.assertEqual(self.manager.pending_orders, (order,))
        self.assertIsNone(self.forklift.current_order)
        self.assertNotEqual(owner, order.assigned_robot_id)
        self.assertIs(self.manager.assign_order(), order)

    def test_collection_access_is_protected(self) -> None:
        order = self.order()
        self.manager.add_order(order)
        with self.assertRaises(AttributeError):
            self.manager.pending_orders.append(order)  # type: ignore[attr-defined]
        with self.assertRaises(AttributeError):
            self.manager.robots.append(self.picker)  # type: ignore[attr-defined]

    def test_robot_assignment_interface_rejects_wrong_owner_and_busy_robot(self) -> None:
        order = self.order()
        with self.assertRaises(TypeError):
            self.picker.assign_order(object())  # type: ignore[arg-type]
        self.picker.assign_order(order, 1)
        with self.assertRaises(ValueError):
            self.picker.assign_order(self.order("other"), 2)
        other = self.order("other")
        with self.assertRaises(ValueError):
            self.picker.start_order(other, 2)
        with self.assertRaises(ValueError):
            self.picker.complete_order(other, 2)
        with self.assertRaises(ValueError):
            self.picker.requeue_order(other)


if __name__ == "__main__":
    unittest.main()
