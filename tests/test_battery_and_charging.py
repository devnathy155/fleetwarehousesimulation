"""Phase 9 battery, order-recovery and charging integration tests."""

import unittest

from tests.route_helpers import make_warehouse
from warehouse_sim.enums import OrderStatus, RobotStatus, LoadSize
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.order import Order
from warehouse_sim.order_manager import OrderManager
from warehouse_sim.robots.drone_scanner import DroneScanner
from warehouse_sim.robots.picker_robot import PickerRobot


class BatteryAndChargingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.warehouse = make_warehouse(4, 2, dock_positions={(0, 0), (3, 0)})

    def test_battery_configuration_defaults_and_threshold_boundary(self) -> None:
        at_threshold = PickerRobot(
            "threshold", self.warehouse.get_cell(1, 0), 20
        )
        above_threshold = PickerRobot(
            "above", self.warehouse.get_cell(1, 1), 21
        )
        self.assertFalse(at_threshold.requires_charging)
        self.assertFalse(above_threshold.requires_charging)
        self.assertEqual(at_threshold.movement_energy_cost, 1)
        self.assertEqual(at_threshold.charging_rate, 25)

    def test_invalid_battery_configuration_is_rejected(self) -> None:
        with self.assertRaises(TypeError):
            PickerRobot("bad", self.warehouse.get_cell(1, 0), 50, low_battery_threshold=True)
        with self.assertRaises(ValueError):
            PickerRobot("bad", self.warehouse.get_cell(1, 0), 50, movement_energy_cost=0)
        with self.assertRaises(ValueError):
            PickerRobot("bad", self.warehouse.get_cell(1, 0), 50, charging_rate=0)
        with self.assertRaises(ValueError):
            PickerRobot("bad", self.warehouse.get_cell(1, 0), 50, low_battery_threshold=101)

    def test_successful_movement_consumes_energy_once(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 2)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        self.assertTrue(coordinator.request_move("picker", self.warehouse.get_cell(2, 1)))
        self.assertEqual(robot.battery, 1)

    def test_refused_or_insufficient_movement_does_not_consume_energy(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 1)
        blocker = PickerRobot("blocker", self.warehouse.get_cell(2, 1), 100)
        coordinator = MovementCoordinator(self.warehouse, [robot, blocker])
        self.assertFalse(coordinator.request_move("picker", blocker.position))
        self.assertEqual(robot.battery, 1)
        robot_zero = PickerRobot("zero", self.warehouse.get_cell(1, 0), 0)
        zero_coordinator = MovementCoordinator(self.warehouse, [robot_zero])
        self.assertFalse(zero_coordinator.request_move("zero", self.warehouse.get_cell(2, 0)))
        self.assertEqual(robot_zero.battery, 0)

    def test_battery_never_becomes_negative(self) -> None:
        robot = PickerRobot(
            "picker", self.warehouse.get_cell(1, 1), 1, movement_energy_cost=2
        )
        coordinator = MovementCoordinator(self.warehouse, [robot])
        self.assertFalse(coordinator.request_move("picker", self.warehouse.get_cell(2, 1)))
        self.assertEqual(robot.battery, 1)

    def test_order_is_requeued_once_when_charging_is_requested(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 10)
        manager = OrderManager(self.warehouse, [robot])
        order = Order(
            "order-1", self.warehouse.get_cell(1, 1),
            self.warehouse.get_cell(2, 1), LoadSize.SMALL, created_tick=3
        )
        manager.add_order(order)
        self.assertIs(manager.assign_order(assignment_tick=4), order)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        dock = coordinator.request_charging("picker", manager)
        self.assertIsNotNone(dock)
        self.assertIs(robot.current_order, None)
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertEqual(manager.pending_orders, (order,))
        self.assertEqual(robot.state, RobotStatus.SEEKING_CHARGE)
        self.assertIs(coordinator.request_charging("picker", manager), dock)

    def test_idle_robot_can_select_and_reach_nearest_energy_reachable_dock(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 0), 5)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        dock = coordinator.request_charging("picker")
        self.assertIs(dock, self.warehouse.docks[0])
        self.assertEqual(dock.reserved_by, "picker")
        self.assertTrue(coordinator.travel_to_charging_dock("picker"))
        self.assertEqual(robot.position.get_position(), (0, 0))
        self.assertEqual(robot.state, RobotStatus.CHARGING)

    def test_charging_before_arrival_is_rejected(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 10)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        coordinator.request_charging("picker")
        with self.assertRaises(ValueError):
            coordinator.start_charging("picker")

    def test_invalid_order_manager_for_charging_is_rejected(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 10)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        with self.assertRaises(TypeError):
            coordinator.request_charging("picker", object())

    def test_charging_caps_at_100_releases_dock_and_returns_idle(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(0, 0), 90)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        coordinator.request_charging("picker")
        self.assertTrue(coordinator.travel_to_charging_dock("picker"))
        self.assertEqual(robot.state, RobotStatus.CHARGING)
        self.assertTrue(coordinator.charge_tick("picker"))
        self.assertEqual(robot.battery, 100)
        self.assertEqual(robot.state, RobotStatus.IDLE)
        self.assertEqual(coordinator.charging_reservations, {})
        self.assertIsNone(self.warehouse.docks[0].reserved_by)
        with self.assertRaises(ValueError):
            coordinator.charge_tick("picker")

    def test_all_docks_unavailable_is_explicit_and_does_not_teleport(self) -> None:
        first = PickerRobot("first", self.warehouse.get_cell(0, 0), 50)
        second = PickerRobot("second", self.warehouse.get_cell(1, 1), 50)
        self.warehouse.docks[0].reserve("first")
        self.warehouse.docks[1].reserve("external")
        coordinator = MovementCoordinator(self.warehouse, [first, second])
        self.assertIsNone(coordinator.request_charging("second"))
        self.assertEqual(second.position.get_position(), (1, 1))
        self.assertEqual(second.state, RobotStatus.WAITING)

    def test_air_robot_uses_same_physical_dock_with_separate_occupancy_layer(self) -> None:
        drone = DroneScanner("drone", self.warehouse.get_cell(1, 0), 50, 3)
        coordinator = MovementCoordinator(self.warehouse, [drone])
        dock = coordinator.request_charging("drone")
        self.assertIsNotNone(dock)
        self.assertTrue(coordinator.travel_to_charging_dock("drone"))
        self.assertEqual(drone.state, RobotStatus.CHARGING)

    def test_complete_low_battery_recovery_and_reassignment_flow(self) -> None:
        robot = PickerRobot("picker", self.warehouse.get_cell(1, 1), 2)
        manager = OrderManager(self.warehouse, [robot])
        order = Order(
            "order-1", self.warehouse.get_cell(1, 1),
            self.warehouse.get_cell(2, 1), LoadSize.SMALL
        )
        manager.add_order(order)
        manager.assign_order(assignment_tick=1)
        coordinator = MovementCoordinator(self.warehouse, [robot])
        self.assertTrue(coordinator.request_move("picker", self.warehouse.get_cell(0, 1)))
        self.assertEqual(robot.battery, 1)
        self.assertTrue(robot.requires_charging)
        self.assertIs(coordinator.handle_low_battery("picker", manager), self.warehouse.docks[0])
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertIsNone(robot.current_order)
        self.assertTrue(coordinator.travel_to_charging_dock("picker"))
        while robot.state is RobotStatus.CHARGING:
            coordinator.charge_tick("picker")
        self.assertEqual(robot.battery, 100)
        self.assertEqual(robot.state, RobotStatus.IDLE)
        self.assertIs(manager.assign_order(assignment_tick=10), order)


if __name__ == "__main__":
    unittest.main()
