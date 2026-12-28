"""Regression tests for retained route progress and invalidation."""

import unittest

from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.robots.eco_robot import EcoRobot
from tests.route_helpers import make_warehouse


class RouteStabilityTests(unittest.TestCase):
    def test_regression_scenario_no_longer_oscillates(self) -> None:
        scenario = ScenarioLoader().load("scenarios/route_oscillation_regression.json")
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        engine.run()
        positions = [
            dict(event.details)["position"]
            for event in logger.events
            if event.name == "movement_completed"
        ]
        self.assertEqual(positions[:3], [[1, 0], [2, 0], [2, 1]])
        self.assertEqual(engine.statistics.delivered_orders, 1)
        self.assertEqual(engine.termination_reason, "all_orders_delivered")

    def test_route_is_retained_and_consumed_after_successful_step(self) -> None:
        warehouse = make_warehouse(4, 2)
        robot = EcoRobot("eco", warehouse.get_cell(0, 1), 50)
        coordinator = MovementCoordinator(warehouse, [robot])
        target = warehouse.get_cell(3, 1)
        self.assertTrue(coordinator.request_move("eco", target))
        retained = coordinator.planned_routes["eco"]
        self.assertEqual(retained[0].get_position(), robot.position.get_position())
        self.assertEqual(retained[-1].get_position(), target.get_position())
        self.assertTrue(coordinator.request_move("eco", target))
        self.assertNotEqual(coordinator.planned_routes["eco"][0], retained[0])

    def test_destination_change_invalidates_previous_route(self) -> None:
        warehouse = make_warehouse(4, 2)
        robot = EcoRobot("eco", warehouse.get_cell(0, 1), 50)
        coordinator = MovementCoordinator(warehouse, [robot])
        self.assertTrue(coordinator.request_move("eco", warehouse.get_cell(3, 1)))
        coordinator.invalidate_route("eco")
        self.assertNotIn("eco", coordinator.planned_routes)
        self.assertTrue(coordinator.request_move("eco", warehouse.get_cell(0, 0)))

    def test_fault_and_deadlock_yield_clear_retained_route(self) -> None:
        warehouse = make_warehouse(3, 2)
        robot = EcoRobot("eco", warehouse.get_cell(0, 1), 50)
        coordinator = MovementCoordinator(warehouse, [robot])
        coordinator.request_move("eco", warehouse.get_cell(2, 1))
        coordinator.report_fault("eco", "test fault")
        self.assertNotIn("eco", coordinator.planned_routes)
        coordinator.recover_from_fault("eco")
        self.assertNotIn("eco", coordinator.planned_routes)

    def test_same_seed_route_logs_are_identical(self) -> None:
        logs = []
        for _ in range(2):
            logger = SimulationLogger()
            engine = SimulationEngine(
                ScenarioLoader().load("scenarios/route_oscillation_regression.json"), logger
            )
            engine.run()
            logs.append(logger.to_bytes())
        self.assertEqual(logs[0], logs[1])


if __name__ == "__main__":
    unittest.main()
