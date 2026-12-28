# Phase 15D performance evaluation

Environment reported by the benchmark:

- Python 3.11.9
- Windows 10 (`AMD64`)
- Processor string: `Intel64 Family 6 Model 142 Stepping 12, GenuineIntel`
- Timing repetitions: three for small cases, one for larger cases
- Timing scope: `SimulationEngine` execution only
- Memory scope: peak `tracemalloc` bytes, not process RSS

The 30×30, 24-robot, 20-order combined case took 1,704.865 ms and used
1,002,560 peak traced bytes, delivering 14 orders in 100 ticks. The bounded
horizon terminated before the remaining six orders were delivered. Increasing
fleet size at a fixed 20×20 grid also increased measured execution cost, but
the results are affected by contention, deadlock recovery and route-search
work. They should not be presented as isolated per-component benchmarks.

The existing planner comparison was rerun. On 25×25 open grids the recursive
planner median was 126.888 ms and 275,488 traced bytes, while the iterative
planner median was 9.933 ms and 99,704 bytes. On 50×50, the recursive planner
raised `RecursionError` while the iterative planner completed in 39.348 ms with
457,864 traced bytes. This small controlled sample supports iterative planner
selection for production integration, but does not establish universal speed
or memory superiority.

The original recursion limit was restored after the temporary benchmark
experiment. Raw results are in `evidence/phase15d/route_planner_benchmark.json`.
