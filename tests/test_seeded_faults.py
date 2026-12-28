"""Tests for optional seeded stochastic fault generation."""

import copy
import json
import unittest
from dataclasses import replace
from pathlib import Path

from warehouse_sim.scenario_loader import ScenarioLoader, ScenarioValidationError
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger


class SeededFaultTests(unittest.TestCase):
    def load(self, name: str, seed: int | None = None):
        scenario = ScenarioLoader().load(f"scenarios/{name}.json")
        return replace(scenario, random_seed=seed) if seed is not None else scenario

    def execute(self, name: str, seed: int | None = None):
        logger = SimulationLogger()
        engine = SimulationEngine(self.load(name, seed), logger)
        engine.run()
        return engine, logger

    def test_missing_configuration_disables_random_faults(self) -> None:
        scenario = self.load("eco_robot_basic")
        self.assertEqual(scenario.random_faults.probability, 0.0)
        engine, _ = self.execute("eco_robot_basic")
        self.assertEqual(engine.statistics.random_faults, 0)

    def test_configuration_boundaries_and_recovery_duration(self) -> None:
        scenario = self.load("seeded_random_fault_recovery")
        self.assertEqual(scenario.random_faults.probability, 0.2)
        self.assertEqual(scenario.random_faults.recovery_ticks, 2)
        one = self.load("random_fault_probability_one")
        self.assertEqual(one.random_faults.probability, 1.0)

    def test_invalid_random_fault_configuration_is_rejected(self) -> None:
        base = json.loads(Path("scenarios/eco_robot_basic.json").read_text(encoding="utf-8"))
        invalid_values = [-0.1, 1.1, True, float("nan"), float("inf")]
        for probability in invalid_values:
            data = copy.deepcopy(base)
            data["random_faults"] = {"probability": probability}
            with self.assertRaises(ScenarioValidationError):
                ScenarioLoader().from_mapping(data)
        data = copy.deepcopy(base)
        data["random_faults"] = {"probability": 0.2, "recovery_ticks": 0}
        with self.assertRaises(ScenarioValidationError):
            ScenarioLoader().from_mapping(data)
        data["random_faults"] = []
        with self.assertRaises(ScenarioValidationError):
            ScenarioLoader().from_mapping(data)

    def test_same_seed_produces_same_fault_sequence_and_log(self) -> None:
        first, first_log = self.execute("seeded_random_faults", 42)
        second, second_log = self.execute("seeded_random_faults", 42)
        first_faults = [
            (event.tick, dict(event.details)["robot_id"])
            for event in first_log.events if event.name == "fault_detected"
        ]
        second_faults = [
            (event.tick, dict(event.details)["robot_id"])
            for event in second_log.events if event.name == "fault_detected"
        ]
        self.assertEqual(first_faults, second_faults)
        self.assertEqual(first_log.to_bytes(), second_log.to_bytes())
        self.assertEqual(first.statistics, second.statistics)

    def test_selected_different_seeds_can_change_fault_behaviour(self) -> None:
        outcomes = []
        for seed in (11, 42, 99):
            engine, logger = self.execute("seeded_random_faults", seed)
            faults = tuple(
                (event.tick, dict(event.details)["robot_id"])
                for event in logger.events if event.name == "fault_detected"
            )
            outcomes.append((faults, engine.statistics.total_ticks))
        self.assertGreater(len(set(outcomes)), 1)

    def test_disabled_probability_consumes_no_random_fault_decisions(self) -> None:
        engine, logger = self.execute("random_faults_disabled", 42)
        self.assertEqual(engine.statistics.random_faults, 0)
        self.assertFalse(any(dict(event.details).get("source") == "random" for event in logger.events))
        self.assertEqual(engine.statistics.delivered_orders, 1)

    def test_probability_one_faults_each_eligible_robot_once_per_tick(self) -> None:
        engine, logger = self.execute("random_fault_probability_one", 42)
        faults = [event for event in logger.events if event.name == "fault_detected"]
        self.assertEqual(len(faults), 1)
        self.assertEqual(engine.statistics.random_faults, 1)
        self.assertEqual(dict(faults[0].details)["source"], "random")

    def test_random_fault_recovery_requeues_and_delivers_original_order(self) -> None:
        scenario = self.load("seeded_random_fault_recovery")
        original_order = scenario.orders[0]
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        engine.run()
        self.assertIs(scenario.orders[0], original_order)
        self.assertEqual(engine.statistics.random_faults, 1)
        self.assertEqual(engine.statistics.faults_recovered, 1)
        self.assertEqual(engine.statistics.delivered_orders, 1)
        self.assertTrue(any(event.name == "order_requeued" for event in logger.events))

    def test_scheduled_and_random_faults_are_distinguished(self) -> None:
        engine, logger = self.execute("fault_recovery")
        self.assertEqual(engine.statistics.scheduled_faults, 1)
        self.assertEqual(engine.statistics.random_faults, 0)
        event = next(event for event in logger.events if event.name == "fault_detected")
        self.assertEqual(dict(event.details)["source"], "scheduled")

    def test_route_regression_remains_stable_with_fault_system_enabled(self) -> None:
        engine, logger = self.execute("route_oscillation_regression")
        self.assertEqual(engine.statistics.delivered_orders, 1)
        self.assertEqual(
            [dict(event.details)["position"] for event in logger.events
             if event.name == "movement_completed"][0:3],
            [[1, 0], [2, 0], [2, 1]],
        )


if __name__ == "__main__":
    unittest.main()
