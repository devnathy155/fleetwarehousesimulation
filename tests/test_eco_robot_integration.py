"""Scenario and simulation integration tests for EcoRobot."""

import unittest
import hashlib
from dataclasses import replace

from warehouse_sim.scenario_loader import ScenarioLoader, ScenarioValidationError
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger
from warehouse_sim.simulation_report import SimulationReport
from warehouse_sim.robots.eco_robot import EcoRobot


class EcoRobotIntegrationTests(unittest.TestCase):
    def test_loader_constructs_genuine_eco_robot(self) -> None:
        scenario = ScenarioLoader().load("scenarios/eco_robot_basic.json")
        self.assertIsInstance(scenario.robots[0], EcoRobot)
        self.assertEqual(scenario.robots[0].movement_energy_cost, 0.5)

    def test_invalid_eco_robot_battery_configuration_is_rejected(self) -> None:
        data = ScenarioLoader().load("scenarios/eco_robot_basic.json")
        with self.assertRaises(ScenarioValidationError):
            ScenarioLoader().from_mapping({
                "name": "invalid", "warehouse": {
                    "width": data.warehouse.grid.width, "height": data.warehouse.grid.height,
                    "cells": [{"x": cell.x, "y": cell.y, "type": cell.cell_type.value}
                              for cell in (data.warehouse.get_cell(x, y)
                                           for x in range(3) for y in range(2))],
                    "charging_docks": [[0, 0]],
                },
                "robots": [{"id": "eco", "type": "eco", "position": [1, 1],
                            "battery": 50, "movement_energy_cost": float("nan")}],
                "orders": [],
            })

    def test_eco_robot_delivers_and_report_includes_type_average(self) -> None:
        scenario = ScenarioLoader().load("scenarios/eco_robot_basic.json")
        engine = SimulationEngine(scenario)
        engine.run()
        report = SimulationReport.from_engine(engine).to_dict()
        self.assertEqual(engine.statistics.delivered_orders, 1)
        self.assertIn("EcoRobot", report["average_delivery_time_by_robot_type"])
        self.assertIsNotNone(report["average_delivery_time_by_robot_type"]["EcoRobot"])

    def test_scheduled_eco_recovery_reassigns_and_delivers(self) -> None:
        scenario = ScenarioLoader().load("scenarios/eco_robot_fault_recovery.json")
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        engine.run()
        self.assertEqual(engine.statistics.faults_processed, 1)
        self.assertEqual(engine.statistics.faults_recovered, 1)
        self.assertEqual(engine.statistics.delivered_orders, 1)
        self.assertEqual(engine.termination_reason, "all_orders_delivered")
        self.assertTrue(any(event.name == "robot_recovered" for event in logger.events))

    def test_same_seed_logs_are_byte_identical(self) -> None:
        first = SimulationLogger()
        second = SimulationLogger()
        for logger in (first, second):
            engine = SimulationEngine(ScenarioLoader().load("scenarios/eco_robot_basic.json"), logger)
            engine.run()
        self.assertEqual(first.to_bytes(), second.to_bytes())

    def test_different_seed_changes_metadata_but_not_deterministic_behaviour(self) -> None:
        hashes = []
        outcomes = []
        for seed in (11, 42):
            scenario = replace(
                ScenarioLoader().load("scenarios/eco_robot_basic.json"),
                random_seed=seed,
            )
            logger = SimulationLogger()
            engine = SimulationEngine(scenario, logger)
            engine.run()
            hashes.append(hashlib.sha256(logger.to_bytes()).hexdigest())
            outcomes.append((engine.statistics.total_ticks, engine.statistics.delivered_orders,
                             scenario.robots[0].position.get_position(), scenario.robots[0].battery))
        self.assertNotEqual(hashes[0], hashes[1])
        self.assertEqual(outcomes[0], outcomes[1])


if __name__ == "__main__":
    unittest.main()
