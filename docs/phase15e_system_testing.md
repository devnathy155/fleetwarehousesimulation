# Phase 15E system testing table

| Test ID | Scenario and purpose | Input | Expected result | Actual result | Pass/fail | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| ST01 | Basic order delivery | `basic_warehouse.json` | One order delivered | 1/1 delivered, 4 ticks | PASS | `statistics_reconciliation.json` |
| ST02 | Multiple robots/orders | `multiple_robots_orders.json` | Reachable orders progress | Existing integration test passed | PASS | `test_simulation_engine.py` |
| ST03 | Forklift restriction | Narrow aisle scenario | Forklift refuses narrow aisle | Restriction enforced | PASS | `test_forklift_robot.py` |
| ST04 | Drone air layer | `ground_air_layers.json` | Drone scans without ground collision | Deterministic scans completed | PASS | `test_drone_scanner.py` |
| ST05 | EcoRobot operation | EcoRobot scenarios | Small load and fractional cost work | Tests passed | PASS | `test_eco_robot_integration.py` |
| ST06 | Personalised tie-break | Tie-break scenarios | Distance/battery/ID order applied | All tie-break tests passed | PASS | `test_personalised_tie_break.py` |
| ST07 | Battery depletion | Battery tests | Refused movement does not consume energy | Verified | PASS | `test_battery_and_charging.py` |
| ST08 | Charging contention | Phase15D one-dock workload | Exclusive charging and both orders progress | Corrected run: 2/2 delivered in 29 ticks; 2 departures | PASS | `phase15f/charging_contention_before.json`, `phase15f/charging_contention_after.json` |
| ST09 | Scheduled fault recovery | `fault_recovery.json` | Fault recovery preserves order | Existing test passed | PASS | `test_fault_recovery.py` |
| ST10 | Seeded random recovery | `seeded_random_fault_recovery.json` | Fault recovers and order delivers | Random fault/recovery/order delivery verified | PASS | `statistics_reconciliation.json` |
| ST11 | Permanent fault | Random fault without recovery | Fault remains controlled | Faulted capacity remains bounded | PASS | `test_seeded_faults.py` |
| ST12 | Recoverable deadlock | `recoverable_deadlock.json` | Cycle resolves and orders deliver | 1 resolved, 2/2 delivered | PASS | `additional_experiments.json` |
| ST13 | Unresolvable deadlock | `unresolvable_deadlock.json` | Safe explicit termination | 1 unresolved, explicit termination | PASS | `additional_experiments.json` |
| ST14 | Route oscillation regression | `route_oscillation_regression.json` | No repeated oscillation | Regression delivered order | PASS | `test_route_stability.py` |
| ST15 | Invalid JSON | Malformed temporary JSON | Validation error | Rejected | PASS | `test_scenario_loader.py` |
| ST16 | Invalid configuration | Invalid dimensions/types/events | Validation error | Boundary suite passed | PASS | `test_phase15c_boundaries.py` |
| ST17 | Same-seed determinism | Two processes, seed 4242 | Byte-identical logs | Same SHA-256 | PASS | `determinism_run_1/2.json` |
| ST18 | Different seed | Seed 99 vs 4242 | Behaviour may differ | Fault count/outcome/hash differed | PASS | `determinism_different_seed.json` |
| ST19 | Extended EcoRobot energy | 20 equivalent moves | Compare measured consumption | Picker 20, Eco 10, 50% reduction | PASS | `additional_experiments.json` |
| ST20 | Large stress workload | 30×30, 24 robots, 20 orders | Bounded run with reconciled outcome | 14/20 delivered, max-tick termination | PASS | `stress_results.json` |

| ST21 | Charging-dock departure safety | One-dock contention and focused unit cases | Charged robot leaves through coordinator and waits safely when blocked | 8 focused tests passed; deterministic 2/2 contention run | PASS | `test_phase15f_charging_departure.py`, `phase15f/charging_contention_after.json` |

The original partial charging-contention result is retained as historical
evidence. Phase 15F adds the controlled departure policy and corrected result.
