"""Meaningful Phase 15C loader and boundary validation tests."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from warehouse_sim.scenario_loader import ScenarioLoader, ScenarioValidationError


class ScenarioBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.loader = ScenarioLoader()
        self.base = json.loads(
            Path("scenarios/eco_robot_basic.json").read_text(encoding="utf-8")
        )

    def invalid(self, mutate) -> None:
        data = copy.deepcopy(self.base)
        mutate(data)
        with self.assertRaises(ScenarioValidationError):
            self.loader.from_mapping(data)

    def test_file_and_root_errors(self) -> None:
        with self.assertRaises(TypeError):
            self.loader.load(3)  # type: ignore[arg-type]
        with self.assertRaises(FileNotFoundError):
            self.loader.load("does-not-exist.json")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{bad", encoding="utf-8")
            with self.assertRaises(ScenarioValidationError):
                self.loader.load(path)
            with self.assertRaises(ScenarioValidationError):
                self.loader.load(Path(directory))
        with self.assertRaises(ScenarioValidationError):
            self.loader.from_mapping([])
        self.invalid(lambda d: d.pop("name"))
        self.invalid(lambda d: d.update(name="  "))
        self.invalid(lambda d: d.update(simulation=[]))

    def test_warehouse_shape_and_cell_errors(self) -> None:
        self.invalid(lambda d: d["warehouse"].update(width=True))
        self.invalid(lambda d: d["warehouse"].update(height=0))
        self.invalid(lambda d: d["warehouse"].update(cells=[]))
        self.invalid(lambda d: d["warehouse"].update(cells=[1]))
        self.invalid(lambda d: d["warehouse"]["cells"][0].update(type=1))
        self.invalid(lambda d: d["warehouse"]["cells"][0].update(type="unknown"))
        self.invalid(lambda d: d["warehouse"]["cells"][0].update(x=99))
        self.invalid(lambda d: d["warehouse"].update(charging_docks="bad"))
        self.invalid(lambda d: d["warehouse"].update(charging_docks=[[0, 0], [0, 0]]))

    def test_robot_errors(self) -> None:
        self.invalid(lambda d: d.update(robots="bad"))
        self.invalid(lambda d: d["robots"].__setitem__(0, 1))
        self.invalid(lambda d: d["robots"][0].update(type="unknown"))
        self.invalid(lambda d: d["robots"][0].update(position=[99, 0]))
        self.invalid(lambda d: d["robots"][0].update(battery=True))
        self.invalid(lambda d: d["robots"][0].update(scan_range=2))
        self.invalid(lambda d: d["robots"].append(copy.deepcopy(d["robots"][0])))

    def test_order_and_event_errors(self) -> None:
        self.invalid(lambda d: d.update(orders="bad"))
        self.invalid(lambda d: d["orders"][0].update(id=""))
        self.invalid(lambda d: d["orders"][0].update(load_size="huge"))
        self.invalid(lambda d: d["orders"][0].update(pickup=[99, 0]))
        self.invalid(lambda d: d.update(faults="bad"))
        self.invalid(lambda d: d.update(recoveries=[{"robot_id": "missing", "tick": 1}]))
        self.invalid(lambda d: d.update(recoveries=[{"robot_id": "eco-1", "tick": -1}]))
        self.invalid(lambda d: d.update(random_faults={"probability": True}))
        self.invalid(lambda d: d.update(random_faults={"probability": 1.1}))
        self.invalid(lambda d: d.update(random_faults={"probability": 0.2, "recovery_ticks": 0}))

    def test_optional_collections_and_nested_shapes(self) -> None:
        data = copy.deepcopy(self.base)
        data["warehouse"].pop("charging_docks")
        self.loader.from_mapping(data)
        self.invalid(lambda d: d["warehouse"].update(charging_docks=[[0, 0, 0]]))
        self.invalid(lambda d: d.update(battery_config=[]))
        self.invalid(lambda d: d["robots"].__setitem__(0, {"id": "picker-1"}))
        self.invalid(lambda d: d["orders"].__setitem__(0, 1))
        self.invalid(lambda d: d["orders"].append(copy.deepcopy(d["orders"][0])))
        self.invalid(lambda d: d["orders"][0].update(delivery=d["orders"][0]["pickup"]))
        self.invalid(lambda d: d.update(faults=[1]))
        self.invalid(lambda d: d.update(faults=[{"robot_id": "picker-1", "tick": 1, "reason": " "}]))
        self.invalid(lambda d: d.update(recoveries="bad"))
        self.invalid(lambda d: d.update(recoveries=[1]))
        self.invalid(lambda d: d.update(recoveries=[{"robot_id": "picker-1", "tick": 1}, {"robot_id": "picker-1", "tick": 1}]))

    def test_scalar_and_coordinate_boundaries(self) -> None:
        self.invalid(lambda d: d["warehouse"]["cells"][0].update(x=True))
        self.invalid(lambda d: d["warehouse"]["cells"][0].update(x=[0]))
        self.invalid(lambda d: d["robots"][0].update(id=1))
        self.invalid(lambda d: d["robots"][0].update(id="  "))
        self.invalid(lambda d: d["simulation"].update(max_ticks=0))
        self.invalid(lambda d: d["simulation"].update(random_seed=-1))
        self.invalid(lambda d: d["orders"][0].update(created_tick=True))

    def test_robot_cell_and_dock_consistency_rules(self) -> None:
        data = copy.deepcopy(self.base)
        data["warehouse"]["cells"][1]["type"] = "blocked"
        data["warehouse"]["cells"][1]["x"] = 1
        data["robots"][0]["type"] = "forklift"
        data["robots"][0]["position"] = [1, 0]
        self.invalid(lambda d: d.update(warehouse=data["warehouse"], robots=data["robots"]))
        data = copy.deepcopy(self.base)
        next(cell for cell in data["warehouse"]["cells"] if (cell["x"], cell["y"]) == (1, 0))["type"] = "charging_dock"
        self.invalid(lambda d: d.update(warehouse=data["warehouse"]))


if __name__ == "__main__":
    unittest.main()
