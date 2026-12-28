# Phase 15E requirements traceability

The original assignment brief is not present at `docs/assignment_brief.pdf` in
the current workspace. The matrix therefore uses the supplied Phase 15E
checklist and project evidence; it does not claim independent verification
against unavailable brief wording.

| ID | Requirement | Implementation | Tests | Scenario/evidence | Status | Limitation |
| --- | --- | --- | --- | --- | --- | --- |
| R01 | Python 3.11+ | Project environment | Final commands | Python 3.11.9 evidence | PASS | None observed |
| R02 | Standard-library production code | `warehouse_sim/` | Full suite | No runtime third-party dependency | PASS | Coverage is a dev tool |
| R03 | Modular package | Package modules and subpackages | Full suite | Importable `warehouse_sim` package | PASS | None observed |
| R04 | CLI execution | `warehouse_sim/__main__.py:main` | `test_cli.py` | README command produced summary | PASS | Output directories must exist |
| R05 | JSON scenario loading | `ScenarioLoader.load/from_mapping` | `test_scenario_loader.py`, Phase15C boundaries | Sample scenarios and invalid JSON | PASS | Brief unavailable |
| R06 | Deterministic tick simulation | `SimulationEngine.step/run` | `test_simulation_engine.py` | Basic and stress runs | PASS | Bounded workloads may stop at max ticks |
| R07 | Configurable seed | `SimulationEngine`, scenario `random_seed` | Determinism/seeded tests | Same-seed hashes identical | PASS | None observed |
| R08 | Immutable grid locations | `GridCell` frozen dataclass | `test_grid.py` | Grid and robot integration | PASS | None observed |
| R09 | Warehouse cell types | `CellType`, `GridCell` | `test_enums.py`, `test_grid.py` | Scenario loader validation | PASS | None observed |
| R10 | Abstract Robot | `robots/base_robot.py:Robot` | `test_base_robot.py` | Abstract instantiation rejected | PASS | None observed |
| R11 | PickerRobot | `robots/picker_robot.py:PickerRobot` | `test_picker_robot.py` | Basic delivery and restrictions | PASS | Small loads only |
| R12 | ForkliftRobot | `robots/forklift_robot.py:ForkliftRobot` | `test_forklift_robot.py` | Narrow aisle and large loads | PASS | Cannot enter narrow aisles |
| R13 | DroneScanner | `robots/drone_scanner.py:DroneScanner` | `test_drone_scanner.py` | Air-layer scans | PASS | Does not carry packages |
| R14 | Personalised EcoRobot | `robots/eco_robot.py:EcoRobot` | `test_eco_robot.py`, integration tests | 20-move energy comparison | PASS | Modelled energy only |
| R15 | Inheritance | Robot subclasses | Polymorphism tests | Shared Robot interface | PASS | None observed |
| R16 | Abstraction | ABC and abstract methods | Base Robot tests | Incomplete subclass rejected | PASS | None observed |
| R17 | Encapsulation | Protected state and snapshots | Collection/state tests | Mapping protection and read-only access | PASS | Some Python protected members remain convention-based |
| R18 | Polymorphism | Concrete `perform_task/can_enter/can_carry` | Robot polymorphism tests | Mixed-fleet scenarios | PASS | None observed |
| R19 | Protected attributes | Robot/coordinator private state | Robot and coordinator tests | `_` attributes and controlled access | PASS | Python has no hard private fields |
| R20 | Meaningful representations | `__repr__` methods | Representation tests | Robot/dock/warehouse representations | PASS | None observed |
| R21 | Input validation | Constructors and loader validators | Boundary/error suites | Invalid mappings rejected | PASS | Brief-specific error text unavailable |
| R22 | Order queue management | `OrderManager` | `test_order_manager.py` | Pending/requeue/completion flows | PASS | None observed |
| R23 | Closest suitable assignment | `OrderManager.select_robot` | Order manager tests | Distance and suitability tests | PASS | Uses BFS distance for selection |
| R24 | Personalised tie-breaking | `OrderManager.select_robot` | `test_personalised_tie_break.py` | Distance, battery and ID ordering | PASS | Policy is project-specific |
| R25 | Battery consumption | Robot/coordinator movement | Battery tests | Successful moves consume configured cost | PASS | No real-world energy interpretation |
| R26 | Low-battery handling | Coordinator charging flow | Battery/charging tests | Low battery requeue, charging and safe departure | PASS | General congestion can still cause waiting |
| R27 | Charging dock selection | `select_charging_dock` | Charging tests | Energy-reachable dock choice | PASS | Limited-dock starvation remains possible |
| R28 | Charging reservations | `ChargingDock`, coordinator | Dock and charging tests | Exclusive owner/release plus physical departure | PASS | Safe wait remains when no adjacent cell is legal |
| R29 | Collision prevention | `MovementCoordinator` occupancy/reservations | Movement/deadlock tests | Same-layer collision rejection | PASS | Stress checks found no collision |
| R30 | Central movement coordination | `MovementCoordinator` | Movement tests | Reservation before execution | PASS | None observed |
| R31 | Alternative routing | Coordinator and planners | Alternative-route tests | Refused route alternatives | PASS | DFS is not shortest-path |
| R32 | Recursive planner | `RecursivePlanner.find_route` | Recursive planner tests | Phase 6 benchmark | PASS | Recursion limit remains |
| R33 | Iterative planner | `IterativePlanner.find_route` | Iterative planner tests | Phase 6 benchmark | PASS | No universal performance claim |
| R34 | Fault handling | `report_fault`, scheduled/random processing | Fault tests | Fault events and state changes | PASS | Permanent faults can reduce capacity |
| R35 | Fault recovery | `recover_from_fault` and scheduled/random recovery | Fault/seed tests | Recovery and order requeue | PASS | Recovery timing is simulation-configured |
| R36 | Deadlock detection | Wait-for graph | Deadlock tests | Genuine cycles detected | PASS | Temporary congestion is distinct |
| R37 | Deadlock resolution | Yield/replan coordinator logic | Deadlock resolution tests | Recoverable/unresolvable scenarios | PASS | Resolution may consume a movement step |
| R38 | Deterministic logging | `SimulationLogger` | Logger/determinism tests | Stable JSON-lines hashes | PASS | Timing excluded from logs |
| R39 | Final statistics | `SimulationStatistics` | Engine/report tests | Report reconciliation evidence | PASS | Max-tick cases are incomplete by design |
| R40 | Average delivery time | `SimulationReport.from_engine` | Report tests | Per-robot-type averages | PASS | `null` when no delivery exists |
| R41 | Automated testing | `tests/` | 314 tests | Final run `OK` | PASS | None observed |
| R42 | Boundary/error testing | Tests across loaders/domain | Phase15C and existing suites | Invalid types, bounds, malformed JSON | PASS | Some defensive branches remain uncovered |
| R43 | Branch coverage evidence | Coverage.py reports | Final coverage command | 95% statements, 88% branches, 93% combined | PASS | Coverage is not proof of correctness |
| R44 | Same-seed reproducibility | Central RNG and ordering | Separate-process hashes | Identical SHA-256 | PASS | None observed |
| R45 | Different-seed comparison | Seeded fault scenarios | Seed 99 comparison | Different faults/outcomes/hash | PASS | Finite samples only |
| R46 | Planner performance evaluation | Existing benchmark | Route benchmark | Recursive/iterative timings and recursion test | PASS | Small benchmark sample |
| R47 | Recursion-limit experiment | `route_planner_benchmark.py` | Benchmark output | Recursive error, iterative completion, limit restored | PASS | Not formal complexity proof |
| R48 | Personalised extension evaluation | EcoRobot and tie-break tests | Phase14/15D evidence | 50% modelled movement-energy reduction | PASS | Not real-world energy savings |
| R49 | README instructions | `README.md` | Executed README CLI command | Log and summary files created | PASS | Historical text corrected in this phase |
| R50 | Sample scenarios | `scenarios/*.json` | Scenario loader and regression tests | Samples execute/load | PASS | Some stress inputs are generated |
| R51 | Sample execution logs | `logs/`, Phase13/15 evidence | Logger/CLI tests | JSONL logs and hashes retained | PASS | Generated files are local evidence |
| R52 | Design decision log | `docs/design_decision_log.md` | Document review | Decisions through Phase15F | PASS | Not an assignment brief substitute |
| R53 | UML consistency | `diagram/*.drawio` | Manual source comparison | Correction checklist created | PARTIAL | Diagrams intentionally not updated |
| R54 | Git history | Repository history | Not run in Phase15E/15F | Earlier project state reported four commits | NOT VERIFIED | Git commands were prohibited this phase |
| R55 | Charged robot leaves a needed dock | `MovementCoordinator.depart_charging_dock`, `SimulationEngine` | `test_phase15f_charging_departure.py` | Corrected contention run delivered 2/2 orders | PASS | One deterministic adjacent step |

Overall readiness is strong for software validation, with the explicit
limitations and unverified brief/Git items above.
