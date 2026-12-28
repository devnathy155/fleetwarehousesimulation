# Phase 15C test inventory

The final suite contains 306 passing tests. The ten added tests are targeted
boundary and integration checks rather than percentage-only tests.

| Area | Representative checks | Expected evidence |
| --- | --- | --- |
| Scenario file/root validation | Non-path input, missing file, malformed JSON, directory path, invalid root/name/simulation | `ScenarioValidationError` or `FileNotFoundError` as appropriate |
| Warehouse schema | Empty cells, invalid cell objects/types, bounds, duplicate/missing docks and dock-cell mismatch | Invalid mappings are rejected before construction |
| Robot schema | Invalid collection/object, type, position, battery, scan range, duplicate identity and forklift/blocked-cell conflict | Invalid robot definitions are rejected |
| Order/events | Invalid order objects, duplicate IDs, same pickup/delivery, malformed faults/recoveries and duplicate recovery event | Invalid event data is rejected |
| Scalar boundaries | Boolean coordinates, invalid identifiers, zero max ticks, negative seed and invalid created tick | Type/value boundaries are enforced |
| Seeded faults | Disabled probability, probability-one eligible fault, same-seed equality, different-seed behaviour, random recovery and active-order requeue | Deterministic stochastic behaviour and ownership preservation |
| CLI | Subprocess success/error and direct `main()` success/error/output paths | Status codes, log output and summary output are verified |
| Regression | Full existing suite across Grid, robots, routing, orders, coordination, charging, deadlocks and reporting | 306/306 tests pass |

The full per-test output is stored under `logs/phase15c/`. Branch coverage is
reported in `docs/phase15c_coverage_results.md`.
