"""Phase 15F charging-dock departure and contention regression tests."""

import unittest
from collections import Counter

from benchmarks.phase15d_additional_experiments import charging_mapping
from tests.route_helpers import make_warehouse
from warehouse_sim.enums import RobotStatus
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.robots.eco_robot import EcoRobot
from warehouse_sim.robots.forklift_robot import ForkliftRobot
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger


class ChargingDepartureTests(unittest.TestCase):
    def prepare_charging_robot(self, robot, coordinator):
        dock = coordinator.request_charging(robot.robot_id)
        self.assertIsNotNone(dock)
        self.assertTrue(coordinator.travel_to_charging_dock(robot.robot_id))
        self.assertEqual(robot.state, RobotStatus.CHARGING)
        self.assertTrue(coordinator.charge_tick(robot.robot_id))
        return dock

    def test_contention_scenario_now_delivers_both_orders(self) -> None:
        scenario = ScenarioLoader().from_mapping(charging_mapping(), source="phase15f")
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        statistics = engine.run()
        self.assertEqual(statistics.delivered_orders, 2)
        self.assertEqual(statistics.undelivered_orders, 0)
        self.assertEqual(statistics.termination_reason, "all_orders_delivered")
        self.assertGreaterEqual(
            sum(event.name == "charging_dock_departed" for event in logger.events), 1
        )
        self.assertEqual(scenario.movement_coordinator.charging_reservations, {})

    def test_departure_is_deterministic_and_consumes_energy(self) -> None:
        warehouse = make_warehouse(3, 2, dock_positions={(0, 0)})
        robot = PickerRobot("picker", warehouse.get_cell(0, 0), 90)
        coordinator = MovementCoordinator(warehouse, [robot])
        dock = self.prepare_charging_robot(robot, coordinator)
        self.assertTrue(coordinator.depart_charging_dock("picker", dock.location))
        self.assertEqual(robot.position.get_position(), (1, 0))
        self.assertEqual(robot.battery, 99)
        self.assertEqual(robot.state, RobotStatus.IDLE)
        self.assertNotIn("picker", coordinator.planned_routes)

    def test_occupied_departure_cells_leave_robot_waiting_at_dock(self) -> None:
        warehouse = make_warehouse(2, 2, dock_positions={(0, 0)})
        robot = PickerRobot("picker", warehouse.get_cell(0, 0), 100)
        right = PickerRobot("right", warehouse.get_cell(1, 0), 100)
        down = PickerRobot("down", warehouse.get_cell(0, 1), 100)
        coordinator = MovementCoordinator(warehouse, [robot, right, down])
        self.assertFalse(coordinator.depart_charging_dock("picker", robot.position))
        self.assertEqual(robot.position.get_position(), (0, 0))
        self.assertEqual(robot.battery, 100)

    def test_reserved_departure_cell_is_not_used(self) -> None:
        warehouse = make_warehouse(3, 3, dock_positions={(0, 0)})
        robot = PickerRobot("picker", warehouse.get_cell(0, 0), 100)
        right = PickerRobot("right", warehouse.get_cell(1, 0), 100)
        reserver = PickerRobot("reserver", warehouse.get_cell(0, 2), 100)
        coordinator = MovementCoordinator(warehouse, [robot, right, reserver])
        self.assertTrue(coordinator.reserve_move("reserver", warehouse.get_cell(0, 1)))
        self.assertFalse(coordinator.depart_charging_dock("picker", robot.position))
        self.assertEqual(robot.position.get_position(), (0, 0))
        self.assertEqual(robot.battery, 100)

    def test_forklift_skips_narrow_departure_cell(self) -> None:
        warehouse = make_warehouse(
            3, 2, narrow={(1, 0)}, dock_positions={(0, 0)}
        )
        robot = ForkliftRobot("forklift", warehouse.get_cell(0, 0), 100)
        coordinator = MovementCoordinator(warehouse, [robot])
        self.assertTrue(coordinator.depart_charging_dock("forklift", robot.position))
        self.assertEqual(robot.position.get_position(), (0, 1))
        self.assertEqual(robot.battery, 99)

    def test_faulted_robot_cannot_depart(self) -> None:
        warehouse = make_warehouse(2, 2, dock_positions={(0, 0)})
        robot = PickerRobot("picker", warehouse.get_cell(0, 0), 100)
        coordinator = MovementCoordinator(warehouse, [robot])
        coordinator.report_fault("picker", "sensor fault")
        self.assertFalse(coordinator.depart_charging_dock("picker", robot.position))
        self.assertEqual(robot.position.get_position(), (0, 0))
        self.assertEqual(robot.state, RobotStatus.FAULTED)

    def test_departure_rejects_wrong_location_type(self) -> None:
        warehouse = make_warehouse(2, 2, dock_positions={(0, 0)})
        robot = PickerRobot("picker", warehouse.get_cell(0, 0), 100)
        coordinator = MovementCoordinator(warehouse, [robot])
        with self.assertRaises(TypeError):
            coordinator.depart_charging_dock("picker", object())  # type: ignore[arg-type]

    def test_departure_does_not_exceed_one_movement_per_tick(self) -> None:
        scenario = ScenarioLoader().from_mapping(charging_mapping(), source="phase15f")
        logger = SimulationLogger()
        SimulationEngine(scenario, logger).run()
        movements = Counter(
            (event.tick, dict(event.details)["robot_id"])
            for event in logger.events if event.name == "movement_completed"
        )
        self.assertTrue(all(count == 1 for count in movements.values()))
        self.assertTrue(all(robot.battery >= 0 for robot in scenario.robots))
        self.assertEqual(
            len({key for key in scenario.movement_coordinator.occupancy}),
            len(scenario.movement_coordinator.occupancy),
        )


if __name__ == "__main__":
    unittest.main()
