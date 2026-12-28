"""Phase 11 JSON ScenarioLoader tests."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from warehouse_sim.enums import CellType, RobotStatus
from warehouse_sim.scenario_loader import ScenarioLoader, ScenarioValidationError


class ScenarioLoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.loader = ScenarioLoader()
        self.data = {
            "name": "loader-test",
            "warehouse": {
                "width": 2,
                "height": 2,
                "cells": [
                    {"x": 0, "y": 0, "type": "charging_dock"},
                    {"x": 0, "y": 1, "type": "shelf"},
                    {"x": 1, "y": 0, "type": "narrow_aisle"},
                    {"x": 1, "y": 1, "type": "floor"},
                ],
                "charging_docks": [[0, 0]],
            },
            "battery_config": {
                "low_battery_threshold": 20,
                "movement_energy_cost": 1,
                "charging_rate": 25,
            },
            "robots": [
                {"id": "picker", "type": "picker", "position": [1, 1], "battery": 50},
                {"id": "drone", "type": "drone", "position": [1, 1], "battery": 60, "scan_range": 3},
            ],
            "orders": [{
                "id": "order-1", "pickup": [1, 1], "delivery": [0, 0],
                "load_size": "small", "created_tick": 4,
            }],
            "simulation": {"random_seed": 7, "max_ticks": 50},
            "faults": [{"robot_id": "picker", "tick": 10, "reason": "planned test fault"}],
        }

    def test_valid_mapping_constructs_domain_objects_and_references(self) -> None:
        scenario = self.loader.from_mapping(self.data)
        self.assertEqual(scenario.name, "loader-test")
        self.assertEqual(scenario.max_ticks, 50)
        self.assertEqual(scenario.random_seed, 7)
        self.assertEqual(len(scenario.robots), 2)
        self.assertEqual(scenario.orders[0].created_tick, 4)
        self.assertIs(scenario.robots[0].position, scenario.warehouse.get_cell(1, 1))
        self.assertIs(scenario.orders[0].pickup, scenario.warehouse.get_cell(1, 1))
        self.assertIs(scenario.warehouse.docks[0].location, scenario.warehouse.get_cell(0, 0))
        self.assertEqual(scenario.robots[0].low_battery_threshold, 20)
        self.assertEqual(scenario.robots[0].state, RobotStatus.IDLE)

    def test_loading_same_json_is_deterministic(self) -> None:
        first = self.loader.from_mapping(self.data)
        second = self.loader.from_mapping(copy.deepcopy(self.data))
        self.assertEqual([robot.robot_id for robot in first.robots], ["picker", "drone"])
        self.assertEqual([order.order_id for order in first.orders], ["order-1"])
        self.assertEqual(first.warehouse.docks[0].location.get_position(), second.warehouse.docks[0].location.get_position())
        self.assertEqual(first.random_seed, second.random_seed)

    def test_load_file_and_malformed_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scenario.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            self.assertEqual(self.loader.load(path).name, "loader-test")
            path.write_text("{not valid", encoding="utf-8")
            with self.assertRaisesRegex(ScenarioValidationError, "malformed JSON"):
                self.loader.load(path)
        with self.assertRaises(FileNotFoundError):
            self.loader.load("does-not-exist.json")

    def test_invalid_root_and_missing_required_fields(self) -> None:
        with self.assertRaisesRegex(ScenarioValidationError, "root"):
            self.loader.from_mapping([])
        invalid = copy.deepcopy(self.data)
        del invalid["warehouse"]
        with self.assertRaisesRegex(ScenarioValidationError, "warehouse"):
            self.loader.from_mapping(invalid)

    def test_invalid_dimensions_and_coordinates(self) -> None:
        invalid = copy.deepcopy(self.data)
        invalid["warehouse"]["width"] = True
        with self.assertRaisesRegex(ScenarioValidationError, "warehouse.width"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["robots"][0]["position"] = [9, 9]
        with self.assertRaisesRegex(ScenarioValidationError, "outside warehouse bounds"):
            self.loader.from_mapping(invalid)

    def test_duplicate_and_missing_cells_are_rejected(self) -> None:
        invalid = copy.deepcopy(self.data)
        invalid["warehouse"]["cells"][1] = invalid["warehouse"]["cells"][0]
        with self.assertRaisesRegex(ScenarioValidationError, "duplicate coordinate"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["warehouse"]["cells"] = invalid["warehouse"]["cells"][:-1]
        with self.assertRaisesRegex(ScenarioValidationError, "missing coordinates"):
            self.loader.from_mapping(invalid)

    def test_unknown_cell_robot_and_load_types_are_rejected(self) -> None:
        invalid = copy.deepcopy(self.data)
        invalid["warehouse"]["cells"][0]["type"] = "teleporter"
        with self.assertRaisesRegex(ScenarioValidationError, "unsupported cell type"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["robots"][0]["type"] = "autonomous"
        with self.assertRaisesRegex(ScenarioValidationError, "unsupported robot type"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["orders"][0]["load_size"] = "huge"
        with self.assertRaisesRegex(ScenarioValidationError, "unsupported load size"):
            self.loader.from_mapping(invalid)

    def test_duplicate_identifiers_and_same_layer_conflict_are_rejected(self) -> None:
        invalid = copy.deepcopy(self.data)
        invalid["robots"][1]["id"] = "picker"
        with self.assertRaisesRegex(ScenarioValidationError, "duplicate robot"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["robots"][0]["type"] = "forklift"
        invalid["robots"][1]["type"] = "forklift"
        invalid["robots"][1].pop("scan_range")
        with self.assertRaisesRegex(ScenarioValidationError, "same-layer"):
            self.loader.from_mapping(invalid)

    def test_ground_and_air_same_coordinate_are_allowed(self) -> None:
        scenario = self.loader.from_mapping(self.data)
        self.assertEqual(len(scenario.movement_coordinator.occupancy), 2)
        self.assertIn(("ground", (1, 1)), scenario.movement_coordinator.occupancy)
        self.assertIn(("air", (1, 1)), scenario.movement_coordinator.occupancy)

    def test_invalid_battery_drone_simulation_dock_and_fault_configuration(self) -> None:
        invalid = copy.deepcopy(self.data)
        invalid["robots"][0]["battery"] = 101
        with self.assertRaisesRegex(ScenarioValidationError, "robots\[0\].battery"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["robots"][1].pop("scan_range")
        with self.assertRaisesRegex(ScenarioValidationError, "scan_range"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["battery_config"]["charging_rate"] = 0
        with self.assertRaisesRegex(ScenarioValidationError, "battery_config"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["warehouse"]["charging_docks"] = [[1, 1]]
        with self.assertRaisesRegex(ScenarioValidationError, "charging_docks"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["faults"][0]["robot_id"] = "missing"
        with self.assertRaisesRegex(ScenarioValidationError, "declared robot"):
            self.loader.from_mapping(invalid)

    def test_invalid_order_and_simulation_configuration(self) -> None:
        invalid = copy.deepcopy(self.data)
        invalid["orders"][0]["pickup"] = invalid["orders"][0]["delivery"]
        with self.assertRaisesRegex(ScenarioValidationError, "pickup and delivery"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["simulation"]["random_seed"] = -1
        with self.assertRaisesRegex(ScenarioValidationError, "random_seed"):
            self.loader.from_mapping(invalid)
        invalid = copy.deepcopy(self.data)
        invalid["simulation"]["max_ticks"] = 0
        with self.assertRaisesRegex(ScenarioValidationError, "max_ticks"):
            self.loader.from_mapping(invalid)

    def test_sample_scenarios_load(self) -> None:
        paths = sorted(Path("scenarios").glob("*.json"))
        self.assertGreaterEqual(len(paths), 9)
        for path in paths:
            with self.subTest(path=path.name):
                scenario = self.loader.load(path)
                self.assertTrue(scenario.name)
                self.assertGreater(scenario.max_ticks, 0)


if __name__ == "__main__":
    unittest.main()
