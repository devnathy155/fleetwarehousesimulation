"""Phase 10 fault recovery and deadlock policy tests."""

import unittest

from tests.route_helpers import make_warehouse
from warehouse_sim.enums import LoadSize, RobotStatus, OrderStatus
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.order import Order
from warehouse_sim.order_manager import OrderManager
from warehouse_sim.robots.picker_robot import PickerRobot


class FaultRecoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.warehouse = make_warehouse(3, 2, dock_positions={(0, 0)})

    def test_fault_requires_non_empty_reason(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        with self.assertRaises(TypeError):
            coordinator.report_fault("picker", object())
        with self.assertRaises(ValueError):
            coordinator.report_fault("picker", "  ")
        self.assertEqual(robot.state, RobotStatus.IDLE)

    def test_fault_with_order_requires_manager_and_requeues_original_order(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 100)
        manager = OrderManager(self.warehouse, [robot])
        order = Order(
            "order-1", self.warehouse.get_cell(1, 1),
            self.warehouse.get_cell(2, 1), LoadSize.SMALL, created_tick=4
        )
        manager.add_order(order)
        manager.assign_order(assignment_tick=5)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        with self.assertRaises(ValueError):
            coordinator.report_fault("picker", "motor fault")
        coordinator.report_fault("picker", "motor fault", manager)
        self.assertEqual(robot.state, RobotStatus.FAULTED)
        self.assertIsNone(robot.current_order)
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertIs(manager.pending_orders[0], order)
        self.assertEqual(order.created_tick, 4)
        self.assertEqual(coordinator.fault_reasons["picker"], "motor fault")

    def test_fault_preserves_position_and_cancels_reservations(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        target = self.warehouse.get_cell(2, 1)
        self.assertTrue(coordinator.reserve_move("picker", target))
        original = robot.position
        coordinator.report_fault("picker", "wheel fault")
        self.assertIs(robot.position, original)
        self.assertEqual(robot.state, RobotStatus.FAULTED)
        self.assertEqual(coordinator.reservations, {})
        self.assertFalse(coordinator.request_move("picker", target))

    def test_fault_recovery_is_explicit_and_does_not_restore_battery(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 10)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        coordinator.report_fault("picker", "sensor fault")
        coordinator.recover_from_fault("picker")
        self.assertEqual(robot.state, RobotStatus.WAITING)
        self.assertEqual(robot.battery, 10)
        self.assertNotIn("picker", coordinator.fault_reasons)
        with self.assertRaises(ValueError):
            coordinator.recover_from_fault("picker")

    def test_recovery_of_non_faulted_robot_is_rejected(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        with self.assertRaises(ValueError):
            coordinator.recover_from_fault("picker")

    def test_two_mutual_waits_are_detected_as_deadlock(self) -> None:
        first = PickerRobot("first", self.warehouse.get_cell(0, 1), 100)
        second = PickerRobot("second", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [first, second])
        self.assertFalse(coordinator.request_move("first", second.position))
        self.assertFalse(coordinator.request_move("second", first.position))
        self.assertTrue(coordinator.detect_deadlock())
        self.assertEqual(set(coordinator.last_deadlock_cycle), {"first", "second"})

    def test_deadlock_resolution_is_deterministic_and_non_teleporting(self) -> None:
        first = PickerRobot("first", self.warehouse.get_cell(0, 1), 100)
        second = PickerRobot("second", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [first, second])
        coordinator.request_move("first", second.position)
        coordinator.request_move("second", first.position)
        self.assertEqual(coordinator.resolve_deadlock(), "second")
        self.assertFalse(coordinator.detect_deadlock())
        self.assertEqual(first.position.get_position(), (1, 1))
        self.assertEqual(second.position.get_position(), (2, 1))
        self.assertEqual(coordinator.waiting_for, {})

    def test_no_deadlock_resolution_returns_none(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        self.assertFalse(coordinator.detect_deadlock())
        self.assertIsNone(coordinator.resolve_deadlock())

    def test_wait_graph_access_is_protected(self) -> None:
        first = PickerRobot("first", self.warehouse.get_cell(0, 1), 100)
        second = PickerRobot("second", self.warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [first, second])
        coordinator.request_move("first", second.position)
        with self.assertRaises(TypeError):
            coordinator.waiting_for["first"] = "second"  # type: ignore[index]


if __name__ == "__main__":
    unittest.main()
