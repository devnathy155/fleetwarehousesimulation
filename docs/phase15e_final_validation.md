# Phase 15E final validation

## Automated validation

```text
Ran 306 tests in 1.510s
OK
```

Coverage.py final totals:

- Statements: 2,068 of 2,176 covered — 95%.
- Branch transitions: 763 of 868 covered — 88%.
- Combined branch-aware Coverage.py figure: 93%.
- HTML report: `htmlcov/index.html`.
- JSON report: `coverage.json`.
- `python -m compileall warehouse_sim`: passed.

The raw outputs are in `evidence/phase15e/final_tests_verbose.txt`,
`final_coverage_tests_verbose.txt` and `final_coverage_report.txt`.

## Statistics reconciliation

Representative basic and seeded-fault executions were independently compared
with `SimulationReport`. Total orders, delivered/undelivered orders, faults,
recoveries, charging events and deadlock counts all reconciled to `True` in
`evidence/phase15e/statistics_reconciliation.json`.

## Code-quality review

The review found no mutable default arguments, unnecessary production
dependencies, debugging prints or uncontrolled global simulation RNG. One
minor correction removed an unused `asdict` import and unused local variable
from `warehouse_sim/__main__.py`. The README's obsolete Phase 1 command was
also corrected to the current required `--scenario` CLI.

## Software readiness

## Phase 15F correction

Phase 15F corrected the charging-dock physical occupancy gap. The complete
suite ran 314 tests and passed. The final production-only report contains
2,214 statements and 892 branches: 2,106 statements are covered (95.12%),
787 branch transitions are covered (88.23%), and the combined Coverage.py
figure is 93.14%. `compileall warehouse_sim` also passed.

The corrected one-dock scenario delivered both orders in 29 ticks, with two
deterministic dock departures and no deadlock. Two independent seed-902 logs
had the same SHA-256. Raw outputs are in `evidence/phase15f/`.

The software is ready for a final academic review as a validated coursework
implementation, subject to the known limitations and manual UML reconciliation
listed in the companion documents. The unavailable original brief and
unverified Git-history requirement remain submission checks rather than
software defects.
