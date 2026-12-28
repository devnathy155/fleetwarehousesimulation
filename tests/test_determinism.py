"""End-to-end determinism and sample-scenario validation."""

import hashlib
import unittest

from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger


class DeterminismTests(unittest.TestCase):
    def _run(self, path: str, seed: int | None = None) -> tuple[bytes, object]:
        scenario = ScenarioLoader().load(path)
        if seed is not None:
            from dataclasses import replace
            scenario = replace(scenario, random_seed=seed)
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        engine.run()
        return logger.to_bytes(), engine

    def test_same_scenario_and_seed_produce_identical_log_bytes(self) -> None:
        first, _ = self._run("scenarios/basic_warehouse.json", 123)
        second, _ = self._run("scenarios/basic_warehouse.json", 123)
        self.assertEqual(first, second)
        self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())

    def test_phase13_deadlock_samples_have_distinct_expected_outcomes(self) -> None:
        _, recoverable = self._run("scenarios/recoverable_deadlock.json")
        _, unresolved = self._run("scenarios/unresolvable_deadlock.json")
        self.assertEqual(recoverable.statistics.delivered_orders, 2)
        self.assertEqual(recoverable.statistics.deadlocks_resolved, 1)
        self.assertEqual(unresolved.statistics.deadlocks_unresolved, 1)
        self.assertEqual(unresolved.termination_reason, "unresolvable_deadlock")

    def test_sample_scenarios_execute_without_runtime_errors(self) -> None:
        paths = [
            "scenarios/basic_warehouse.json",
            "scenarios/fault_recovery.json",
            "scenarios/fault_recovery_success.json",
            "scenarios/ground_air_layers.json",
            "scenarios/larger_warehouse.json",
            "scenarios/low_battery_charging.json",
            "scenarios/movement_restrictions.json",
            "scenarios/multiple_robots_orders.json",
            "scenarios/recoverable_deadlock.json",
            "scenarios/unresolvable_deadlock.json",
        ]
        for path in paths:
            _, engine = self._run(path)
            self.assertTrue(engine.terminated, path)

    def test_explicit_fault_recovery_requeues_same_order_and_delivers(self) -> None:
        scenario = ScenarioLoader().load("scenarios/fault_recovery_success.json")
        original_order = scenario.orders[0]
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)

        engine.step()
        self.assertEqual(original_order.assigned_robot_id, "picker-1")
        engine.step()
        self.assertEqual(original_order.status.value, "pending")
        self.assertIsNone(original_order.assigned_robot_id)
        self.assertEqual(scenario.robots[0].state.value, "faulted")

        engine.recover_robot("picker-1")
        engine.run()

        self.assertIs(scenario.orders[0], original_order)
        self.assertEqual(original_order.status.value, "delivered")
        self.assertEqual(engine.statistics.faults_recovered, 1)
        self.assertEqual(engine.statistics.delivered_orders, 1)
        event_names = [event.name for event in logger.events]
        self.assertLess(event_names.index("order_requeued"), event_names.index("robot_recovered"))


if __name__ == "__main__":
    unittest.main()
