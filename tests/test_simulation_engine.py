"""Phase 12 SimulationEngine integration tests."""

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from tests.route_helpers import make_warehouse
from warehouse_sim.enums import OrderStatus, RobotStatus
from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine


class SimulationEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.loader = ScenarioLoader()

    def test_engine_requires_scenario_and_supports_single_tick(self) -> None:
        with self.assertRaises(TypeError):
            SimulationEngine(object())  # type: ignore[arg-type]
        scenario = self.loader.load("scenarios/multiple_robots_orders.json")
        engine = SimulationEngine(scenario)
        self.assertEqual(engine.current_tick, 0)
        self.assertTrue(engine.step())
        self.assertEqual(engine.current_tick, 1)
        self.assertFalse(engine.terminated)

    def test_multiple_orders_are_delivered_with_tick_progression(self) -> None:
        scenario = self.loader.load("scenarios/multiple_robots_orders.json")
        statistics = SimulationEngine(scenario).run()
        self.assertEqual(statistics.delivered_orders, 2)
        self.assertEqual(statistics.undelivered_orders, 0)
        self.assertEqual(statistics.termination_reason, "all_orders_delivered")
        self.assertTrue(all(order.status is OrderStatus.DELIVERED for order in scenario.orders))
        self.assertTrue(all(robot.current_order is None for robot in scenario.robots))

    def test_future_order_is_not_assigned_before_creation_tick(self) -> None:
        scenario = self.loader.load("scenarios/multiple_robots_orders.json")
        engine = SimulationEngine(scenario)
        engine.step()
        engine.step()
        self.assertIsNone(scenario.orders[1].assigned_robot_id)
        engine.step()
        self.assertIsNotNone(scenario.orders[1].assigned_robot_id)

    def test_low_battery_scenario_completes_charging(self) -> None:
        scenario = self.loader.load("scenarios/low_battery_charging.json")
        statistics = SimulationEngine(scenario).run()
        self.assertEqual(statistics.charging_events, 1)
        self.assertEqual(scenario.robots[0].battery, 100)
        self.assertEqual(scenario.robots[0].state, RobotStatus.IDLE)

    def test_scheduled_fault_is_processed_and_occupancy_remains(self) -> None:
        scenario = self.loader.load("scenarios/fault_recovery.json")
        engine = SimulationEngine(scenario)
        statistics = engine.run()
        self.assertEqual(statistics.faults_processed, 1)
        self.assertEqual(scenario.robots[0].state, RobotStatus.FAULTED)
        self.assertIn(("ground", (1, 1)), scenario.movement_coordinator.occupancy)

    def test_unreachable_order_has_explicit_termination(self) -> None:
        data = {
            "name": "unreachable",
            "warehouse": {"width": 2, "height": 2, "cells": [
                {"x": 0, "y": 0, "type": "charging_dock"},
                {"x": 0, "y": 1, "type": "floor"},
                {"x": 1, "y": 0, "type": "floor"},
                {"x": 1, "y": 1, "type": "blocked"},
            ], "charging_docks": [[0, 0]]},
            "robots": [{"id": "picker", "type": "picker", "position": [0, 1], "battery": 100}],
            "orders": [{"id": "order", "pickup": [1, 1], "delivery": [1, 0], "load_size": "small"}],
        }
        scenario = self.loader.from_mapping(data)
        statistics = SimulationEngine(scenario).run()
        self.assertEqual(statistics.termination_reason, "unreachable_orders")
        self.assertEqual(statistics.undelivered_orders, 1)

    def test_drone_scanning_is_deterministic_and_bounded(self) -> None:
        scenario = self.loader.load("scenarios/ground_air_layers.json")
        engine = SimulationEngine(scenario)
        engine.step()
        result = engine.scan_results["drone-1"]
        self.assertTrue(result)
        self.assertEqual(result, tuple(sorted(result, key=lambda cell: (cell.x, cell.y))))
        self.assertLessEqual(scenario.robots[1].battery, 70)

    def test_deterministic_repeated_execution(self) -> None:
        first = SimulationEngine(self.loader.load("scenarios/multiple_robots_orders.json"))
        second = SimulationEngine(self.loader.load("scenarios/multiple_robots_orders.json"))
        first_stats = first.run()
        second_stats = second.run()
        self.assertEqual(first_stats, second_stats)
        self.assertEqual(
            [(r.position.get_position(), r.battery, r.state) for r in first.scenario.robots],
            [(r.position.get_position(), r.battery, r.state) for r in second.scenario.robots],
        )
        self.assertEqual(
            [(o.status, o.completed_tick) for o in first.scenario.orders],
            [(o.status, o.completed_tick) for o in second.scenario.orders],
        )

    def test_maximum_tick_termination(self) -> None:
        data = json.loads(Path("scenarios/multiple_robots_orders.json").read_text())
        data["simulation"]["max_ticks"] = 1
        scenario = self.loader.from_mapping(data)
        statistics = SimulationEngine(scenario).run()
        self.assertEqual(statistics.termination_reason, "maximum_ticks_reached")
        self.assertEqual(statistics.total_ticks, 1)

    def test_cli_success_and_invalid_scenario_status(self) -> None:
        command = [sys.executable, "-m", "warehouse_sim", "--scenario", "scenarios/basic_warehouse.json"]
        success = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(success.returncode, 0)
        self.assertEqual(json.loads(success.stdout)["termination_reason"], "all_orders_delivered")
        invalid = subprocess.run(
            [sys.executable, "-m", "warehouse_sim", "--scenario", "missing.json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("scenario error", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
