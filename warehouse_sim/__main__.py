"""Command-line entry point for deterministic scenario execution."""

import argparse
import json
import sys
from dataclasses import replace

from warehouse_sim.scenario_loader import ScenarioLoader, ScenarioValidationError
from warehouse_sim.simulation_logger import SimulationLogger
from warehouse_sim.simulation_report import SimulationReport
from warehouse_sim.simulation import SimulationEngine


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a warehouse JSON scenario")
    parser.add_argument("--scenario", required=True, help="path to a scenario JSON file")
    parser.add_argument("--seed", type=int, help="non-negative deterministic seed override")
    parser.add_argument("--log", help="UTF-8 deterministic JSON-lines output path")
    parser.add_argument("--summary", help="UTF-8 deterministic JSON summary output path")
    args = parser.parse_args(argv)
    if args.seed is not None and args.seed < 0:
        parser.error("--seed must be non-negative")
    try:
        scenario = ScenarioLoader().load(args.scenario)
        if args.seed is not None:
            scenario = replace(scenario, random_seed=args.seed)
        logger = SimulationLogger()
        engine = SimulationEngine(scenario, logger)
        engine.run()
        report = SimulationReport.from_engine(engine)
        if args.log:
            logger.write(args.log)
        if args.summary:
            report.write(args.summary)
    except (FileNotFoundError, OSError, ScenarioValidationError, ValueError) as error:
        print(f"scenario error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report.to_dict(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
