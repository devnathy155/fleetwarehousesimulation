"""Create representative Phase 15E statistics/report reconciliation evidence."""

from collections import Counter
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger
from warehouse_sim.simulation_report import SimulationReport


def main() -> None:
    results = []
    for path in ("scenarios/basic_warehouse.json", "scenarios/seeded_random_fault_recovery.json"):
        scenario = ScenarioLoader().load(path)
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        engine.run()
        statistics = engine.statistics
        report = SimulationReport.from_engine(engine).to_dict()
        results.append({
            "scenario": path,
            "event_counts": dict(Counter(event.name for event in logger.events)),
            "statistics": {
                field: getattr(statistics, field) for field in statistics.__slots__
            },
            "report": report,
            "reconciles": {
                "orders": report["total_orders"] == statistics.total_orders,
                "delivered": report["delivered_orders"] == statistics.delivered_orders,
                "undelivered": report["undelivered_orders"] == statistics.undelivered_orders,
                "faults": report["faults_processed"] == statistics.faults_processed,
                "recoveries": report["faults_recovered"] == statistics.faults_recovered,
                "charging": report["charging_events"] == statistics.charging_events,
                "deadlocks": report["deadlocks_detected"] == statistics.deadlocks_detected,
            },
        })
    output = Path("evidence/phase15e/statistics_reconciliation.json")
    output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
