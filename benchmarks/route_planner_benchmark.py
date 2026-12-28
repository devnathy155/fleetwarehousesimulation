"""Reproducible Phase 6 route-planner comparison.

Run from the project root with:

    .\\.venv\\Scripts\\python.exe benchmarks\\route_planner_benchmark.py

The benchmark uses identical open grids and PickerRobot instances for both
planners. Measurements are illustrative experiments, not a substitute for a
formal complexity analysis.
"""

from __future__ import annotations

import json
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from warehouse_sim.charging_dock import ChargingDock
from warehouse_sim.enums import CellType
from warehouse_sim.grid import Grid, GridCell
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.routing.iterative_planner import IterativePlanner
from warehouse_sim.routing.recursive_planner import RecursivePlanner
from warehouse_sim.warehouse import Warehouse


class CountingGrid(Grid):
    """Grid variant used only to count neighbour expansions."""

    def __init__(self, width: int, height: int, cells: list[GridCell]) -> None:
        super().__init__(width, height, cells)
        self.neighbor_calls = 0

    def get_neighbors(self, cell: GridCell) -> list[GridCell]:
        self.neighbor_calls += 1
        return super().get_neighbors(cell)


class CountingPicker(PickerRobot):
    """Picker variant used only to count movement checks."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[arg-type]
        self.enter_checks = 0

    def can_enter(self, cell: GridCell) -> bool:
        self.enter_checks += 1
        return super().can_enter(cell)


def make_open_warehouse(width: int, height: int) -> Warehouse:
    cells = [
        GridCell(
            x,
            y,
            CellType.CHARGING_DOCK if (x, y) == (0, 0) else CellType.FLOOR,
        )
        for x in range(width)
        for y in range(height)
    ]
    grid = CountingGrid(width, height, cells)
    return Warehouse(grid, [ChargingDock(grid.get_cell(0, 0))])


def measure(planner: object, width: int, height: int, repeats: int = 5) -> dict[str, object]:
    durations: list[float] = []
    peaks: list[int] = []
    route_length = 0
    expansion_count = 0
    movement_checks = 0
    max_recursive_depth = 0
    status = "completed"

    for _ in range(repeats):
        warehouse = make_open_warehouse(width, height)
        start = warehouse.get_cell(0, 0)
        destination = warehouse.get_cell(width - 1, height - 1)
        robot = CountingPicker("benchmark", start, 100)

        active_depth = 0

        def trace(frame: object, event: str, arg: object) -> object:
            nonlocal active_depth, max_recursive_depth
            code = getattr(frame, "f_code", None)
            if code is not None and code.co_name == "search":
                if event == "call":
                    active_depth += 1
                    max_recursive_depth = max(max_recursive_depth, active_depth)
                elif event == "return":
                    active_depth -= 1
            return trace

        tracemalloc.start()
        if isinstance(planner, RecursivePlanner):
            sys.settrace(trace)
        started = time.perf_counter()
        try:
            route = planner.find_route(start, destination, warehouse, robot)  # type: ignore[attr-defined]
        except RecursionError:
            route = None
            status = "RecursionError"
        finally:
            elapsed = time.perf_counter() - started
            if isinstance(planner, RecursivePlanner):
                sys.settrace(None)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

        durations.append(elapsed)
        peaks.append(peak)
        route_length = len(route or [])
        expansion_count = warehouse.grid.neighbor_calls  # type: ignore[attr-defined]
        movement_checks = robot.enter_checks

    return {
        "planner": type(planner).__name__,
        "layout": f"{width}x{height}",
        "status": status,
        "repeats": repeats,
        "route_length": route_length,
        "median_time_ms": round(statistics.median(durations) * 1000, 3),
        "median_peak_bytes": int(statistics.median(peaks)),
        "neighbor_expansions": expansion_count,
        "movement_checks": movement_checks,
        "max_recursive_search_depth": max_recursive_depth,
    }


def recursion_limit_experiment() -> dict[str, object]:
    """Compare both planners under a temporarily reduced recursion limit."""
    old_limit = sys.getrecursionlimit()
    warehouse = make_open_warehouse(1, 200)
    start = warehouse.get_cell(0, 0)
    destination = warehouse.get_cell(0, 199)
    results: dict[str, object] = {"original_limit": old_limit, "temporary_limit": 100}
    try:
        sys.setrecursionlimit(100)
        recursive_robot = CountingPicker("recursive-limit", start, 100)
        try:
            RecursivePlanner().find_route(
                start, destination, warehouse, recursive_robot
            )
            results["recursive_result"] = "completed"
        except RecursionError:
            results["recursive_result"] = "RecursionError"

        iterative_robot = CountingPicker("iterative-limit", start, 100)
        route = IterativePlanner().find_route(
            start, destination, warehouse, iterative_robot
        )
        results["iterative_result"] = (
            f"completed ({len(route or [])} cells)"
        )
    finally:
        sys.setrecursionlimit(old_limit)
    results["restored_limit"] = sys.getrecursionlimit()
    return results


def main() -> None:
    result = {
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "layouts": [
            measure(RecursivePlanner(), 25, 25),
            measure(IterativePlanner(), 25, 25),
            measure(RecursivePlanner(), 50, 50),
            measure(IterativePlanner(), 50, 50),
        ],
        "recursion_limit_experiment": recursion_limit_experiment(),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
