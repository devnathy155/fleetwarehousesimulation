# Phase 6 Route-Planner Benchmark Results

The reproducible benchmark is [route_planner_benchmark.py](../benchmarks/route_planner_benchmark.py).
Run it from the project root with:

```powershell
.\.venv\Scripts\python.exe benchmarks\route_planner_benchmark.py
```

Environment:

- Python: 3.11.9
- Platform: Windows (`win32`)
- Measurements: five repetitions per planner/layout
- Timing: `time.perf_counter()` median
- Peak memory: `tracemalloc` median peak bytes
- Search-space proxy: counted `Grid.get_neighbors()` expansions
- Both planners used identical open grids and `PickerRobot` instances.

Measured results:

| Planner | Layout | Result | Route cells | Median time | Median peak memory | Expansions | Max recursive search depth |
|---|---:|---|---:|---:|---:|---:|---:|
| RecursivePlanner | 25×25 | completed | 625 | 106.498 ms | 275,488 bytes | 624 | 625 |
| IterativePlanner | 25×25 | completed | 625 | 7.609 ms | 99,704 bytes | 625 | 0 |
| RecursivePlanner | 50×50 | `RecursionError` | 0 | 245.099 ms | 420,561 bytes | 993 | 993 |
| IterativePlanner | 50×50 | completed | 2,451 | 27.113 ms | 457,864 bytes | 2,451 | 0 |

The route planners intentionally use deterministic depth-first search rather
than claiming shortest-path behaviour. The 25×25 open-grid route therefore
visits 625 cells because DFS follows its fixed neighbour order and backtracks;
route validity and determinism are guaranteed, but optimal route length is not.

The controlled recursion-limit experiment temporarily changed the limit from
1,000 to 100 and restored it in a `finally` block:

- RecursivePlanner: `RecursionError`
- IterativePlanner: completed with a 200-cell route
- Restored interpreter limit: 1,000

The recursive planner consumes Python call-stack frames as search depth grows.
The iterative planner stores equivalent search frames as heap-allocated Python
objects in an explicit list, so it avoids the interpreter recursion limit. Both
still have linear worst-case search-space complexity, and `tracemalloc` does
not measure all interpreter or operating-system memory overhead.

These measurements support the iterative planner for later simulation
integration. The recursive planner remains useful for the Phase 6 comparison
and educational recursion analysis, but its depth limitation makes it unsafe
as the default planner for large layouts.
