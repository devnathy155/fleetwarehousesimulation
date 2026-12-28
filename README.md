# LogiTech Warehouse Fleet Simulation Engine

Foundation project for the Object-Oriented Programming for Software Development
module (2219) at University College Birmingham. The planned system will model
warehouse robots, orders, movement and reporting using Python's standard
library.

## Requirements

- Python 3.11 or later
- Git
- Optional testing tools such as `pytest` and coverage tooling in later phases

## Project structure

```text
warehouse_sim/       Python package and future domain modules
  robots/            Robot types
  routing/           Route-planning strategies
scenarios/           Scenario input files
tests/               Automated tests
logs/                Generated simulation logs
docs/                Design documentation
diagram/             Existing UML diagrams
```

Phase 3A includes the dictionary-backed `Grid` container, validated coordinate
lookup, deterministic four-directional neighbour discovery and focused
boundary/error tests. Phase 3B includes the `ChargingDock` reservation model.
Phase 3C includes the `Warehouse` environment aggregate and Grid/dock
consistency validation. Phase 4 includes the abstract `Robot` contract. Phase
5 includes `PickerRobot`, `ForkliftRobot` and `DroneScanner`. Phase 6 includes
recursive and iterative route planners. Phase 7 includes Order and
OrderManager. Phase 8 now includes centralised MovementCoordinator
authorisation, layer-specific occupancy, reservations, collision prevention
and alternative-route integration. Phase 9 adds configurable battery
consumption, low-battery order recovery, energy-aware dock selection and
tick-based charging.
Phase 10 adds explicit fault reporting/recovery, protected fault state,
wait-for deadlock detection and deterministic non-teleporting deadlock
resolution.
Phase 11 adds validated JSON scenario loading and deterministic construction of
the existing warehouse, robots, orders and coordination objects. Phase 12 has
implemented the bounded SimulationEngine, one-step robot tasks, deterministic
drone scanning and command-line scenario execution. Phase 13 adds deterministic
JSON-lines event logging, reconciled reports, seed overrides and sample-scenario
validation.

## Environment setup

From the project root on Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

The Phase 1 foundation has no runtime dependencies outside the Python standard
library. Testing dependencies will be added only when tests are introduced.

## Run a simulation

```powershell
python -m warehouse_sim --scenario scenarios/basic_warehouse.json --seed 42
```

To save the deterministic event log and summary:

```powershell
python -m warehouse_sim --scenario scenarios/basic_warehouse.json `
  --seed 42 --log logs/readme_basic.jsonl --summary logs/readme_basic.json
```

The command-line entry point requires `--scenario`; the old foundation-check
example is no longer valid after Phase 12 introduced scenario execution.

## Planned simulation features

- Warehouse grid and cell types
- Picker, forklift and drone robot types
- Order management and charging docks
- Movement coordination and route-planning strategies
- Scenario loading, logging and simulation reports

`VariantRobot` is present in the UML design but is intentionally deferred until
the first three robot types are working. Movement, order assignment, battery
management, collision detection, route planning and a graphical interface are
not implemented in Phase 1.

## Development status

Phase 1 is complete: environment verification, project scaffolding, initial
documentation and local Git setup. Phase 2 is complete for the requested
enumerations and immutable `GridCell` model. Phase 3A is complete for the
`Grid` container, including validation, lookup, neighbour discovery and tests.
Phase 3B is complete for charging-dock location validation, reservation
ownership, release rules and tests. Phase 3C is complete for Warehouse/Grid/
ChargingDock composition, access methods, deterministic dock ordering and
integration tests. Phase 4 is complete for the abstract Robot base class,
common state validation, protected attributes, read-only accessors and
abstract robot behaviour contracts. Phase 5 is complete for the three core
concrete robot classes, their movement/load restrictions and polymorphism
tests. Phase 6 is complete for the shared RoutePlanner contract, deterministic
recursive/iterative DFS implementations, integration tests and comparative
benchmarking. Later phases integrate these planners into the working
simulation.
Phase 7 is complete for simulation-tick order lifecycle management, deterministic
queueing, robot ownership, BFS closest-suitable-robot selection and requeueing.
Phase 8 is complete for sequential movement reservation, controlled position
updates, ground/air occupancy separation, head-on conflict rejection and
deterministic alternative-route steps. Phase 9 is complete for validated
battery configuration, movement energy accounting, low-battery order recovery,
energy-aware charging-dock selection, controlled travel and tick-based
charging. The SimulationEngine is now implemented and validated through
Phase 15E.
Phase 10 is complete for explicit fault handling, order recovery during faults,
reservation cleanup, deterministic wait-for cycle detection and physical
deadlock recovery. Phase 10B hardened yielding, alternative progress and
unresolvable-cycle reporting. Phase 11 is complete for scenario loading.
Phase 12 is complete for bounded tick orchestration and sample validation.
Phase 13 is complete for deterministic event logging, reporting, CLI output and
end-to-end validation. Phase 14 implements the student-selected EcoRobot,
personalised battery tie-breaking and explicit scheduled recovery events.
Phase 15A adds retained task routes and controlled route invalidation to prevent
repeated DFS replanning from causing oscillation.
Phase 15B adds optional seeded stochastic fault generation, deterministic
recovery scheduling and separate scheduled/random fault reporting.
Phase 15C adds boundary-focused loader and CLI tests, expands regression
coverage, and records reproducible coverage evidence without adding runtime
features.
Phase 15D evaluates controlled stress workloads, scalability, charging
contention, seeded fault tolerance, deadlock outcomes, planner performance and
extended EcoRobot energy consumption. It adds evaluation scripts and evidence,
not production features.
Phase 15E completes final requirements traceability, statistics reconciliation,
README validation, invariant review and UML correction preparation. It does not
modify the UML diagrams.

## Testing

Run the standard-library test suite with:

```powershell
python -m unittest discover -s tests -v
```

The current test suite contains 306 passing tests covering enumeration
membership, immutable `GridCell` behaviour, Grid construction and validation,
coordinate lookup, boundary cases, corner/edge/interior neighbours,
deterministic ordering, collection protection and ChargingDock reservation
ownership, plus Warehouse integration and consistency validation, abstract
Robot contracts, concrete robot restrictions, polymorphism, route planning,
unreachable destinations, exclusions and planner comparisons, Order lifecycle
transitions, OrderManager queueing, ownership, robot suitability and
reassignment, movement registration, reservations, occupancy, collision
rejection, head-on conflicts, alternative-route handling, battery management,
low-battery order recovery and charging integration.
It also covers fault reporting, fault recovery, order preservation during
faults, protected wait-for state, physical yielding, alternative progress,
unresolvable cycles, deadlock detection and deterministic deadlock resolution.
It also covers SimulationEngine ticks, future order arrivals, picker and
forklift delivery, drone scanning, charging/fault integration, termination
reasons, deterministic repeated execution and CLI validation. It also covers
EcoRobot inheritance, movement restrictions, fractional battery consumption,
strict threshold boundaries, personalised tie-breaking, mixed-fleet loading,
scheduled recovery and energy comparison.
It also covers route persistence, route-step consumption, destination changes,
fault invalidation and the route-oscillation regression scenario.
It also covers seeded random-fault validation, same-seed fault sequences,
different-seed comparisons, random recovery, probability boundaries and
scheduled/random fault distinction. Phase 15C adds malformed-file handling,
optional collection shapes, nested validation boundaries, duplicate event
checks, robot/cell consistency and direct CLI success/error paths.

Phase 15D evidence is generated with standard-library benchmark scripts:

```powershell
python benchmarks\simulation_stress_benchmark.py --mode experiments
python benchmarks\phase15d_additional_experiments.py
python benchmarks\route_planner_benchmark.py
```

The actual stress results, generated scenario inputs, determinism hashes,
charging/deadlock outcomes and energy comparison are stored in
`evidence/phase15d/`.

Branch coverage is measured with `coverage.py`:

```powershell
python -m coverage erase
python -m coverage run --branch -m unittest discover -s tests -v
python -m coverage report -m
```

Latest measured results:

- `warehouse_sim/grid.py`: 100% coverage
- `warehouse_sim/charging_dock.py`: 100% coverage
- `warehouse_sim/robots/base_robot.py`: 93% coverage after fractional battery
  and strict threshold support
- `warehouse_sim/robots/picker_robot.py`: 100% coverage
- `warehouse_sim/robots/forklift_robot.py`: 100% coverage
- `warehouse_sim/robots/drone_scanner.py`: 97% coverage with deterministic scan
  tests
- `warehouse_sim/routing/route_planner.py`: 100% coverage
- `warehouse_sim/routing/recursive_planner.py`: 100% coverage
- `warehouse_sim/routing/iterative_planner.py`: 100% coverage
- `warehouse_sim/order.py`: 100% coverage
- `warehouse_sim/order_manager.py`: 94% coverage
- `warehouse_sim/movement_coordinator.py`: 86% coverage after Phase 10 fault
  and deadlock branches were added; route persistence is included; the earlier
  Phase 8-only figure was 97%
- `warehouse_sim/scenario_loader.py`: 96% coverage with validation, recovery,
  random-fault configuration and Phase 15C boundary tests
- `warehouse_sim/simulation.py`: 91% coverage with tick, event, recovery and
  stochastic-fault scenario tests
- `warehouse_sim/simulation_logger.py`: 87% coverage with UTF-8 and stable
  JSON-lines tests
- `warehouse_sim/simulation_report.py`: 91% coverage with delivered and
  undelivered report tests
- `warehouse_sim/robots/eco_robot.py`: 93% coverage with capability and
  movement integration tests
- Fully covered production modules (`enums.py`, `grid.py`, `charging_dock.py`,
  `warehouse.py`, `robots/picker_robot.py`,
  `robots/forklift_robot.py`, `robots/drone_scanner.py`,
  `routing/route_planner.py`, `routing/recursive_planner.py`,
  `routing/iterative_planner.py`, `order.py`): 100% coverage each
- `warehouse_sim/order_manager.py`: 94% coverage; remaining uncovered paths
  are defensive internal-consistency branches.
- `warehouse_sim/__main__.py`: 87% coverage for directly exercised CLI success
  and error paths; the module guard remains process-entry code
- Source-wide project total: 93%, including defensive branches and the
  subprocess-invoked command-line entry point.

The source-wide total includes direct in-process CLI tests and still includes
defensive branches in the coordinator, simulation and logger. Subprocess CLI
tests remain regression evidence but do not contribute to the in-process
coverage run.

Coverage.py JSON distinguishes the final results as 95% statement coverage,
88% branch-transition coverage and 93% combined branch-aware coverage. These
figures are not interchangeable.

## Phase 13 operation

Run a scenario and optionally write deterministic event and summary files:

```powershell
python -m warehouse_sim --scenario scenarios/basic_warehouse.json `
  --seed 42 --log logs/basic.jsonl --summary logs/basic.json
```

Events are UTF-8 JSON Lines with explicit non-negative ticks, stable detail-key
ordering and controlled event names such as `order_assigned`,
`movement_completed`, `fault_detected`, `deadlock_resolved` and
`simulation_terminated`. Reports contain the effective seed, termination
reason, reconciled order counts, fault/deadlock/charging/scan counts, final
robot state and per-robot-type delivery averages. An average is `null` when no
order of that type was delivered.

Actual nine-scenario results and log SHA-256 evidence are recorded in
`docs/phase13_scenario_validation.md` and
`docs/phase13_determinism_results.md`.

Phase 14 preparation findings, including the explicit-recovery scenario, seed
analysis and missing personalised parameters, are recorded in
`docs/phase14_preparation.md`.

Phase 15B seeded-fault evidence is recorded in
`docs/phase15b_seeded_fault_simulation.md`.

Phase 15E compliance, system-testing, final-validation and known-limitation
documents are recorded in `docs/phase15e_*.md`. The original assignment brief
was not available in `docs/`, so the traceability document marks that limitation
explicitly.

## Phase 2 design notes

The supplied UML class diagram shows `GridCell` attributes `x`, `y`,
`cell_route: Cell` and `cell_type: CellType`; the Phase 2 requirement specifies
only `x`, `y` and `cell_type`. The implementation follows the Phase 2
requirement and does not introduce the unconfirmed `cell_route` attribute.
The UML also contains several spelling and naming inconsistencies elsewhere;
the diagrams remain unchanged for review.

`GridCell.is_walkable()` describes static cell availability only. Shelf and
blocked cells are unavailable; floor, charging-dock and narrow-aisle cells are
generally enterable. Robot-specific restrictions and temporary occupancy are
not stored in a cell and will be handled by later movement logic.

`Grid` stores cells by `(x, y)` coordinate and protects the internal mapping
with `MappingProxyType`. Neighbour discovery uses the fixed order left, right,
up, down and excludes diagonals. It performs geometric discovery only; robot
movement permissions and reservations remain outside `Grid`.

`ChargingDock` stores an immutable charging-dock `GridCell` and one protected
reservation owner. `reserve()` rejects both competing and repeated
reservations. `release()` succeeds only for the current owner and rejects
unreserved or non-owner releases. Robot identifiers must be non-empty strings;
no additional identifier format is imposed. Battery charging is coordinated by
MovementCoordinator; navigation and fault recovery remain separate concerns.

`Warehouse` requires a `Grid` and a non-empty list of `ChargingDock` objects.
The list must match every charging-dock cell in the Grid exactly, with each
dock referencing the same `GridCell` instance held by the Grid. Docks are
stored and returned as a coordinate-sorted tuple. Warehouse access methods
delegate geometric cell access to `Grid` and filter dock availability without
performing routing.

`Robot` is an abstract base class using `ABC` and `@abstractmethod`. It stores
the shared robot identifier, immutable current `GridCell`, battery percentage,
`RobotStatus`, movement-layer name and optional forward-referenced `Order`.
Constructor validation accepts battery values from 0 to 100 inclusive and
rejects invalid identifiers, positions, states and movement layers. The
`MAX_BATTERY_LEVEL` documents the percentage invariant, while validated
threshold, movement-cost and charging-rate configuration controls Phase 9
battery behaviour.
Concrete robot types must implement `perform_task()`, `can_enter()`,
`can_carry()` and `get_type()`. Battery charging is exposed through controlled
MovementCoordinator operations; fault recovery and the complete simulation
remain out of scope.

`PickerRobot` is a ground robot that accepts small loads and may enter all
generally walkable ground cells, including narrow aisles. `ForkliftRobot` is a
ground robot that accepts both existing load categories but rejects narrow
aisles. `DroneScanner` uses the separate `air` movement layer, accepts a
positive caller-supplied `scan_range`, rejects package carrying and may access
airspace above every non-blocked cell. These rules are local to the robot
classes; `Grid` remains geometric and robot-agnostic.

The UML uses numeric `max_load` attributes, but the domain model defines only
`LoadSize.SMALL` and `LoadSize.LARGE`, not numeric capacities. The
implementation therefore exposes the largest supported `LoadSize` category
instead of inventing numbers. Similarly, `scan_range` has no UML default, so
it is required and validated as a positive integer. Task execution and drone
scanning raise explicit `NotImplementedError` contracts until their later
simulation dependencies exist.

`Order` stores an immutable pickup and delivery reference, load category,
protected ownership and simulation ticks. Its lifecycle is
`PENDING -> ASSIGNED -> IN_PROGRESS -> DELIVERED`. Assigned or in-progress
orders may be requeued to `PENDING`; delivered orders cannot be completed or
requeued again. Order identifiers and robot ownership are validated, and all
timing uses integer simulation ticks rather than wall-clock timestamps.

`OrderManager` owns a FIFO pending queue, registered-order mapping and
completed-order collection. It assigns only idle robots whose polymorphic
`can_carry()` accepts the order. Suitable robots are ranked by a separate
breadth-first traversable distance from robot position to pickup, not by the
existing DFS planner route length. Equal distances use stable robot
registration order. Assignment, completion and requeue operations use
controlled Robot methods so the order owner and robot's current order remain
consistent. Collection accessors return tuples and do not expose mutable
internal collections.

`MovementCoordinator` owns mutable occupancy and reservation state outside
immutable `GridCell` objects. Occupancy keys contain both movement layer and
coordinate, so ground and air robots may share a coordinate without sharing a
collision space. `reserve_move()` accepts only an adjacent target and
`execute_move()` consumes the caller's reservation. `request_move()` may accept
a farther route goal, but executes only the next adjacent step, preserving
per-step collision authorisation. Reservations remain until execution or
explicit release; refused requests do not change robot position or `Order`
state. Same-layer occupied targets, competing reservations and head-on swaps
are rejected and recorded through the conflict accessor. Alternative routing
uses `IterativePlanner` with same-layer occupied/reserved coordinates excluded,
then rechecks the proposed next step through the same authorisation path. The
coordinator is sequential and does not implement complete fault recovery,
global deadlock prevention or task assignment.

Phase 9 adds battery behaviour without exposing a public battery setter. Robot
instances use validated configuration defaults of a 20% inclusive low-battery
threshold, one percentage point per successful movement and 25 percentage
points per charging tick. These values are constructor-configurable because
the supplied UML names a threshold but does not prescribe numerical values.
Movement energy is deducted only after reservation and execution succeed, and
movement is refused when the remaining battery cannot pay the configured cost.
`handle_low_battery()` requeues an assigned or in-progress order through
`OrderManager`, preserving the original Order object and its creation tick.
No physical package state exists in the current model, so an interrupted
delivery retains its pickup/delivery references and is returned to `PENDING`;
the implementation does not assume that a collected package teleports back to
pickup.

Charging-dock selection uses deterministic BFS traversable distance, excludes
same-layer occupied/reserved cells, checks robot-specific `can_enter()` rules
and rejects routes whose shortest distance exceeds remaining energy. A dock is
reserved before travel begins. Each travel operation authorises at most one
MovementCoordinator step, and a finite safety bound prevents an infinite loop
in one call. Charging starts only at the owned dock, increases battery once per
tick up to 100, releases the dock exactly once and returns the robot to `IDLE`.
Ground and air robots may use the same physical dock through their separate
movement layers, subject to the existing robot capability rules.

Phase 10 fault handling is explicit and non-destructive. `report_fault()`
requires a non-empty reason, requeues an assigned or in-progress order through
`OrderManager` when supplied, cancels the robot's temporary movement and dock
reservations, records the reason and changes the robot to `FAULTED`. The robot
keeps its current physical position and occupancy, so fault handling never
teleports a robot or silently restores its battery. `recover_from_fault()` is a
separate explicit operation; it clears the recorded reason and returns a
healthy robot to `IDLE`, or a low-battery robot to `WAITING` for a later
charging request.

Refused same-layer movement records a deterministic wait-for edge when another
registered robot blocks the target. `detect_deadlock()` identifies cycles in
that graph. `resolve_deadlock()` selects the lexicographically greatest robot
in the cycle, releases only its temporary reservations and clears the affected
wait edges. It does not move robots, alter battery, force a route or discard an
order; a later simulation tick must retry movement. This is deadlock
resolution, not complete fault recovery or global scheduling.

`RoutePlanner` is an abstract interface with the shared signature
`find_route(start, destination, warehouse, robot, excluded=None)`. Returned
routes include both endpoints. Invalid types and out-of-bounds coordinates
raise exceptions; a blocked, excluded or otherwise unreachable route returns
`None`. Both planners use deterministic four-directional depth-first search
and respect each robot's `can_enter()` policy. `RecursivePlanner` uses actual
recursive calls and can reach Python's recursion limit. `IterativePlanner`
uses explicit stack frames and avoids that call-stack limitation. Neither
planner performs movement reservations, collision avoidance, path execution or
shortest-path optimisation.

## JSON scenario format

`ScenarioLoader` accepts a root object with required `name`, `warehouse`,
`robots` and `orders` fields. `warehouse` requires positive `width` and
`height` plus a complete `cells` list. Each cell has integer `x`, `y` and a
`type` from the existing `CellType` enum; optional `charging_docks` must match
all cells whose type is `charging_dock`. Coordinates are zero-based arrays such
as `[1, 2]`.

Each robot requires `id`, `type`, `position` and integer `battery`. Supported
types are `picker`, `forklift` and `drone`; drones additionally require a
positive `scan_range`. The optional `battery_config` object defaults to the
validated Robot defaults: threshold 20, movement cost 1 and charging rate 25.
Each order requires `id`, `pickup`, `delivery` and `load_size`; `created_tick`
defaults to zero. `simulation.random_seed` is optional and non-negative, while
`simulation.max_ticks` defaults to 100 and must be positive. Optional `faults`
contains `{robot_id, tick, reason}` records for future tick execution; loading
does not execute them.

The loader rejects malformed JSON, unknown enum values, duplicate identifiers
or coordinates, missing cells, invalid ranges, same-layer initial occupancy,
and inconsistent dock definitions. It validates the complete mapping before
constructing `Grid`, `Warehouse`, robots, `OrderManager` and
`MovementCoordinator`. Returned collections are tuples in input order and
GridCell references are canonical warehouse-owned objects. Loading prepares
initial state only; it does not run simulation ticks, assign orders or execute
faults.

The measured comparison is recorded in
`docs/phase6_benchmark_results.md`. On Python 3.11.9/Windows, recursive DFS
completed a 25×25 open layout but raised `RecursionError` on 50×50 at the
default recursion limit of 1,000; iterative DFS completed both. The benchmark
recommends `IterativePlanner` for later simulation integration.

## UML consistency notes

The UML class diagram should be corrected manually in a later design revision:

- `Gird cell` should be `GridCell`.
- Grid operation signatures should show their arguments and return types.
- The existing `GridCell` UML includes an unconfirmed `cell_route: Cell`
  attribute; the implementation intentionally contains only `x`, `y` and
  `cell_type`, as agreed for Phase 2 and Phase 3A.
- The UML does not define a standalone `ChargingDock` class or its operations;
  it only references charging docks from `Warehouse`. The Phase 3B Python API
  is documented in the source and decision log pending manual UML revision.
- The UML `Warehouse` entry uses `docks: List(charging Dock)` and omits the
  validated constructor contract, read-only accessors and available-dock
  operation. These should be added manually during UML revision.
- The UML `Robot` entry includes `Battery_THRESHOLD` without defining its
  value and lists `assign_order()`, `move_to()`, `on_low_battery()` and
  `on_fault()`; these workflows are intentionally deferred. The implemented
  abstract contract should be documented with typed parameters and return
  values for `perform_task()`, `can_enter()`, `can_carry()` and `get_type()`.
- The UML `PickerRobot`, `ForkliftRobot` and `DroneScanner` entries have
  inconsistent method capitalisation and omit typed parameters. Their
  `max_load` fields are numeric in UML, while the implementation uses the
  existing `LoadSize` enum because no numeric capacities are defined. The UML
  should also document `movement_layer`, `scan_range` validation and the
  forklift's narrow-aisle restriction.
- The UML `RoutePlanner` and planner subclasses show untyped `find_route()`
  operations returning `List`. They should be manually corrected to show the
  shared start/destination/warehouse/robot/exclusion contract and
  `list[GridCell] | None` result. The sequence diagram's `find_route()` and
  `alternative_route` messages are also untyped and do not show explicit
  unreachable handling.
- The UML `Order` class omits the required delivery location, assigned robot
  ownership and simulation timing fields, and labels `Status` inconsistently.
  Its `assign()`, `complete()` and `reset()` operations should show typed
  parameters and lifecycle transitions. The UML `OrderManager` lists only
  basic queue operations and does not show the registered-order mapping,
  suitable-robot selection, BFS distance metric, requeue operation or
  controlled collection accessors. These corrections require manual UML
  revision.
- The UML should add a typed `MovementCoordinator` class with warehouse and
  registered-robot ownership, layer-specific occupancy, reservation ownership,
  and `register_robot()`, `reserve_move()`, `execute_move()`,
  `request_move()` and `release_reservation()` operations. Its sequence diagram
  should show refused same-layer movement, alternative-route lookup and
  re-authorised one-step execution. These are manual corrections; the UML
  files remain unchanged.
- The UML `Robot` entry should replace the undefined `Battery_THRESHOLD` with
  the implemented configurable threshold, movement-energy and charging-rate
  properties, plus controlled low-battery and charging operations. The state
  machine should show `SEEKING_CHARGE -> CHARGING -> IDLE`, dock reservation
  ownership and release on completion. The sequence diagram should show order
  requeueing before travel, per-step movement authorisation, energy-aware dock
  selection, charging ticks and reassignment eligibility. These are manual
  corrections only.
- The UML should add `ScenarioLoader`, `Scenario`, and `FaultConfiguration`
  with typed load/validation operations and show construction relationships to
  `Grid`, `Warehouse`, `Robot`, `OrderManager` and `MovementCoordinator`. The
  sequence diagram should distinguish JSON validation from domain-object
  construction and show that loading does not execute simulation ticks. These
  are manual corrections only.
- The UML should add a typed `SimulationEngine` and `SimulationStatistics`
  relationship showing `step()`, `run()`, tick state, termination reason,
  scheduled arrivals/faults, task execution, charging and deadlock statistics.
  The sequence diagram should show the documented per-tick order and the CLI
  should be represented as an entry point to ScenarioLoader and SimulationEngine.
  These are manual corrections only.

The diagram files were preserved unchanged during Phase 3A.

## Design evidence

The existing UML diagrams are kept in `diagram/`. Confirmed Phase 2, Phase 3A,
Phase 3B, Phase 3C, Phase 4, Phase 5, Phase 6, Phase 7, Phase 8, Phase 9, Phase 10, Phase 11 and Phase 12 decisions are recorded in
`docs/design_decision_log.md`.

## AI assistance acknowledgement

AI assistance was used for Phase 1 environment checks, project scaffolding and
documentation wording. Any acknowledgement or disclosure should be adapted to
the University's current permitted AI-use policy and the student's own
submission requirements.

### Phase 15F charging-dock correction

Phase 15F corrected the physical occupancy gap after charging: a charged robot
now leaves a needed dock through the central `MovementCoordinator` using one
deterministic legal adjacent move. Occupied, reserved, restricted and faulted
departures are rejected safely, and a successful departure cannot create a
second movement in the same tick. The preserved pre-correction evidence is in
`evidence/phase15f/charging_contention_before.json`; the corrected 2/2-order
run is in `evidence/phase15f/charging_contention_after.json`. The final suite
contains 314 passing tests. Production coverage is 95.12% statement, 88.23%
branch and 93.14% combined. Phase 16 has not started.

