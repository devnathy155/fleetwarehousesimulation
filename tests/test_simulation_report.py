"""Tests for reconciled simulation summaries."""

import unittest

from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_report import SimulationReport


class SimulationReportTests(unittest.TestCase):
    def test_report_contains_delivery_average_and_final_state(self) -> None:
        scenario = ScenarioLoader().load("scenarios/basic_warehouse.json")
        engine = SimulationEngine(scenario)
        engine.run()
        report = SimulationReport.from_engine(engine).to_dict()
        self.assertEqual(report["delivered_orders"], 1)
        self.assertEqual(report["undelivered_orders"], 0)
        self.assertEqual(report["average_delivery_time_by_robot_type"]["PickerRobot"], 3.0)
        self.assertEqual(report["final_robots"][0]["state"], "idle")

    def test_undelivered_orders_do_not_create_a_misleading_average(self) -> None:
        scenario = ScenarioLoader().load("scenarios/unresolvable_deadlock.json")
        engine = SimulationEngine(scenario)
        engine.run()
        report = SimulationReport.from_engine(engine).to_dict()
        self.assertEqual(report["delivered_orders"], 0)
        self.assertIsNone(report["average_delivery_time_by_robot_type"]["PickerRobot"])
        self.assertEqual(report["deadlocks_unresolved"], 1)

    def test_report_serialisation_is_stable(self) -> None:
        scenario = ScenarioLoader().load("scenarios/ground_air_layers.json")
        engine = SimulationEngine(scenario)
        engine.run()
        report = SimulationReport.from_engine(engine)
        self.assertEqual(report.to_bytes(), report.to_bytes())
        self.assertIn(b"ground-air-layers", report.to_bytes())


if __name__ == "__main__":
    unittest.main()
