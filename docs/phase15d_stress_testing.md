# Phase 15D stress testing and system evaluation

Phase 15D evaluated the existing simulation using deterministic generated
workloads. The benchmark script is
`benchmarks/simulation_stress_benchmark.py`; it uses only the standard library
and does not change production behaviour.

## Method

The generator used reachable rectangular grids, two charging docks, floor,
narrow-aisle and blocked cells, all four robot types, small and large orders,
and fixed seeds. The larger combined workload was bounded to a documented
maximum tick horizon so overloaded cases could be measured without monopolising
the experiment. Timing excludes scenario construction and file logging.
Three repetitions were used for small workloads; larger fleet/workload cases
used one run because their coordinator contention made repeated runs
disproportionately expensive. Memory is peak traced Python allocation from
`tracemalloc`, not total operating-system memory.

The brief's 100-order suggestion was adjusted to a maximum 25-order controlled
workload, and the combined stress case to 20 orders, because preliminary runs
with 100 orders exceeded a reasonable development-time budget under the
bounded coordinator workload. This adjustment is recorded rather than hidden.

## Actual scalability results

Selected combined-stress results:

| Grid | Robots | Orders | Median ms | Peak traced bytes | Delivered | Termination |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 5×5 | 4 | 5 | 8.443 | 31,312 | 5/5 | all orders delivered |
| 10×10 | 8 | 10 | 28.915 | 86,808 | 9/10 | maximum ticks |
| 20×20 | 16 | 15 | 131.876 | 359,784 | 12/15 | maximum ticks |
| 30×30 | 24 | 20 | 1,704.865 | 1,002,560 | 14/20 | maximum ticks |

The full warehouse-size, fleet-size and order-workload matrices are in
`evidence/phase15d/stress_results.json` and
`evidence/phase15d/scalability_results.csv`. Execution time and traced memory
rose substantially as fleet and grid size increased. These results show
scalability pressure, not a formal asymptotic complexity proof.

All observable movement/order checks passed for the successful and bounded
runs except charging reservations remaining in some maximum-tick runs. That
means those robots were still waiting for charging at the evaluation horizon;
it is reported as an experimental limitation, not hidden as success.

## Reproduction

```powershell
.\.venv\Scripts\python.exe benchmarks\simulation_stress_benchmark.py --mode experiments
```

The generated scenario inputs are retained under
`evidence/phase15d/scenarios/`.
