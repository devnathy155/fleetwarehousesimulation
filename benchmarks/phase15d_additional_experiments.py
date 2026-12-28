"""Phase 15D energy, charging-contention and deadlock evidence collection."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger

EVIDENCE = PROJECT_ROOT / "evidence" / "phase15d"


def energy_mapping(robot_type: str) -> dict:
    cells = [
        {"x": x, "y": 0, "type": "charging_dock" if x == 0 else "floor"}
        for x in range(21)
    ]
    return {
        "name": f"energy-{robot_type}",
        "warehouse": {"width": 21, "height": 1, "cells": cells,
                       "charging_docks": [[0, 0]]},
        "battery_config": {"low_battery_threshold": 0, "movement_energy_cost": 1,
                            "charging_rate": 25},
        "robots": [{"id": robot_type, "type": robot_type,
                    "position": [0, 0], "battery": 100}],
        "orders": [{"id": "twenty-move-order", "pickup": [10, 0],
                    "delivery": [20, 0], "load_size": "small", "created_tick": 0}],
        "simulation": {"random_seed": 901, "max_ticks": 60},
    }


def run_mapping(mapping: dict) -> tuple[SimulationEngine, SimulationLogger]:
    scenario = ScenarioLoader().from_mapping(mapping, source="phase15d")
    logger = SimulationLogger()
    engine = SimulationEngine(scenario, logger)
    engine.run()
    return engine, logger


def energy_comparison() -> list[dict]:
    rows = []
    for robot_type in ("picker", "eco"):
        engine, logger = run_mapping(energy_mapping(robot_type))
        robot = engine.scenario.robots[0]
        moves = sum(event.name == "movement_completed" for event in logger.events)
        initial = 100
        rows.append({
            "robot_type": robot.get_type(),
            "initial_battery": initial,
            "successful_movements": moves,
            "final_battery": robot.battery,
            "energy_consumed": initial - robot.battery,
            "ticks": engine.statistics.total_ticks,
            "orders_delivered": engine.statistics.delivered_orders,
            "delivery_completion_tick": engine.scenario.orders[0].completed_tick,
            "termination_reason": engine.statistics.termination_reason,
        })
    picker = rows[0]["energy_consumed"]
    eco = rows[1]["energy_consumed"]
    reduction = ((picker - eco) / picker * 100) if picker else None
    return [{"comparison": rows, "measured_reduction_percent": reduction}]


def charging_mapping() -> dict:
    cells = []
    for x in range(5):
        for y in range(2):
            cells.append({"x": x, "y": y,
                          "type": "charging_dock" if (x, y) == (0, 0) else "floor"})
    return {
        "name": "phase15d-charging-contention",
        "warehouse": {"width": 5, "height": 2, "cells": cells,
                       "charging_docks": [[0, 0]]},
        "battery_config": {"low_battery_threshold": 20, "movement_energy_cost": 1,
                            "charging_rate": 50},
        "robots": [
            {"id": "picker-1", "type": "picker", "position": [1, 0], "battery": 10},
            {"id": "eco-1", "type": "eco", "position": [2, 0], "battery": 10},
            {"id": "forklift-1", "type": "forklift", "position": [3, 0], "battery": 10},
        ],
        "orders": [
            {"id": "contention-order-1", "pickup": [2, 1], "delivery": [4, 1],
             "load_size": "small", "created_tick": 8},
            {"id": "contention-order-2", "pickup": [4, 0], "delivery": [1, 1],
             "load_size": "large", "created_tick": 8},
        ],
        "simulation": {"random_seed": 902, "max_ticks": 100},
    }


def run_additional() -> dict:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    charging_engine, charging_logger = run_mapping(charging_mapping())
    charging_stats = charging_engine.statistics
    charging_result = {
        "statistics": charging_stats.__dict__ if hasattr(charging_stats, "__dict__") else {
            field: getattr(charging_stats, field) for field in charging_stats.__slots__
        },
        "charging_started": sum(event.name == "charging_started" for event in charging_logger.events),
        "charging_completed": sum(event.name == "charging_completed" for event in charging_logger.events),
        "dock_reservations_remaining": dict(charging_engine.scenario.movement_coordinator.charging_reservations),
        "log_sha256": hashlib.sha256(charging_logger.to_bytes()).hexdigest(),
    }
    deadlocks = []
    for name in ("recoverable_deadlock", "unresolvable_deadlock"):
        engine, logger = run_mapping(json.loads((PROJECT_ROOT / "scenarios" / f"{name}.json").read_text(encoding="utf-8")))
        deadlocks.append({
            "scenario": name,
            "statistics": {field: getattr(engine.statistics, field) for field in engine.statistics.__slots__},
            "log_sha256": hashlib.sha256(logger.to_bytes()).hexdigest(),
        })
    result = {
        "energy": energy_comparison(),
        "charging_contention": charging_result,
        "deadlocks": deadlocks,
    }
    (EVIDENCE / "additional_experiments.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    run_additional()
