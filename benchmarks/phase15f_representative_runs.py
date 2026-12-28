"""Record representative Phase 15F scenario outcomes."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger


SCENARIOS = (
    "scenarios/low_battery_charging.json",
    "scenarios/eco_robot_charging.json",
    "scenarios/fault_recovery.json",
    "scenarios/seeded_random_fault_recovery.json",
    "scenarios/recoverable_deadlock.json",
    "scenarios/unresolvable_deadlock.json",
    "scenarios/route_oscillation_regression.json",
    "scenarios/eco_robot_mixed_fleet.json",
    "evidence/phase15f/charging_contention_scenario.json",
)


def main() -> None:
    results = []
    loader = ScenarioLoader()
    for scenario_path in SCENARIOS:
        scenario = loader.load(scenario_path)
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        engine.run()
        event_lines = logger.to_bytes()
        results.append(
            {
                "scenario": scenario_path,
                "event_sha256": hashlib.sha256(event_lines).hexdigest(),
                "event_counts": dict(Counter(event.name for event in logger.events)),
                "statistics": {
                    field: getattr(engine.statistics, field)
                    for field in engine.statistics.__slots__
                },
            }
        )
    output = Path("evidence/phase15f/representative_runs.json")
    output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
