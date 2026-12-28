"""Phase 10B physical deadlock-recovery integration tests."""

import unittest

from tests.route_helpers import make_warehouse
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.robots.forklift_robot import ForkliftRobot
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.robots.drone_scanner import DroneScanner


class DeadlockResolutionTests(unittest.TestCase):
    def test_head_on_deadlock_yields_and_replans_actual_progress(self) -> None:
        warehouse = make_warehouse(3, 2, dock_positions={(0, 0)})
        first = PickerRobot("first", warehouse.get_cell(0, 1), 100)
        second = PickerRobot("second", warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(warehouse, [first, second])
        coordinator.request_move("first", second.position)
        coordinator.request_move("second", first.position)
        self.assertEqual(coordinator.resolve_deadlock(), "second")
        self.assertEqual(first.position.get_position(), (1, 1))
        self.assertEqual(second.position.get_position(), (2, 1))
        self.assertEqual(coordinator.last_deadlock_status, "recovered")
        self.assertEqual(coordinator.deadlocks_resolved, 1)
        self.assertEqual(
            coordinator.occupancy[("ground", first.position.get_position())], "first"
        )

    def test_unresolvable_deadlock_is_not_reported_as_resolved(self) -> None:
        warehouse = make_warehouse(2, 1, dock_positions={(0, 0)})
        first = PickerRobot("first", warehouse.get_cell(0, 0), 100)
        second = PickerRobot("second", warehouse.get_cell(1, 0), 100)
        coordinator = MovementCoordinator(warehouse, [first, second])
        coordinator.request_move("first", second.position)
        coordinator.request_move("second", first.position)
        self.assertIsNone(coordinator.resolve_deadlock())
        self.assertEqual(coordinator.last_deadlock_status, "unresolved")
        self.assertEqual(coordinator.deadlocks_resolved, 0)
        self.assertTrue(coordinator.detect_deadlock())
        self.assertEqual(first.position.get_position(), (0, 0))
        self.assertEqual(second.position.get_position(), (1, 0))

    def test_first_victim_can_yield_to_alternative_eligible_victim(self) -> None:
        warehouse = make_warehouse(
            3, 2, blocked={(1, 0), (2, 1)}, dock_positions={(0, 0)}
        )
        first = PickerRobot("first", warehouse.get_cell(0, 1), 100)
        second = PickerRobot("second", warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(warehouse, [first, second])
        coordinator.request_move("first", second.position)
        coordinator.request_move("second", first.position)
        self.assertEqual(coordinator.resolve_deadlock(), "first")
        self.assertEqual(first.position.get_position(), (0, 0))
        self.assertEqual(second.position.get_position(), (0, 1))
        self.assertEqual(coordinator.last_deadlock_status, "recovered")

    def test_insufficient_recovery_battery_leaves_deadlock_unresolved(self) -> None:
        warehouse = make_warehouse(3, 2, dock_positions={(0, 0)})
        first = PickerRobot("first", warehouse.get_cell(0, 1), 0)
        second = PickerRobot("second", warehouse.get_cell(1, 1), 0)
        coordinator = MovementCoordinator(warehouse, [first, second])
        coordinator.request_move("first", second.position)
        coordinator.request_move("second", first.position)
        self.assertIsNone(coordinator.resolve_deadlock())
        self.assertEqual(coordinator.last_deadlock_status, "none")
        self.assertEqual(coordinator.deadlocks_resolved, 0)

    def test_repeated_unsuccessful_recovery_is_limited_to_tick(self) -> None:
        warehouse = make_warehouse(2, 1, dock_positions={(0, 0)})
        first = PickerRobot("first", warehouse.get_cell(0, 0), 100)
        second = PickerRobot("second", warehouse.get_cell(1, 0), 100)
        coordinator = MovementCoordinator(warehouse, [first, second])
        coordinator.request_move("first", second.position)
        coordinator.request_move("second", first.position)
        self.assertIsNone(coordinator.resolve_deadlock())
        self.assertIsNone(coordinator.resolve_deadlock())
        self.assertEqual(coordinator.last_deadlock_status, "already_attempted")
        self.assertEqual(coordinator.deadlock_attempts, 1)
        coordinator.begin_tick()
        self.assertIsNone(coordinator.resolve_deadlock())
        self.assertEqual(coordinator.deadlock_attempts, 2)

    def test_multiple_independent_deadlocks_can_be_recovered(self) -> None:
        warehouse = make_warehouse(5, 2, dock_positions={(0, 0)})
        robots = [
            PickerRobot("a", warehouse.get_cell(0, 1), 100),
            PickerRobot("b", warehouse.get_cell(1, 1), 100),
            PickerRobot("c", warehouse.get_cell(3, 1), 100),
            PickerRobot("d", warehouse.get_cell(4, 1), 100),
        ]
        coordinator = MovementCoordinator(warehouse, robots)
        coordinator.request_move("a", robots[1].position)
        coordinator.request_move("b", robots[0].position)
        coordinator.request_move("c", robots[3].position)
        coordinator.request_move("d", robots[2].position)
        self.assertIsNotNone(coordinator.resolve_deadlock())
        coordinator.begin_tick()
        self.assertIsNotNone(coordinator.resolve_deadlock())
        self.assertEqual(coordinator.deadlocks_resolved, 2)

    def test_faulted_robot_remains_an_occupancy_obstacle(self) -> None:
        warehouse = make_warehouse(3, 2, dock_positions={(0, 0)})
        faulted = PickerRobot("faulted", warehouse.get_cell(1, 1), 100)
        other = PickerRobot("other", warehouse.get_cell(0, 1), 100)
        coordinator = MovementCoordinator(warehouse, [faulted, other])
        coordinator.report_fault("faulted", "motor fault")
        self.assertFalse(coordinator.request_move("faulted", warehouse.get_cell(2, 1)))
        self.assertFalse(coordinator.request_move("other", faulted.position))
        self.assertEqual(faulted.position.get_position(), (1, 1))
        self.assertIn(("ground", (1, 1)), coordinator.occupancy)

    def test_air_and_ground_wait_graphs_are_separate(self) -> None:
        warehouse = make_warehouse(3, 2, dock_positions={(0, 0)})
        ground = PickerRobot("ground", warehouse.get_cell(0, 1), 100)
        air = DroneScanner("air", warehouse.get_cell(1, 1), 100, 2)
        coordinator = MovementCoordinator(warehouse, [ground, air])
        self.assertTrue(coordinator.request_move("ground", warehouse.get_cell(1, 1)))
        self.assertTrue(coordinator.request_move("air", warehouse.get_cell(0, 1)))
        self.assertFalse(coordinator.detect_deadlock())

    def test_forklift_cannot_yield_into_narrow_aisle(self) -> None:
        warehouse = make_warehouse(
            3, 2, narrow={(1, 0)}, dock_positions={(0, 0)}
        )
        forklift = ForkliftRobot("forklift", warehouse.get_cell(0, 1), 100)
        picker = PickerRobot("picker", warehouse.get_cell(1, 1), 100)
        coordinator = MovementCoordinator(warehouse, [forklift, picker])
        coordinator.request_move("forklift", picker.position)
        coordinator.request_move("picker", forklift.position)
        self.assertEqual(coordinator.resolve_deadlock(), "picker")
        self.assertEqual(forklift.position.get_position(), (1, 1))
        self.assertEqual(picker.position.get_position(), (2, 1))


if __name__ == "__main__":
    unittest.main()
