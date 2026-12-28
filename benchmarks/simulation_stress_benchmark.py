"""Phase 15D controlled simulation stress and scalability experiments.

This is an evaluation script, not production simulation functionality. It uses
only the standard library and ScenarioLoader's public mapping contract.
Timing covers SimulationEngine execution only: scenario construction and file
logging are deliberately outside the timed section. Memory measurements use
tracemalloc and therefore represent traced Python allocations, not process RSS.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import time
import tracemalloc
from collections import Counter
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from warehouse_sim.scenario_loader import ScenarioLoader
from warehouse_sim.simulation import SimulationEngine
from warehouse_sim.simulation_logger import SimulationLogger


EVIDENCE_ROOT = PROJECT_ROOT / "evidence" / "phase15d"
SCENARIO_ROOT = EVIDENCE_ROOT / "scenarios"


def build_mapping(
    width: int,
    height: int,
    robot_count: int,
    order_count: int,
    *,
    seed: int = 42,
    random_fault_probability: float = 0.0,
    recovery_ticks: int | None = None,
) -> dict[str, Any]:
    """Build a valid, reachable deterministic workload mapping."""
    if robot_count % 4:
        raise ValueError("robot_count must be divisible by four")
    docks = [[0, 0], [width - 1, height - 1]]
    blocked = {(width // 2, height // 2)}
    narrow = {(width // 2, max(1, height // 2 - 1))}
    cells = []
    for x in range(width):
        for y in range(height):
            position = (x, y)
            cell_type = "floor"
            if list(position) in docks:
                cell_type = "charging_dock"
            elif position in blocked:
                cell_type = "blocked"
            elif position in narrow:
                cell_type = "narrow_aisle"
            cells.append({"x": x, "y": y, "type": cell_type})

    ground_positions = [
        (x, y)
        for y in range(height)
        for x in range(width)
        if (x, y) not in blocked and (x, y) not in {(0, 0), (width - 1, height - 1)}
    ]
    robot_specs: list[dict[str, Any]] = []
    type_cycle = ("picker", "forklift", "eco", "drone")
    per_type = robot_count // 4
    for index in range(robot_count):
        robot_type = type_cycle[index % 4]
        slot = index // 4
        if robot_type == "drone":
            position = ground_positions[slot * 3]
        else:
            position = ground_positions[slot * 3 + (index % 4)]
        spec: dict[str, Any] = {
            "id": f"{robot_type}-{slot + 1}",
            "type": robot_type,
            "position": list(position),
            "battery": 100,
        }
        if robot_type == "drone":
            spec["scan_range"] = 2
        robot_specs.append(spec)

    # Keep the workload in a deterministic local band. This separates order
    # workload from a full-grid traversal and keeps the stress matrix practical.
    work_cells = [
        position for position in ground_positions
        if position not in {(x, y) for x, y in ground_positions[:per_type]}
    ][:max(10, robot_count * 2)]
    if not work_cells:
        work_cells = ground_positions
    orders = []
    for index in range(order_count):
        pickup = work_cells[(index * 3) % len(work_cells)]
        delivery = work_cells[(index * 3 + 1) % len(work_cells)]
        if pickup == delivery:
            delivery = work_cells[(index * 3 + 2) % len(work_cells)]
        orders.append({
            "id": f"order-{index + 1}",
            "pickup": list(pickup),
            "delivery": list(delivery),
            "load_size": "large" if index % 4 == 0 else "small",
            "created_tick": 0,
        })

    mapping: dict[str, Any] = {
        "name": f"phase15d-{width}x{height}-{robot_count}r-{order_count}o",
        "warehouse": {
            "width": width,
            "height": height,
            "cells": cells,
            "charging_docks": docks,
        },
        "robots": robot_specs,
        "orders": orders,
        # A bounded evaluation horizon keeps an overloaded workload observable
        # without allowing one pathological case to monopolise the matrix.
        "simulation": {"random_seed": seed, "max_ticks": max(60, order_count * 5)},
    }
    if random_fault_probability:
        mapping["random_faults"] = {
            "probability": random_fault_probability,
            "recovery_ticks": recovery_ticks,
        }
    return mapping


def load_mapping(mapping: dict[str, Any]):
    return ScenarioLoader().from_mapping(mapping, source="phase15d")


def run_once(mapping: dict[str, Any], *, trace_memory: bool = False) -> dict[str, Any]:
    scenario = load_mapping(mapping)
    logger = SimulationLogger()
    initial_positions = {
        robot.robot_id: robot.position.get_position() for robot in scenario.robots
    }
    if trace_memory:
        tracemalloc.start()
    started = time.perf_counter()
    engine = SimulationEngine(scenario, logger)
    tick_position_trace: list[dict[str, Any]] = []
    while not engine.terminated:
        before = {
            robot.robot_id: robot.position.get_position() for robot in scenario.robots
        }
        engine.step()
        after = {
            robot.robot_id: robot.position.get_position() for robot in scenario.robots
        }
        tick_position_trace.append({"before": before, "after": after})
    statistics_result = engine.statistics
    elapsed = time.perf_counter() - started
    peak = 0
    if trace_memory:
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    movement_events = [event for event in logger.events if event.name == "movement_completed"]
    event_bytes = logger.to_bytes()
    report = {
        "scenario": mapping["name"],
        "grid": f"{mapping['warehouse']['width']}x{mapping['warehouse']['height']}",
        "robots": len(mapping["robots"]),
        "orders": len(mapping["orders"]),
        "duration_ms": round(elapsed * 1000, 3),
        "peak_traced_bytes": peak,
        "ticks": statistics_result.total_ticks,
        "delivered": statistics_result.delivered_orders,
        "undelivered": statistics_result.undelivered_orders,
        "movements": len(movement_events),
        "charging_events": statistics_result.charging_events,
        "faults": statistics_result.faults_processed,
        "recoveries": statistics_result.faults_recovered,
        "deadlocks_detected": statistics_result.deadlocks_detected,
        "deadlocks_resolved": statistics_result.deadlocks_resolved,
        "deadlocks_unresolved": statistics_result.deadlocks_unresolved,
        "termination_reason": statistics_result.termination_reason,
        "log_sha256": hashlib.sha256(event_bytes).hexdigest(),
        "average_delivery_time_by_robot_type": delivery_averages(scenario),
    }
    return {"result": report, "logger": logger, "engine": engine,
            "initial_positions": initial_positions,
            "tick_position_trace": tick_position_trace}


def delivery_averages(scenario) -> dict[str, float | None]:
    robot_types = {robot.robot_id: robot.get_type() for robot in scenario.robots}
    grouped: dict[str, list[int]] = {}
    for order in scenario.orders:
        if order.completed_tick is None or order.assigned_robot_id is None:
            continue
        robot_type = robot_types.get(order.assigned_robot_id)
        if robot_type is not None:
            grouped.setdefault(robot_type, []).append(
                order.completed_tick - order.created_tick
            )
    return {
        robot_type: round(statistics.mean(values), 3) if values else None
        for robot_type, values in sorted(grouped.items())
    }


def validate_invariants(run: dict[str, Any]) -> dict[str, Any]:
    """Check observable movement/order invariants in one completed run."""
    engine = run["engine"]
    logger = run["logger"]
    robots = {robot.robot_id: robot for robot in engine.scenario.robots}
    violations: list[str] = []
    movements_by_tick = Counter()
    for tick_index, positions in enumerate(run["tick_position_trace"]):
        for robot_id, before in positions["before"].items():
            after = positions["after"][robot_id]
            distance = abs(after[0] - before[0]) + abs(after[1] - before[1])
            if distance > 1:
                violations.append(
                    f"robot moved more than one cell in tick {tick_index}: {robot_id}"
                )
    previous_positions = dict(run["initial_positions"])
    faulted: set[str] = set()
    for event in logger.events:
        details = dict(event.details)
        if event.name == "robot_faulted":
            faulted.add(details["robot_id"])
            continue
        if event.name == "robot_recovered":
            faulted.discard(details["robot_id"])
            continue
        if event.name != "movement_completed":
            continue
        robot_id = details["robot_id"]
        position = tuple(details["position"])
        robot = robots[robot_id]
        movements_by_tick[(event.tick, robot_id)] += 1
        previous_positions[robot_id] = position
        if not (0 <= position[0] < engine.scenario.warehouse.grid.width):
            violations.append(f"out-of-bounds x: {robot_id} at {position}")
        if not (0 <= position[1] < engine.scenario.warehouse.grid.height):
            violations.append(f"out-of-bounds y: {robot_id} at {position}")
        if details["battery"] < 0 or details["battery"] > 100:
            violations.append(f"battery range: {robot_id}")
        if robot_id in faulted:
            violations.append(f"faulted movement: {robot_id}")
    if any(count > 1 for count in movements_by_tick.values()):
        violations.append("robot moved more than once in a tick")
    order_ids = [order.order_id for order in engine.scenario.orders]
    if len(order_ids) != len(set(order_ids)):
        violations.append("duplicate order identifiers")
    occupancy = engine.scenario.movement_coordinator.occupancy
    if len(occupancy) != len(set(occupancy.values())):
        violations.append("same-layer occupancy collision")
    if engine.scenario.movement_coordinator.charging_reservations:
        violations.append("charging reservations remain at termination")
    stats = engine.statistics
    if stats.delivered_orders + stats.undelivered_orders != stats.total_orders:
        violations.append("order count reconciliation failed")
    return {"passed": not violations, "violations": violations}


def experiment_rows() -> list[dict[str, Any]]:
    experiments = []
    for label, values in (
        ("warehouse_size", [(5, 5, 8, 5), (10, 10, 8, 5), (20, 20, 8, 5), (30, 30, 8, 5)]),
        ("fleet_size", [(20, 20, 4, 25), (20, 20, 8, 25), (20, 20, 16, 25), (20, 20, 24, 25)]),
        ("order_workload", [(20, 20, 8, 10), (20, 20, 8, 15), (20, 20, 8, 20), (20, 20, 8, 25)]),
        ("combined_stress", [(5, 5, 4, 5), (10, 10, 8, 10), (20, 20, 16, 15), (30, 30, 24, 20)]),
    ):
        for index, (width, height, robots, orders) in enumerate(values):
            mapping = build_mapping(width, height, robots, orders, seed=100 + index)
            timings = []
            last_run = None
            repetitions = 3 if orders <= 15 and robots <= 8 else 1
            for _ in range(repetitions):
                last_run = run_once(mapping)
                timings.append(last_run["result"]["duration_ms"])
            memory_run = run_once(mapping, trace_memory=True)
            result = dict(last_run["result"])
            result.update({
                "experiment": label,
                "repetitions": repetitions,
                "median_duration_ms": round(statistics.median(timings), 3),
                "min_duration_ms": min(timings),
                "max_duration_ms": max(timings),
                "peak_traced_bytes": memory_run["result"]["peak_traced_bytes"],
                "invariants": validate_invariants(memory_run),
            })
            experiments.append(result)
            SCENARIO_ROOT.mkdir(parents=True, exist_ok=True)
            (SCENARIO_ROOT / f"{label}_{width}x{height}_{robots}r_{orders}o.json").write_text(
                json.dumps(mapping, indent=2) + "\n", encoding="utf-8"
            )
    return experiments


def fault_rows() -> list[dict[str, Any]]:
    rows = []
    for probability in (0.0, 0.02, 0.05, 0.10):
        mapping = build_mapping(20, 20, 8, 25, seed=777,
                                random_fault_probability=probability,
                                recovery_ticks=2)
        run = run_once(mapping)
        row = dict(run["result"])
        row["probability"] = probability
        row["invariants"] = validate_invariants(run)
        rows.append(row)
    return rows


def determinism_result() -> dict[str, Any]:
    mapping = build_mapping(20, 20, 8, 25, seed=4242,
                            random_fault_probability=0.05, recovery_ticks=2)
    run = run_once(mapping)
    result = dict(run["result"])
    return result


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    flattened = []
    for row in rows:
        item = dict(row)
        item["invariants"] = json.dumps(item.get("invariants", {}), sort_keys=True)
        item["average_delivery_time_by_robot_type"] = json.dumps(
            item.get("average_delivery_time_by_robot_type", {}), sort_keys=True
        )
        flattened.append(item)
    keys = sorted({key for row in flattened for key in row})
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(flattened)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("experiments", "determinism"), default="experiments")
    args = parser.parse_args()
    EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True)
    metadata = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "timing_scope": "SimulationEngine execution; excludes scenario construction and file logging",
        "memory_scope": "peak traced Python allocations from tracemalloc; not process RSS",
        "repetitions": 3,
    }
    if args.mode == "determinism":
        print(json.dumps(determinism_result(), sort_keys=True))
        return
    rows = experiment_rows()
    faults = fault_rows()
    output = {"metadata": metadata, "scalability": rows, "fault_tolerance": faults}
    (EVIDENCE_ROOT / "stress_results.json").write_text(
        json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_csv(EVIDENCE_ROOT / "scalability_results.csv", rows)
    write_csv(EVIDENCE_ROOT / "fault_tolerance_results.csv", faults)
    print(json.dumps(output, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
