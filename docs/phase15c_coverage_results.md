# Phase 15C coverage results

Phase 15C expanded the existing regression suite with boundary-focused tests;
it did not add production features. The baseline was 296 passing tests and 90%
source-scoped branch coverage. The final run was performed with Python 3.11.9
and the project virtual environment.

## Final evidence

```text
python -m unittest discover -s tests -v
Ran 306 tests
OK

python -m coverage run --branch --source=warehouse_sim -m unittest discover -s tests -v
Ran 306 tests
OK

python -m coverage report -m
TOTAL 2176 statements, 108 missed, 868 branches, 93 partial, 93% coverage
```

The complete command output is retained in
`logs/phase15c/tests_verbose.txt`,
`logs/phase15c/coverage_tests_verbose.txt` and
`logs/phase15c/coverage_report.txt`.

Important module results:

| Module | Branch-aware coverage |
| --- | ---: |
| `scenario_loader.py` | 96% |
| `simulation.py` | 91% |
| `movement_coordinator.py` | 86% |
| `simulation_logger.py` | 87% |
| `simulation_report.py` | 91% |
| `__main__.py` | 87% |
| Whole `warehouse_sim` source | 93% |

The Grid, ChargingDock, Warehouse, Order and routing modules remain at 100%.
The remaining misses are mostly defensive coordinator state combinations,
rare simulation termination paths, logger normalisation types and the
module-entry guard. They were not covered with artificial tests because they
do not represent ordinary assignment workflows.

Additional validation commands completed for this phase:

```powershell
python -m coverage html
python -m coverage json -o coverage.json
python -m compileall -q warehouse_sim tests
```

No Git commands or UML file changes were made.
