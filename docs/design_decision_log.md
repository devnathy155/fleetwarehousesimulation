# Design Decision Log

Use one entry per design decision. Record decisions as they are made; do not
create retrospective evidence.

## Decision ID: [DD-000]

- **Date:** [YYYY-MM-DD]
- **Problem:** [What problem required a decision?]
- **Options considered:**
  - [Option A]
  - [Option B]
- **Selected approach:** [Chosen option]
- **Justification:** [Why this option was selected]
- **Limitations:** [Known trade-offs or constraints]
- **Related classes:** [Class names or `None`]

## Phase 2 confirmed decisions

The following entries record requirements supplied in the Phase 2 development
request. They are distinguished from later AI suggestions and do not claim
that an unavailable assignment brief has been independently verified.

### Decision ID: DD-001

- **Date:** 2026-12-25
- **Problem:** Domain states and categories must be represented consistently.
- **Options considered:** Unrestricted strings; Python `Enum` members.
- **Selected approach:** Use `Enum` members with string values for `CellType`,
  `RobotStatus`, `OrderStatus` and `LoadSize`.
- **Justification:** The supplied Phase 2 requirements and UML identify these
  four controlled vocabularies. Enumerations prevent accidental spelling
  variants, make valid values discoverable and remain straightforward to
  compare or serialize through their string values.
- **Limitations:** New states require an explicit design change. The supplied
  assignment brief was not present in the repository, so the requested member
  sets remain subject to student verification against the official brief.
- **Related classes:** `GridCell`, future `Robot` and `Order` classes.
- **Evidence status:** Student-supplied requirement; implementation assisted by
  AI.

### Decision ID: DD-002

- **Date:** 2026-12-25
- **Problem:** Grid coordinates and static cell types should not change after
  a cell is created.
- **Options considered:** Mutable class; frozen dataclass; named tuple.
- **Selected approach:** Use `@dataclass(frozen=True, slots=True)` for
  `GridCell`.
- **Justification:** A frozen dataclass provides concise type-annotated
  construction, value equality, hashing and runtime protection against normal
  attribute reassignment while remaining readable for coursework.
- **Limitations:** Frozen dataclasses do not make every referenced object
  recursively immutable. This class therefore stores only immutable
  coordinates and an enum member.
- **Related classes:** `GridCell`, future `Grid` and `Warehouse` classes.
- **Evidence status:** Student-supplied requirement; implementation assisted by
  AI.

### Decision ID: DD-003

- **Date:** 2026-12-25
- **Problem:** Temporary robot occupancy and movement reservations should not
  mutate the static map model.
- **Options considered:** Store reservations inside `GridCell`; maintain them
  in a movement coordination service.
- **Selected approach:** Keep reservation and occupancy information outside
  `GridCell`, for later management by `MovementCoordinator`.
- **Justification:** The supplied Phase 2 requirements explicitly separate
  static grid information from transient movement coordination data.
- **Limitations:** Later movement components must define reservation lifetime,
  conflict handling and concurrency rules.
- **Related classes:** `GridCell`, future `MovementCoordinator`.
- **Evidence status:** Student-supplied requirement; implementation assisted by
  AI.

### Decision ID: DD-004

- **Date:** 2026-12-25
- **Problem:** Invalid cells should fail early with clear diagnostics.
- **Options considered:** Rely only on type annotations; validate in
  `GridCell.__post_init__`.
- **Selected approach:** Validate integer coordinates and `CellType` values at
  construction, rejecting booleans as coordinates.
- **Justification:** Runtime validation catches malformed input at the domain
  boundary. Rejecting booleans avoids Python's `bool`-is-an-`int` subtype
  surprise and keeps coordinate semantics clear.
- **Limitations:** Validation does not enforce warehouse bounds because those
  belong to a future `Grid` container and are not a property of an isolated
  cell.
- **Related classes:** `GridCell`, future `Grid`.
- **Evidence status:** AI implementation suggestion based on the supplied
  validation requirement; student confirmation still recommended.

## UML consistency note

The assignment brief was not available in the workspace. The class diagram's
`GridCell` includes an additional `cell_route: Cell` entry, but the Phase 2
requirement explicitly defines only `x`, `y` and `cell_type`. This implementation
does not silently add `cell_route`; the discrepancy requires student/design
confirmation before a later phase changes the model.

## Phase 3A evidence

Phase 3A was implemented and tested using the approved Grid design. The final
validation run executed 52 tests successfully. Branch coverage was measured
with coverage.py: `warehouse_sim/grid.py` reached 100% and the overall project
reached 99%. No Git commands were used during this development step.

### Decision ID: DD-005

- **Date:** 2026-12-25
- **Problem:** The rectangular warehouse grid needs predictable coordinate
  lookup and validation.
- **Options considered:** Nested two-dimensional list; dictionary keyed by
  coordinate tuples.
- **Selected approach:** Store cells in `dict[tuple[int, int], GridCell]`.
- **Justification:** Tuple-keyed lookup is direct, makes duplicate coordinates
  explicit, supports clear missing-coordinate validation and is convenient for
  later route planning. The constructor validates that the rectangle is
  complete.
- **Limitations:** A dictionary has more overhead than a nested list and does
  not itself impose iteration order for neighbour discovery. Ordering is
  therefore defined explicitly by `get_neighbors()`.
- **Related classes:** `Grid`, `GridCell`.
- **Evidence status:** Approved Phase 3A design and verified by the 52-test
  suite.

### Decision ID: DD-006

- **Date:** 2026-12-25
- **Problem:** Neighbour discovery must be deterministic without embedding
  robot-specific movement policy.
- **Options considered:** Four-directional adjacency; diagonal adjacency;
  unordered collection traversal.
- **Selected approach:** Return geometric neighbours in left, right, up, down
  order, with `up` represented by `y - 1` and `down` by `y + 1`.
- **Justification:** The fixed order is deterministic and easy to test. It
  excludes diagonals and leaves robot permissions to later movement logic.
- **Limitations:** The method does not perform pathfinding, collision checks,
  reservations or robot capability checks.
- **Related classes:** `Grid`, future `MovementCoordinator` and route planners.
- **Evidence status:** Approved Phase 3A design and verified by corner, edge,
  interior and single-cell tests.

### Decision ID: DD-007

- **Date:** 2026-12-25
- **Problem:** Callers must not accidentally mutate the Grid's internal cell
  collection.
- **Options considered:** Expose a normal dictionary; return copies; use a
  read-only mapping proxy.
- **Selected approach:** Wrap the internal dictionary with
  `MappingProxyType`.
- **Justification:** The standard-library mapping proxy prevents direct item
  assignment while retaining efficient internal coordinate lookup. Individual
  `GridCell` values are already frozen dataclass instances.
- **Limitations:** `_cells` remains an implementation detail and should not be
  accessed by external callers. A future public read-only view can be added if
  required by the final UML.
- **Related classes:** `Grid`, `GridCell`.
- **Evidence status:** Approved Phase 3A design and verified by the
  encapsulation test.

### Decision ID: DD-008

- **Date:** 2026-12-25
- **Problem:** Invalid dimensions and coordinates must fail clearly at the
  Grid boundary.
- **Options considered:** Rely on annotations; use one generic exception;
  distinguish type and value errors.
- **Selected approach:** Raise `TypeError` for non-integer/boolean dimensions,
  coordinates and cell inputs; raise `ValueError` for non-positive dimensions,
  out-of-bounds coordinates, duplicates and missing cells.
- **Justification:** The distinction communicates whether the input has the
  wrong kind or an invalid value and is covered by focused tests.
- **Limitations:** The constructor currently accepts a list specifically,
  matching its declared `list[GridCell]` contract; broader iterable support
  would be a future API decision.
- **Related classes:** `Grid`, `GridCell`.
- **Evidence status:** Verified by constructor and lookup error tests.

## Remaining UML corrections

The UML files were intentionally not edited. Before the final submission, the
class diagram should be manually updated to replace `Gird cell`, show typed
Grid method signatures, and resolve whether the unconfirmed `cell_route: Cell`
attribute belongs in `GridCell`. The current Python implementation follows the
approved Phase 3A contract and does not include that attribute.

## Phase 3B evidence

Phase 3B was implemented and tested using the standard library. The final
validation run executed 68 tests successfully. Branch coverage was measured
with coverage.py: `warehouse_sim/charging_dock.py` reached 100%,
`warehouse_sim/grid.py` remained at 100%, and overall project coverage was
99%. No Git commands were used during this development step.

### Decision ID: DD-009

- **Date:** 2026-12-25
- **Problem:** A charging location needs reservation ownership without mixing
  dock state with general movement reservations.
- **Options considered:** Store reservation state in `GridCell`; use a
  separate `ChargingDock` object; defer reservation state to a future
  coordinator.
- **Selected approach:** Use a separate `ChargingDock` object containing an
  immutable charging-dock `GridCell` and one protected robot identifier.
- **Justification:** `GridCell` represents static location data, while dock
  reservation is mutable domain state. Keeping them separate preserves the
  immutability boundary and avoids coupling charging-dock ownership to general
  movement reservations.
- **Limitations:** The class does not perform battery charging, navigation,
  concurrency control or fault recovery.
- **Related classes:** `ChargingDock`, `GridCell`, future `Robot` and
  `MovementCoordinator`.
- **Evidence status:** Implemented and verified by 16 focused ChargingDock
  tests.

### Decision ID: DD-010

- **Date:** 2026-12-25
- **Problem:** Reservation conflicts and invalid release requests require
  predictable behaviour.
- **Options considered:** Return a status flag; silently make repeated owner
  reservations idempotent; raise clear exceptions for invalid state changes.
- **Selected approach:** `reserve()` raises `ValueError` when the dock is
  already reserved, including repeated reservation by the same robot.
  `release()` raises `ValueError` when the dock is unreserved or the caller is
  not the owner.
- **Justification:** Strict state transitions expose caller errors immediately
  and prevent accidental ownership changes. The behaviour is explicit in the
  docstrings and tests.
- **Limitations:** A future movement coordinator may need a different
  non-exceptional coordination protocol for contention handling.
- **Related classes:** `ChargingDock`, future `MovementCoordinator`.
- **Evidence status:** Implemented and verified by conflict, repeated-reserve,
  owner-release and non-owner-release tests.

### Decision ID: DD-011

- **Date:** 2026-12-25
- **Problem:** Robot identifiers must be validated without inventing a format
  not specified by the design.
- **Options considered:** Accept any object; require non-empty strings; impose
  a regular-expression format.
- **Selected approach:** Require a string containing at least one non-whitespace
  character and preserve the supplied identifier.
- **Justification:** This provides a meaningful minimum contract while avoiding
  an unapproved naming scheme.
- **Limitations:** Uniqueness and identifier format remain responsibilities of
  the future robot/fleet model.
- **Related classes:** `ChargingDock`, future `Robot`.
- **Evidence status:** Implemented and verified by invalid type and empty
  identifier tests.

### Decision ID: DD-012

- **Date:** 2026-12-25
- **Problem:** The dock's mutable reservation must be protected from direct
  public assignment while remaining inspectable.
- **Options considered:** Public mutable attribute; read-only property over
  protected state; immutable dock object.
- **Selected approach:** Store `_reserved_by` internally and expose a read-only
  `reserved_by` property. Use `__slots__` to keep the object surface small.
- **Justification:** The property allows observation without providing a public
  setter. All state changes go through `reserve()` and `release()`.
- **Limitations:** Python's single underscore is a convention rather than a
  security boundary; later components must treat the protected attribute as an
  implementation detail.
- **Related classes:** `ChargingDock`.
- **Evidence status:** Implemented and verified by protected-state tests.

## Phase 3B UML correction

The existing class diagram has no standalone `ChargingDock` class. It refers
to charging docks in `Warehouse` using the inconsistent text `charging Dock`.
The diagram should be manually updated to add `ChargingDock`, its immutable
`GridCell` location, reservation ownership, availability, reserve/release
operations and the relationship from `Warehouse`. The UML file was preserved
unchanged during Phase 3B.

## Phase 3C evidence

Phase 3C was implemented and tested using the standard library. The final
validation run executed 87 tests successfully. With coverage.py and
`--source=warehouse_sim`, `warehouse.py`, `grid.py`, `charging_dock.py` and
`enums.py` each reached 100% branch coverage. The source-wide total was 98%
because `__main__.py` was not exercised by the unit-test suite and later
placeholder modules remain unfinished. No Git commands were used during this
development step.

### Decision ID: DD-013

- **Date:** 2026-12-25
- **Problem:** The physical warehouse environment must keep its Grid and
  charging-dock collection consistent.
- **Options considered:** Let Warehouse construct docks implicitly; accept any
  dock list and tolerate inconsistencies; require supplied ChargingDock objects
  to match charging-dock GridCells exactly.
- **Selected approach:** Construct `Warehouse(grid, docks)` from a Grid and a
  non-empty list of ChargingDock objects. Require one dock for every
  `CellType.CHARGING_DOCK` cell and require each dock to reference the exact
  GridCell instance owned by the Grid.
- **Justification:** The Grid remains the source of static cell identity while
  ChargingDock owns reservation state. Exact matching prevents duplicate,
  missing, out-of-bounds and detached dock definitions.
- **Limitations:** Warehouse does not create charging docks automatically and
  does not perform navigation or reachability analysis.
- **Related classes:** `Warehouse`, `Grid`, `GridCell`, `ChargingDock`.
- **Evidence status:** Implemented and verified by 17 focused Warehouse tests.

### Decision ID: DD-014

- **Date:** 2026-12-25
- **Problem:** Callers need stable access to docks without mutating Warehouse's
  internal collection.
- **Options considered:** Expose a list; return a copied list; return a sorted
  tuple.
- **Selected approach:** Store docks as a coordinate-sorted tuple and expose
  `docks`, `get_charging_docks()` and `get_available_docks()` as tuple-based
  accessors.
- **Justification:** Tuples prevent collection-level mutation, while sorting
  makes results deterministic independent of input order. Reservation state is
  still managed by each ChargingDock.
- **Limitations:** The tuple does not prevent mutation of the individual
  ChargingDock objects; that state is intentionally controlled through their
  public reservation methods.
- **Related classes:** `Warehouse`, `ChargingDock`.
- **Evidence status:** Implemented and verified by ordering, availability and
  collection-protection tests.

### Decision ID: DD-015

- **Date:** 2026-12-25
- **Problem:** Warehouse responsibilities must remain separate from movement
  and robot behaviour.
- **Options considered:** Add nearest-dock routing and movement checks to
  Warehouse; provide environment access only.
- **Selected approach:** Warehouse delegates cell access to Grid, exposes
  charging docks and filters their availability, but performs no routing,
  reachability, battery charging, movement reservation or robot capability
  checks.
- **Justification:** This preserves single responsibility and leaves movement
  decisions to the future MovementCoordinator and robot classes.
- **Limitations:** A later navigation phase must select reachable docks using
  Grid and route-planning services.
- **Related classes:** `Warehouse`, `Grid`, `ChargingDock`, future
  `MovementCoordinator`.
- **Evidence status:** Implemented and verified by integration tests.

## Phase 3C UML corrections

The UML `Warehouse` class currently uses the inconsistent field text
`docks: List(charging Dock)` and does not define the Phase 3C constructor
contract, read-only dock accessors or available-dock filtering operation. The
diagram should be manually updated to show `ChargingDock`, the exact
Grid-to-dock consistency relationship and the controlled Warehouse access
methods. No UML file was modified automatically.

## Phase 4 evidence

Phase 4 was implemented and tested using the standard library. The final
validation run executed 104 tests successfully. With coverage.py and
`--source=warehouse_sim`, `robots/base_robot.py`, `warehouse.py`, `grid.py`,
`charging_dock.py` and `enums.py` each reached 100% branch coverage. The
source-wide total was 98%; the only uncovered production statements were the
unexecuted command-line entry point in `__main__.py`. No Git commands or UML
files were modified during this development step.

### Decision ID: DD-016

- **Date:** 2026-12-25
- **Problem:** All robot variants need shared state and a common behavioural
  contract without making the base class directly instantiable.
- **Options considered:** A concrete utility class; duplicated state in each
  robot type; an abstract base class using `ABC` and abstract methods.
- **Selected approach:** Implement `Robot(ABC)` with protected common state,
  read-only properties and abstract `perform_task()`, `can_enter(cell)`,
  `can_carry(load_size)` and `get_type()` methods.
- **Justification:** The abstract contract supports polymorphism while making
  incomplete concrete robot types fail at instantiation. Shared validation is
  implemented once and subclasses retain responsibility for robot-specific
  behaviour.
- **Limitations:** No concrete robot type is implemented in Phase 4, and the
  abstract methods do not perform simulation work themselves.
- **Related classes:** `Robot`, future `PickerRobot`, `ForkliftRobot` and
  `DroneScanner`.
- **Evidence status:** Implemented and verified by the 104-test suite,
  including abstract-instantiation and incomplete-subclass tests.

### Decision ID: DD-017

- **Date:** 2026-12-25
- **Problem:** The Robot base class needs a clear battery invariant while the
  supplied design does not define a low-battery threshold.
- **Options considered:** Accept arbitrary integers; invent a threshold and
  charging rules; treat battery as a percentage from 0 through 100.
- **Selected approach:** Validate battery as an integer percentage in the
  inclusive range 0–100 and expose `MAX_BATTERY_LEVEL = 100` as a class
  constant.
- **Justification:** The range is explicit, simple to test and does not
  introduce a low-battery policy that belongs to a later simulation phase.
- **Limitations:** Battery mutation, charging, threshold transitions and
  fault handling are intentionally not implemented.
- **Related classes:** `Robot`, future charging and simulation components.
- **Evidence status:** Implemented and verified by boundary, type and invalid
  value tests.

### Decision ID: DD-018

- **Date:** 2026-12-25
- **Problem:** Robot state refers to future `Order` functionality and a
  movement layer, but those components are unfinished.
- **Options considered:** Import `Order` at runtime; duplicate an Order stub;
  use a type-checking-only forward reference and validate movement-layer names
  against an invented enum.
- **Selected approach:** Store an optional forward-referenced `Order` value,
  avoid a runtime circular import and require only a non-empty movement-layer
  string.
- **Justification:** The base class can expose the intended relationship
  without implementing the unfinished Order component or inventing layer names
  not established by the design.
- **Limitations:** `Order` validation and movement-layer semantics must be
  defined when those components are implemented.
- **Related classes:** `Robot`, future `Order` and movement components.
- **Evidence status:** Implemented and verified by optional-order and invalid
  movement-layer tests.

### Decision ID: DD-019

- **Date:** 2026-12-25
- **Problem:** Robot state must be observable without allowing arbitrary public
  mutation.
- **Options considered:** Public mutable fields; protected fields with public
  setters; protected fields with read-only properties.
- **Selected approach:** Store `_robot_id`, `_position`, `_battery`, `_state`,
  `_movement_layer` and `_current_order` in protected slots and expose
  read-only properties.
- **Justification:** This keeps the base object compact, preserves the
  immutable `GridCell` boundary and requires future state transitions to be
  explicit methods rather than accidental assignment.
- **Limitations:** The protected naming convention is not a security boundary;
  later simulation methods will need to define legitimate state transitions.
- **Related classes:** `Robot`, `GridCell`, future simulation components.
- **Evidence status:** Implemented and verified by accessor, slot/protected
  state and representation tests.

## Phase 4 UML corrections

The UML Robot entry should be manually reviewed. `Battery_THRESHOLD` has no
defined value in the current design, so the implementation uses the documented
`MAX_BATTERY_LEVEL = 100` percentage invariant instead of inventing a
low-battery threshold. The diagram lists `assign_order()`, `move_to()`,
`on_low_battery()` and `on_fault()`; those workflows remain deferred and are
not implemented in Phase 4. The diagram should also show typed signatures for
the four implemented abstract contracts and the optional `current_order`
relationship once `Order` is defined. UML files were intentionally preserved.

## Phase 5 evidence

Phase 5 was implemented and tested using the standard library. The final
validation run executed 129 tests successfully. With coverage.py and
`--source=warehouse_sim`, `picker_robot.py`, `forklift_robot.py`,
`drone_scanner.py`, `base_robot.py`, `warehouse.py`, `grid.py`,
`charging_dock.py` and `enums.py` each reached 100% branch coverage. The
source-wide total was 99%; the only uncovered production statements were the
unexecuted command-line entry point in `__main__.py`. No Git commands or UML
files were modified during this development step.

### Decision ID: DD-020

- **Date:** 2026-12-25
- **Problem:** The first concrete robots need different capabilities while
  reusing the common Robot contract.
- **Options considered:** Duplicate Robot validation in every class; add
  robot-specific rules to `Grid`; implement concrete subclasses that override
  only their capability methods.
- **Selected approach:** Implement `PickerRobot`, `ForkliftRobot` and
  `DroneScanner` as `Robot` subclasses. Each delegates common construction to
  `Robot` and overrides `perform_task()`, `can_enter()`, `can_carry()` and
  `get_type()`.
- **Justification:** Inheritance removes duplicated common state handling and
  polymorphism allows all three types to be processed through `list[Robot]`.
  Movement restrictions remain robot-specific rather than leaking into Grid.
- **Limitations:** Task execution is intentionally deferred and the classes
  do not move, consume battery or coordinate reservations.
- **Related classes:** `Robot`, `PickerRobot`, `ForkliftRobot`, `DroneScanner`.
- **Evidence status:** Implemented and verified by 25 focused concrete-robot
  and polymorphism tests, plus the full 129-test regression suite.

### Decision ID: DD-021

- **Date:** 2026-12-25
- **Problem:** The existing model defines load categories but no numeric robot
  capacities.
- **Options considered:** Invent numeric capacity values; accept every load on
  every ground robot; use the existing `LoadSize` enum as the capacity
  boundary.
- **Selected approach:** Pickers accept `LoadSize.SMALL`; forklifts accept
  both `SMALL` and `LARGE`, with `max_load` exposing the largest supported enum
  member. Drones reject both package categories.
- **Justification:** This expresses the available domain vocabulary without
  fabricating unsupported numeric capacities. A forklift's larger category
  naturally includes the smaller category.
- **Limitations:** Numeric weight limits, package dimensions and order-specific
  capacity checks remain future design work.
- **Related classes:** `PickerRobot`, `ForkliftRobot`, `DroneScanner`,
  `LoadSize`.
- **Evidence status:** Implemented and verified by load acceptance/rejection
  and polymorphism tests.

### Decision ID: DD-022

- **Date:** 2026-12-25
- **Problem:** Ground robot movement differs from air movement, especially in
  narrow aisles and blocked cells.
- **Options considered:** Let every robot use `GridCell.is_walkable()`;
  encode robot rules inside `Grid`; implement rules in each robot subclass.
- **Selected approach:** Pickers may enter generally walkable cells, forklifts
  reject `NARROW_AISLE` in addition to non-walkable cells, and drones use the
  `air` layer and reject only `BLOCKED` cells. All three validate that the
  supplied cell is a `GridCell`.
- **Justification:** The policy remains close to the robot capability that
  owns it. The drone rule reflects the available static model: shelves and
  narrow aisles are ground restrictions, while blocked cells are inaccessible.
- **Limitations:** The assignment brief supplied to the project does not add a
  separate drone obstacle model; the drone airspace rule must be revisited if
  the official brief requires additional restrictions.
- **Related classes:** `PickerRobot`, `ForkliftRobot`, `DroneScanner`, `Grid`.
- **Evidence status:** Implemented and verified by cell-type and polymorphism
  tests.

### Decision ID: DD-023

- **Date:** 2026-12-25
- **Problem:** UML exposes `scan_range` but does not define a default or
  scanning implementation.
- **Options considered:** Invent a default range; omit the UML attribute;
  require and validate a caller-supplied positive integer.
- **Selected approach:** Require `scan_range` in `DroneScanner` construction,
  reject booleans/non-integers and non-positive values, and expose it read-only.
  `scan_area()` and `perform_task()` raise explicit deferred-operation errors.
- **Justification:** This preserves the UML data member without inventing a
  project-specific numeric default or pretending that scanning is implemented.
- **Limitations:** Scan duration, energy cost, area calculation and scan
  results belong to later simulation work.
- **Related classes:** `DroneScanner`, future simulation components.
- **Evidence status:** Implemented and verified by constructor boundary and
  deferred-operation tests.

## Phase 5 UML corrections

The concrete robot UML entries should be manually corrected to use consistent
method capitalisation and typed signatures. `PickerRobot` and `ForkliftRobot`
currently show numeric `max_load`, but the project defines only `LoadSize`
categories; numeric capacities should be specified before replacing the enum
based implementation. `ForkliftRobot` should document `allow_narrow=False` and
its narrow-aisle restriction. `DroneScanner` should document its required
positive `scan_range`, `air` movement layer and non-carrying behaviour. UML
files were intentionally preserved unchanged.

## Phase 7 evidence

Phase 7 was implemented and tested using the standard library. The final
validation run executed 180 tests successfully. `order.py` reached 100%
branch coverage, `order_manager.py` reached 97%, and all previous implemented
modules remained at 100%. The source-wide total was 99%; the only uncovered
production statements were the unexecuted command-line entry point in
`__main__.py` plus defensive consistency branches in `OrderManager`. No Git
commands or UML files were modified during this development step.

### Decision ID: DD-028

- **Date:** 2026-12-25
- **Problem:** Orders need a controlled lifecycle, ownership and timing model
  without relying on wall-clock behaviour.
- **Options considered:** Mutable public fields; unrestricted status strings;
  protected state with explicit transition methods and simulation ticks.
- **Selected approach:** Implement `Order` with protected attributes and
  read-only accessors. Enforce `PENDING -> ASSIGNED -> IN_PROGRESS ->
  DELIVERED`, with `ASSIGNED` or `IN_PROGRESS` orders requeueable to
  `PENDING`.
- **Justification:** Explicit transitions prevent duplicate assignment,
  illegal completion and accidental state mutation. Integer ticks are
  deterministic and suitable for later simulation statistics.
- **Limitations:** The class does not calculate delivery duration, perform
  pickup/delivery movement or use wall-clock timestamps.
- **Related classes:** `Order`, `OrderStatus`, `Robot`.
- **Evidence status:** Implemented and verified by lifecycle, invalid-input,
  timing, immutability and duplicate-completion tests.

### Decision ID: DD-029

- **Date:** 2026-12-25
- **Problem:** Order ownership must remain consistent between an Order and its
  Robot without exposing protected attributes.
- **Options considered:** OrderManager directly edits `_current_order`; public
  mutable fields; controlled Robot assignment, start, completion and requeue
  methods.
- **Selected approach:** Add controlled Robot methods that delegate lifecycle
  transitions to Order and update the Robot's current-order reference and
  state together.
- **Justification:** The Robot remains responsible for its own assignment
  state, while Order remains responsible for lifecycle validity. This avoids
  direct protected-attribute mutation by OrderManager.
- **Limitations:** Movement, battery, charging and task execution state are
  still outside this interface.
- **Related classes:** `Robot`, `Order`, `OrderManager`.
- **Evidence status:** Implemented and verified by ownership, busy-robot,
  completion, requeue and wrong-owner tests.

### Decision ID: DD-030

- **Date:** 2026-12-25
- **Problem:** OrderManager needs a closest suitable robot while Phase 6 DFS
  planners do not guarantee shortest routes.
- **Options considered:** Use DFS route length; use coordinate Manhattan
  distance; calculate traversable distance with breadth-first search.
- **Selected approach:** Use a separate BFS over the Warehouse Grid, applying
  each Robot's `can_enter()` restrictions. Ignore robots that are busy,
  non-idle, unable to carry the load or unable to reach pickup.
- **Justification:** BFS gives the shortest traversable pickup distance without
  changing or invalidating the existing DFS planners and their Phase 6
  benchmark evidence.
- **Limitations:** The calculation concerns reachability to pickup only; later
  movement coordination must plan and authorise the complete pickup-to-delivery
  execution. No personalised tie-break rule is available yet.
- **Related classes:** `OrderManager`, `Grid`, `Warehouse`, `Robot`.
- **Evidence status:** Implemented and verified by closest-robot, load
  compatibility, drone exclusion, obstacle and unreachable-pickup tests.

### Decision ID: DD-031

- **Date:** 2026-12-25
- **Problem:** Equal-distance robots require deterministic selection before the
  personalised robot rule exists.
- **Options considered:** Unordered selection; robot identifier sorting;
  stable registration-order tie-breaking.
- **Selected approach:** Rank candidates by `(BFS distance, registration index)`.
- **Justification:** The result is deterministic and preserves the supplied
  fleet order without inventing personalised assessment parameters.
- **Limitations:** A later personalised robot requirement may replace only the
  second tie-break component while retaining distance as the primary metric.
- **Related classes:** `OrderManager`, future personalised robot.
- **Evidence status:** Implemented and verified by equal-distance tie tests.

### Decision ID: DD-032

- **Date:** 2026-12-25
- **Problem:** Interrupted work must return to the queue without duplicating or
  losing an order.
- **Options considered:** Delete the interrupted order; create a replacement
  order; reset the same object and append it once to the FIFO queue.
- **Selected approach:** `release_order()` calls the controlled Robot requeue
  operation, resets ownership and timing, and appends the same Order once.
- **Justification:** Object identity and the registered-order mapping remain
  stable, so reassignment cannot silently create duplicates or lose state.
- **Limitations:** Requeue policy does not record an interruption history; a
  later simulation/reporting phase may need that event log.
- **Related classes:** `OrderManager`, `Order`, `Robot`.
- **Evidence status:** Implemented and verified by reassignment, queue,
  ownership and duplicate-prevention tests.

## Phase 7 UML corrections

The UML `Order` class should be manually updated to include delivery location,
assigned robot ownership, integer simulation ticks and consistent
`OrderStatus` naming. Its `assign()`, `complete()` and `reset()` operations
need typed parameters and explicit lifecycle transitions. The UML
`OrderManager` should show the registered-order mapping, FIFO pending queue,
completed collection, controlled assignment/requeue operations, suitable-robot
selection and the BFS distance policy. No UML files were modified.

## Phase 6 evidence

Phase 6 was implemented and tested using the standard library. The final
validation run executed 154 tests successfully. With coverage.py and
`--source=warehouse_sim`, `route_planner.py`, `recursive_planner.py` and
`iterative_planner.py`, together with all previously implemented production
modules, each reached 100% branch coverage. The source-wide total was 99%; the
only uncovered production statements were the unexecuted command-line entry
point in `__main__.py`. No Git commands or UML files were modified during this
development step.

### Decision ID: DD-024

- **Date:** 2026-12-25
- **Problem:** Recursive and iterative planners need one compatible route
  contract while receiving robot-specific movement policy.
- **Options considered:** Separate untyped APIs; a `typing.Protocol`; an
  abstract base interface with shared validation.
- **Selected approach:** Implement abstract `RoutePlanner` with
  `find_route(start, destination, warehouse, robot, excluded=None) ->
  list[GridCell] | None` and a shared input-validation helper.
- **Justification:** The abstract interface makes the contract explicit and
  lets both implementations be used polymorphically. Warehouse supplies the
  Grid, while the Robot supplies `can_enter()` policy.
- **Limitations:** The interface calculates routes only; it does not authorise
  movement or manage reservations. Exclusions are coordinate-based and static
  for one search.
- **Related classes:** `RoutePlanner`, `RecursivePlanner`, `IterativePlanner`,
  `Warehouse`, `Robot`.
- **Evidence status:** Implemented and verified by contract, invalid-input and
  comparison tests.

### Decision ID: DD-025

- **Date:** 2026-12-25
- **Problem:** The two planners must be deterministic and comparable without
  silently replacing recursion with iteration.
- **Options considered:** Recursive and iterative breadth-first search;
  unrelated search strategies; recursive and iterative depth-first search with
  the same neighbour order.
- **Selected approach:** Use genuine recursive DFS in `RecursivePlanner` and
  explicit DFS frames in `IterativePlanner`, both consuming Grid's fixed left,
  right, up, down neighbour order.
- **Justification:** The algorithms remain meaningfully comparable and produce
  the same deterministic route under the same input. The iterative frames
  mirror recursive backtracking without Python call-stack growth.
- **Limitations:** DFS guarantees a connected route when one is found but does
  not guarantee a shortest route. A later shortest-path requirement would need
  a documented algorithm change, such as breadth-first search with comparable
  implementations.
- **Related classes:** `RecursivePlanner`, `IterativePlanner`, `Grid`.
- **Evidence status:** Implemented and verified by route equality, continuity,
  determinism, obstacle, cycle and large-layout tests.

### Decision ID: DD-026

- **Date:** 2026-12-25
- **Problem:** Route failure and invalid input need distinct, predictable
  behaviour.
- **Options considered:** Return an empty list for every failure; raise for
  unreachable destinations; raise for invalid API input but return `None` for
  valid yet unreachable searches.
- **Selected approach:** Return routes containing canonical start and
  destination cells. Return `None` for blocked, excluded or unreachable valid
  searches. Raise `TypeError` for invalid object/coordinate types and
  `ValueError` for out-of-bounds coordinates.
- **Justification:** The result distinguishes “no route” from malformed input
  and makes endpoint and identity behaviour testable.
- **Limitations:** The planner does not report why a valid destination was
  unreachable or expose the explored set through the public API.
- **Related classes:** `RoutePlanner`, `Grid`, `Warehouse`, `Robot`.
- **Evidence status:** Implemented and verified by endpoint, invalid-input,
  exclusion, blocked-destination and unreachable-route tests.

### Decision ID: DD-027

- **Date:** 2026-12-25
- **Problem:** Recursive search depth and planner memory behaviour must be
  evaluated with reproducible evidence.
- **Options considered:** Report theoretical complexity only; use ad-hoc timing;
  use a standard-library benchmark with repeated timing and memory measures.
- **Selected approach:** Save `benchmarks/route_planner_benchmark.py`, using
  `time.perf_counter()`, `tracemalloc`, counted neighbour expansions, traced
  recursive depth and a temporarily reduced recursion limit restored in a
  `finally` block.
- **Justification:** The experiment records actual environment-specific
  evidence while separating Python call-stack depth from explicit heap-backed
  iterative frames.
- **Limitations:** Five repetitions and open-grid layouts are limited samples;
  `tracemalloc` does not include every interpreter or operating-system memory
  cost. DFS route lengths are not shortest-path measurements.
- **Related classes:** `RecursivePlanner`, `IterativePlanner` and benchmark
  support code.
- **Evidence status:** Python 3.11.9/Windows results are recorded in
  `docs/phase6_benchmark_results.md`.

## Phase 6 UML corrections

The UML `RoutePlanner`, `RecursivePlanner` and `IterativePlanner` entries show
untyped `find_route()` operations returning `List`; they should be updated
manually to show the shared start, destination, Warehouse, Robot and optional
excluded-coordinate contract with `list[GridCell] | None` results. The sequence
diagram's `find_route()` and `alternative_route` messages should show the same
contract and explicit unreachable handling. No UML files were modified.

## Phase 8 evidence

Phase 8 was implemented and verified with 197 passing automated tests. The
final branch-coverage run measured `movement_coordinator.py` at 97%,
`robots/base_robot.py` at 100%, and 98% across the `warehouse_sim` source
package. The remaining coordinator branches are defensive stale-state/race
paths that cannot be reached through the public sequential invariants. No UML
files or Git metadata were modified.

### Decision ID: DD-033

- **Problem:** Occupancy and temporary movement reservations must not be stored
  in immutable `GridCell` values.
- **Selected approach:** `MovementCoordinator` owns protected dictionaries and
  exposes read-only `MappingProxyType` views. Keys are `(movement_layer,
  coordinate)` pairs, allowing ground and air occupancy to be independent.
- **Justification:** This preserves GridCell immutability, keeps transient
  coordination state in its proper aggregate and makes collection mutation
  externally impossible through the public accessors.
- **Evidence status:** Verified by occupancy, protected-state and ground/air
  separation tests.

### Decision ID: DD-034

- **Problem:** Movement authorisation needs an explicit reservation lifetime.
- **Selected approach:** Reservations are for one adjacent next step. A
  successful `execute_move()` consumes the reservation; explicit release is
  available to its owner. A farther `request_move()` is a route-goal request
  that executes only the next adjacent step.
- **Justification:** Per-step authorisation prevents unauthorised position
  changes and avoids silently treating a planned route as already executed.
- **Evidence status:** Verified by reservation, execution, repeated-request,
  release and non-adjacent request tests.

### Decision ID: DD-035

- **Problem:** Conflicting movement requests must leave the simulation state
  consistent.
- **Selected approach:** Same-layer occupied targets, competing reservations and
  head-on swaps are refused; the coordinator records the conflict and leaves
  robot position and order state unchanged. Robot `can_enter()` and Grid bounds
  are checked before authorisation. Position mutation is available only through
  the protected Robot coordinator hook.
- **Justification:** Collision policy belongs to the coordinator, while static
  cell geometry and robot-specific entry rules remain separate responsibilities.
- **Evidence status:** Verified by collision, head-on, blocked-cell, robot
  restriction and refused-movement tests.

### Decision ID: DD-036

- **Problem:** A refused route-goal request should be able to seek a safe
  alternative without bypassing collision checks.
- **Selected approach:** Use `IterativePlanner` with same-layer occupied and
  reserved coordinates excluded. The returned route is deterministic; only
  `route[1]` is proposed and it is rechecked through reservation and execution.
- **Justification:** Alternative routing remains subject to the same movement
  authorisation and does not claim shortest-path or deadlock recovery
  behaviour.
- **Evidence status:** Verified by alternative-route, unavailable-corridor and
  deterministic-decision tests.

## Phase 8 UML corrections

The UML should manually add the typed `MovementCoordinator` API, movement-layer
occupancy keys, reservation ownership and the sequential request/reserve/
execute/release interaction. The sequence diagram should show same-layer
collision refusal, alternative-route lookup and re-authorised one-step
execution. Battery charging, deadlock recovery and task assignment remain
outside this phase. No UML files were modified.

## Phase 9 evidence

Phase 9 was implemented with 13 focused battery and charging tests while all
previous tests remained green. The complete suite ran 210 tests successfully.
The final source-scoped branch-coverage run measured 94% overall,
`movement_coordinator.py` at 85%, `robots/base_robot.py` at 94%,
`order_manager.py` at 94%, and the previously completed core modules at
97–100%. The lower coordinator percentage reflects newly added defensive
charging, route-recalculation and exceptional-state branches; no tests were
added merely to inflate the number. UML files and Git metadata were preserved.

### Decision ID: DD-037

- **Problem:** The UML names a battery threshold but does not prescribe the
  threshold, movement cost or charging rate.
- **Selected approach:** Use validated constructor configuration with defaults
  of `low_battery_threshold=20`, `movement_energy_cost=1` and
  `charging_rate=25`. Low battery is inclusive: `battery <= threshold`.
- **Justification:** The values are explicit, deterministic and overridable;
  the implementation does not hide personalised assessment parameters in
  movement code. Battery remains an integer percentage in the inclusive range
  0–100.
- **Evidence status:** Verified by invalid-configuration, threshold-boundary,
  zero-battery and charging-cap tests.

### Decision ID: DD-038

- **Problem:** Refused movement must not create an energy or state side effect.
- **Selected approach:** `MovementCoordinator` checks available energy before
  reservation and deducts the configured cost only after authorised position
  application. A move is refused when the remaining battery cannot pay its
  cost.
- **Justification:** This keeps battery and occupancy changes atomic from the
  caller's perspective and prevents negative battery values.
- **Evidence status:** Verified by successful, blocked, collision and
  insufficient-energy movement tests.

### Decision ID: DD-039

- **Problem:** Low-battery order interruption must not lose ownership or create
  duplicate pending orders.
- **Selected approach:** `OrderManager.recover_robot_for_charging()` delegates
  to the existing controlled `release_order()` operation. It preserves the
  original Order object, requeues it once and clears robot ownership. The
  current model has no physical package-location state, so pickup and delivery
  references remain unchanged rather than assuming a package teleportation.
- **Evidence status:** Verified by assigned-order recovery and complete
  reassignment integration tests.

### Decision ID: DD-040

- **Problem:** A dock route must be both reachable and affordable with current
  energy.
- **Selected approach:** `MovementCoordinator.select_charging_dock()` scans
  Warehouse's deterministic available-dock tuple, uses BFS traversable distance
  with robot `can_enter()` and same-layer exclusions, rejects routes whose
  energy cost exceeds the current battery, then reserves the first suitable
  dock.
- **Justification:** BFS gives the appropriate shortest traversable distance;
  existing DFS planners remain unchanged and are not mislabelled as shortest
  path algorithms. Ground and air robots use separate occupancy layers while
  referring to the same physical dock location.
- **Evidence status:** Verified by nearest-dock, unavailable-dock,
  robot-restriction, energy-feasibility and air-layer tests.

### Decision ID: DD-041

- **Problem:** Charging must be a controlled state transition rather than an
  unrestricted battery mutation.
- **Selected approach:** A robot enters `SEEKING_CHARGE` after a dock is
  selected, travels through one-step MovementCoordinator authorisations,
  enters `CHARGING` only at its owned dock, gains a capped deterministic amount
  per tick, releases the dock at 100 and returns to `IDLE`.
- **Justification:** The sequence is compatible with a future simulation tick,
  preserves collision avoidance and prevents charging before arrival or while
  a dock reservation belongs to another robot.
- **Evidence status:** Verified by travel, pre-arrival rejection, charging,
  cap, release and reassignment tests.

## Phase 9 UML corrections

The Robot UML should show configurable battery threshold, movement-energy cost
and charging rate, plus protected charging operations rather than a bare
`Battery_THRESHOLD`. The state machine should show the validated
`SEEKING_CHARGE -> CHARGING -> IDLE` path and dock ownership. The sequence
diagram should show low-battery order requeueing, energy-aware dock selection,
per-step movement authorisation, tick charging, dock release and later order
eligibility. No UML files were modified.

## Phase 10 evidence

Phase 10 added 9 focused fault-recovery and deadlock tests. Phase 10B added 9
physical deadlock-resolution integration tests. The complete suite ran 228
tests successfully. The final source-scoped branch-coverage run
measured `movement_coordinator.py` at 86%, `order_manager.py` at 94%,
`robots/base_robot.py` at 94% and 93% across `warehouse_sim`. The remaining
uncovered coordinator paths are defensive stale-reservation, charging-route
recalculation and ownership branches. No UML files or Git metadata were
modified.

### Decision ID: DD-042

- **Problem:** A robot fault must not silently move the robot, restore energy or
  lose its active order.
- **Selected approach:** `report_fault()` requires a reason, requeues an active
  order through `OrderManager` when supplied, cancels temporary movement and
  charging reservations, records the reason and sets `FAULTED`. The robot's
  current GridCell and occupancy remain unchanged.
- **Justification:** The model has no physical package-location state, so the
  original Order object and its pickup/delivery references are retained while
  its assignment is safely returned to `PENDING`. Explicit recovery prevents a
  fault from being hidden as normal availability.
- **Evidence status:** Verified by reason validation, assigned-order recovery,
  reservation cleanup, position preservation and fault-state tests.

### Decision ID: DD-043

- **Problem:** Fault recovery must not fabricate a healthy battery or silently
  make a low-battery robot available for work.
- **Selected approach:** `recover_from_fault()` clears only the fault state. A
  robot at or below its configured inclusive threshold becomes `WAITING`; a
  robot with sufficient battery becomes `IDLE`. Battery and position are not
  changed.
- **Justification:** This preserves Phase 9's boundary rule (`battery <=
  threshold`) and leaves charging as an explicit coordinator operation.
- **Evidence status:** Verified by low-battery fault-recovery and non-faulted
  recovery rejection tests.

### Decision ID: DD-044

- **Problem:** Sequential movement refusals need enough information to detect a
  circular wait without inventing concurrent execution.
- **Selected approach:** A same-layer occupied or reserved target records a
  robot-to-blocker edge in a protected wait-for mapping. `detect_deadlock()`
  searches this directed graph for deterministic cycles.
- **Justification:** The graph represents observed movement conflicts and keeps
  Grid, Robot and Order responsibilities separate. Non-cyclic waits are not
  incorrectly labelled deadlocks.
- **Evidence status:** Verified by mutual-wait, no-cycle and protected-state
  tests.

### Decision ID: DD-045

- **Problem:** Deadlock resolution must make progress possible without
  teleporting or choosing a hidden priority.
- **Selected approach:** `resolve_deadlock()` tries the lexicographically
  greatest robot first, then other cycle members in deterministic descending
  order. Each candidate must move through `reserve_move()` and `execute_move()`
  into an available adjacent cell obeying bounds, `can_enter()`, occupancy,
  reservation and battery checks. The interrupted requests are retried through
  `request_move()`. A cycle is counted as resolved only after its dependency
  disappears; otherwise it remains unresolved.
- **Justification:** The deterministic victim policy is reproducible, while
  alternative eligible victims prevent one blocked robot from preventing all
  recovery. No robot is teleported and no energy is restored. A later
  simulation tick remains responsible for retrying unresolved movement.
- **Evidence status:** Verified by actual head-on progress, alternative victim,
  insufficient-battery, no-escape, multiple-cycle and repeated-attempt tests.

## Phase 10 UML corrections

The MovementCoordinator UML should show typed `report_fault()`,
`recover_from_fault()`, `detect_deadlock()` and `resolve_deadlock()` operations,
protected fault reasons and wait-for state. The state machine should show an
explicit `FAULTED` recovery path and preserve the Phase 9 charging transitions.
The sequence diagram should show order requeueing and reservation cleanup
before fault state, plus deterministic deadlock-victim selection without an
automatic move. No UML files were modified.

## Phase 10B evidence and corrections

The original Phase 10 implementation only removed wait-for edges; that was
insufficient because physical occupancy was unchanged. Phase 10B now performs
an authorised yield into a safe adjacent cell, then retries affected requests
through the existing MovementCoordinator. It records `recovered` only when the
original cycle no longer exists, and records `unresolved` when no eligible
victim can yield. Repeated unsuccessful recovery for the same cycle is blocked
until `begin_tick()` is called.

The wait-for cycle scan is O(V + E), where V is the number of registered
robots and E is the number of recorded blocker dependencies. A yield examines
at most four Grid neighbours and each replan uses the existing route-planner
or movement checks; the recovery loop is bounded by the cycle's robot count.
No resolved-deadlock statistic is incremented merely by clearing graph data.

The Phase 10B tests demonstrate an actual head-on recovery: the selected
second robot moves from `(1, 1)` to `(2, 1)` using authorised movement, then
the first robot advances into `(1, 1)`. A two-cell warehouse demonstrates the
unresolvable case: neither robot has an escape cell, positions and occupancy
remain unchanged, and the resolved count remains zero. Faulted robots remain
physical obstacles, and low-battery recovery remains governed by the inclusive
Phase 9 threshold. The package-location assumption is unchanged: an
interrupted order is logically requeued, but no physical package tracker is
claimed.

No UML files were modified. The MovementCoordinator UML should show physical
yielding, re-authorised replanning, candidate fallback, unresolved status and
per-tick recovery-attempt limits in addition to the Phase 10 fault operations.

## Phase 11 evidence

The original assignment brief was searched for under `docs/` but was not
present in the workspace. Exact assessment-specific JSON compliance therefore
cannot be confirmed. No personalised robot parameters or fault probabilities
were invented. Phase 11 added 12 focused ScenarioLoader tests and 9 valid
sample scenarios; the complete suite ran 240 tests successfully. Source-scoped
coverage measured `scenario_loader.py` at 86%, `movement_coordinator.py` at
86%, `robots/base_robot.py` at 95% and 92% overall. Remaining loader branches
are defensive filesystem, malformed-shape and construction-error paths.

### Decision ID: DD-046

- **Problem:** The repository contains no prescribed JSON format, but future
  simulation phases need deterministic initial state.
- **Selected approach:** Require a root object containing `name`, a complete
  warehouse `cells` list, `robots` and `orders`. Support optional
  `battery_config`, `simulation` and `faults`, and optional explicit
  `charging_docks` that must exactly match charging-dock cells.
- **Justification:** The format maps directly to existing constructors and
  avoids silently correcting incomplete scenarios. Defaults are limited to
  existing Robot battery defaults, `created_tick=0`, and `max_ticks=100`.
- **Evidence status:** Verified by valid mappings, nine sample files,
  malformed JSON, missing-field, enum, range and structure tests.

### Decision ID: DD-047

- **Problem:** Invalid scenario data must not expose a partially constructed
  warehouse or robot collection.
- **Selected approach:** Decode and fully validate into normalized primitive and
  enum values before constructing any domain object. Construction failures are
  wrapped in `ScenarioValidationError` with the scenario section in the
  message.
- **Justification:** This preserves existing encapsulation and gives callers a
  single failure boundary. GridCell, dock, order and robot references are then
  created from canonical Warehouse/Grid objects.
- **Evidence status:** Verified by invalid coordinate, duplicate, occupancy,
  battery, dock, robot, order and simulation configuration tests.

### Decision ID: DD-048

- **Problem:** Scenario loading must preserve deterministic initialisation while
  supporting future fault and simulation ticks.
- **Selected approach:** Preserve input order for robot and order tuples, sort
  dock coordinates through Warehouse, validate an optional non-negative random
  seed and store future `FaultConfiguration` records without executing them.
- **Justification:** JSON loading has no wall-clock or uncontrolled random
  behaviour and does not prematurely implement SimulationEngine execution.
- **Evidence status:** Verified by repeated equivalent loads, seed validation,
  object-identity checks and sample loading tests.

## Phase 11 UML corrections

The UML should add typed `ScenarioLoader`, `Scenario` and
`FaultConfiguration` elements, document validation failures and show the
construction relationships to Grid, Warehouse, robots, orders, OrderManager
and MovementCoordinator. The sequence diagram should separate JSON decoding,
complete validation and object construction, and explicitly show that loading
does not execute orders, movement or faults. No UML files were modified.

## Phase 12 evidence

The assignment brief was searched for under `docs/` but remains unavailable;
exact assessment-specific tick, scanning, fault-probability and CLI compliance
cannot therefore be confirmed. Phase 12 added 10 focused SimulationEngine
tests. The complete suite ran 250 tests successfully. Final source-scoped
coverage measured `simulation.py` at 86%, `scenario_loader.py` at 86%,
`movement_coordinator.py` at 86%, `robots/base_robot.py` at 91%,
`robots/drone_scanner.py` at 97% and 90% overall. The lower percentages include
defensive orchestration, CLI entry-point and existing coordinator branches.

### Decision ID: DD-049

- **Problem:** The existing project has no SimulationEngine and robot task
  methods are placeholders, while movement, order and charging state already
  have controlled interfaces.
- **Selected approach:** Add a `SimulationEngine` accepting the immutable
  `Scenario` container and using the existing Warehouse, OrderManager,
  MovementCoordinator and Robot objects. Picker and forklift task methods now
  perform one controlled pickup/delivery step; DroneScanner returns a
  deterministic Manhattan-range scan result.
- **Justification:** Orchestration remains separate from domain ownership and
  avoids duplicate warehouse, robot or order state. No computer vision or
  personalised scanning rule was invented.
- **Evidence status:** Verified by task, scan, charging, fault, arrival and
  delivery integration tests.

### Decision ID: DD-050

- **Problem:** Multiple operations in one tick could double-move robots or
  consume energy more than once.
- **Selected approach:** Each tick executes, in order: begin-tick reset,
  scheduled order arrivals, scheduled faults, charging/travel, pending-order
  assignment, one task/scan operation per robot, deadlock handling, statistics
  and termination evaluation. A picker/forklift performs at most one movement
  or lifecycle transition per tick; a drone performs at most one scan; a
  charging robot performs at most one travel or charging operation.
- **Justification:** The sequence is deterministic, bounded and compatible
  with the existing per-step MovementCoordinator authorisation.
- **Evidence status:** Verified by single-tick, future-arrival, delivery,
  charging and deterministic-repeat tests.

### Decision ID: DD-051

- **Problem:** Simulation termination must distinguish completion from work
  that cannot progress.
- **Selected approach:** Terminate with explicit reasons including
  `all_orders_delivered`, `maximum_ticks_reached`, `unreachable_orders`,
  `no_eligible_robot` and `unresolvable_deadlock`. Future order and fault
  events prevent premature completion; active charging also prevents premature
  completion.
- **Justification:** The engine never reports successful delivery while an
  order remains undelivered and always has a maximum tick bound.
- **Evidence status:** Verified by maximum-tick, unreachable-order, future
  arrival, charging and fault tests.

### Decision ID: DD-052

- **Problem:** Command-line execution must be reproducible without machine-
  specific paths or hidden randomness.
- **Selected approach:** `python -m warehouse_sim --scenario PATH` loads and
  runs one scenario, emits JSON statistics, returns status 0 on success and 2
  for invalid scenario input. An optional non-negative `--seed` override is
  accepted and stored; current engine decisions are deterministic and do not
  require stochastic fault probabilities.
- **Evidence status:** Verified by CLI success and invalid-path tests.

## Phase 12 scenario evidence

Actual execution results for all nine sample scenarios are recorded in
`docs/phase12_scenario_validation.md`. The multiple-order scenario delivered
both orders in six ticks. The low-battery scenario completed one charging
event. The scheduled-fault scenario processed one fault. The recoverable and
unresolvable deadlock files contain only initial layouts and no movement/order
requests, so zero detected deadlocks is the correct result for those files;
physical deadlock recovery remains covered by the Phase 10B tests.

## Phase 12 UML corrections

The UML should add typed `SimulationEngine` and `SimulationStatistics` elements,
show the engine's relationships to Scenario, OrderManager,
MovementCoordinator and robots, and document `step()`, `run()`, statistics and
termination reasons. The sequence diagram should show the deterministic
per-tick ordering and CLI-to-loader-to-engine flow. Robot operations should
show context-aware one-step task execution and deterministic drone scanning.
No UML files were modified.

## Phase 13 evidence

The assignment brief was searched for under `docs/` before Phase 13 but was not
available in the project. Consequently, exact assessment-specific logging,
reporting and seed requirements cannot be confirmed beyond the supplied
project instructions. The university AI-use guidance was supplied by the user;
this implementation records development evidence and does not claim external
assessment compliance that could not be verified.

The complete suite ran 263 tests successfully. Source-scoped branch coverage
was 89%. All nine sample scenarios were executed twice and produced
byte-identical UTF-8 event logs. Full scenario results are in
`docs/phase13_scenario_validation.md`; SHA-256 evidence is in
`docs/phase13_determinism_results.md`.

### Decision ID: DD-053

- **Problem:** Simulation execution needed an auditable, deterministic event
  stream without exposing mutable internal state or machine-specific values.
- **Selected approach:** `SimulationLogger` stores immutable event records with
  non-negative ticks, stable detail-key ordering and JSON-lines UTF-8 output.
  Events are emitted at simulation lifecycle, order, movement, battery, fault,
  charging, deadlock and scan boundaries.
- **Justification:** JSON Lines is inspectable with standard-library tools, and
  explicit scalar/list values make byte comparison and SHA-256 verification
  straightforward. No timestamps, memory addresses or random values are
  logged.
- **Evidence status:** Logger tests and repeated execution of all nine sample
  scenarios passed with identical bytes.

### Decision ID: DD-054

- **Problem:** Raw engine state can give misleading delivery averages when
  orders remain pending or active.
- **Selected approach:** `SimulationReport` derives counts and final robot
  state from the engine after execution. Delivery time is
  `completed_tick - created_tick`, grouped by robot type; a type with no
  completed order receives `null`, not zero.
- **Justification:** The report is reconciled from domain objects and cannot
  imply successful work that did not occur. It includes effective seed,
  termination reason and fault/deadlock/charging/scan counters.
- **Evidence status:** Delivered, undelivered, charging and deadlock report
  tests passed.

### Decision ID: DD-055

- **Problem:** Reproducible scenario execution needed an explicit seed and
  file-oriented output while retaining the existing CLI contract.
- **Selected approach:** The CLI accepts `--scenario`, optional non-negative
  `--seed`, `--log` and `--summary`. A seed override is stored in the immutable
  Scenario replacement; it does not invent a fault probability or other
  personalised random parameter.
- **Justification:** The current engine is deterministic even when a seed is
  supplied, so the seed is reported as provenance rather than used to create
  unrequested randomness.
- **Evidence status:** CLI success, invalid path, negative seed and output-file
  tests passed.

### Decision ID: DD-056

- **Problem:** The original deadlock sample files did not contain movement or
  order requests, so they could not validate deadlock outcomes.
- **Selected approach:** The recoverable sample now contains two orders that
  require a head-on swap in a grid with a safe yield cell. The unresolvable
  sample retains a two-cell swap with no safe yield cell.
- **Justification:** Outcomes are generated by ordinary order assignment and
  movement coordination, not by a special-case scenario hook.
- **Evidence status:** Recoverable sample: two deliveries, one detected and
  resolved deadlock. Unresolvable sample: explicit unresolved-deadlock
  termination. Both results are recorded in the Phase 13 evidence documents.

## Phase 13 UML corrections

The UML files were not modified. They require manual additions for
`SimulationLogger`, immutable `SimulationEvent`, `SimulationReport` and the
CLI's `--scenario`, `--seed`, `--log` and `--summary` operations. The
`SimulationEngine` sequence should show event emission at lifecycle, order,
movement, battery, fault, charging and deadlock boundaries. The report should
show its dependency on completed engine state and its nullable delivery
averages. The scenario diagrams should show the corrected order-driven
recoverable and unresolvable deadlock examples. Existing UML names and
relationships should be checked manually rather than changed automatically.

## Phase 14 preparation evidence

The project contains no `docs/assignment_brief.pdf` or personalised assessment
specification. No fourth robot, personalised tie-break, fault probability,
recovery duration or seeded stochastic rule was invented. The missing inputs
are listed in `docs/phase14_preparation.md`.

### Decision ID: DD-057

- **Problem:** The permanent-fault sample terminated with `no_eligible_robot`,
  while Phase 14 also requires an executable successful recovery flow.
- **Finding:** The termination is legitimate because no recovery event is
  scheduled and the existing contract makes recovery explicit. Automatically
  recovering the robot would break the existing regression expectation that a
  scheduled-fault robot remains `FAULTED`.
- **Selected approach:** Preserve `fault_recovery.json` as the permanent-fault
  case and add `fault_recovery_success.json`, where the test explicitly calls
  `SimulationEngine.recover_robot()` after a tick-1 fault. The original Order
  object is requeued, reassigned and delivered.
- **Evidence status:** 264 tests passed. The success scenario completed in five
  ticks with one fault, one recovery and one delivered order.

### Decision ID: DD-058

- **Problem:** A seed field alone does not prove stochastic simulation
  behaviour.
- **Selected approach:** Keep the validated seed as provenance and CLI override
  metadata. Do not add `random.Random` or artificial random decisions until the
  assessment specifies which decisions are stochastic and how different seeds
  must affect them.
- **Evidence status:** Same-seed byte-identical logs remain verified; different-
  seed stochastic behaviour is explicitly not claimed.

## Phase 14 preparation UML corrections

The UML remains unchanged. Before the personalised robot is implemented, the
diagram should manually add the confirmed fourth subclass, its typed
capability/task operations, the ScenarioLoader type mapping and any changed
OrderManager selection policy. The current UML should also distinguish the
explicit `recover_robot()` operation from scheduled fault events and show the
permanent-fault versus explicit-recovery scenario paths.

## Phase 14 EcoRobot evidence

Phase 14 used the student-selected EcoRobot specification. The full suite ran
281 tests successfully. Source-scoped branch coverage was 90%; `simulation.py`
reached 90%, `base_robot.py` 93% and `eco_robot.py` 93%. Compilation with
`python -m compileall warehouse_sim` succeeded.

### Decision ID: DD-059

- **Problem:** A fourth robot was required, but the project needed a distinct
  energy-efficient variant without duplicating PickerRobot behavior.
- **Selected approach:** Add `EcoRobot` as a direct `Robot` subclass. It uses
  shared `_perform_order_step`, the ground movement layer, small-load
  capability and walkable-cell policy, with a default movement cost of `0.5`.
- **Evidence status:** EcoRobot basic, charging, mixed-fleet and fault-recovery
  scenarios completed successfully.

### Decision ID: DD-060

- **Problem:** Equal-distance assignment previously depended on registration
  order, conflicting with the personalised policy.
- **Selected approach:** Centralize candidate ordering as
  `(traversable_distance, -remaining_battery, robot_id)`. Distance remains the
  primary criterion; battery and identifier are only tie-breakers.
- **Evidence status:** Focused tests verified closest-wins, battery tie-break,
  identifier tie-break and exclusion of busy, faulted, charging, unsuitable and
  unreachable robots.

### Decision ID: DD-061

- **Problem:** Existing battery state accepted integers only and used an
  inclusive low-battery threshold.
- **Selected approach:** Accept finite real battery/configuration values,
  reject booleans, NaN and infinity, preserve the 0-to-100 battery range, and
  make `requires_charging` strictly `battery < threshold`.
- **Evidence status:** At-threshold, below-threshold, fractional movement,
  insufficient-energy and charging tests passed. The prior inclusive test
  expectation was intentionally corrected.

### Decision ID: DD-062

- **Problem:** Interactive recovery was insufficient for non-interactive CLI
  scenario validation.
- **Selected approach:** Add validated `{robot_id, tick}` recovery events to
  Scenario and process them only at the configured tick. Future recovery events
  prevent premature `no_eligible_robot` termination. Permanent faults remain
  faulted when no recovery event exists.
- **Evidence status:** `eco_robot_fault_recovery.json` and
  `fault_recovery_success.json` requeued, recovered, reassigned and delivered
  the original order object without duplication.

### Decision ID: DD-063

- **Problem:** The seed field could be mistaken for active stochastic behavior.
- **Selected approach:** Keep seed validation/reporting and deterministic
  execution. Do not add `random.Random` without a specified stochastic rule.
- **Evidence status:** Same-seed logs were byte-identical. Seeds 11 and 42
  produced different log hashes only because the seed metadata differed; ticks,
  delivery count, final position and battery were identical.

## Phase 14 UML corrections

The UML files remain unchanged. Manual updates should add EcoRobot as a concrete
Robot subclass, document its student-selected `0.5` movement cost and small-load
restriction, add the `eco` ScenarioLoader mapping, show the assignment ordering
key, represent fractional battery values, and distinguish scheduled recovery
from permanent fault state. The diagrams should retain MovementCoordinator as
the authority for movement and energy consumption.

## Phase 15A route stability evidence

Phase 15A reproduced and corrected the known route oscillation. The baseline
suite ran 281 tests successfully before the code change. The reproduced open
layout alternated `(1,0) -> (0,0) -> (1,0) -> (0,0)` for four movements,
consumed 2.0 battery units and terminated at the 12-tick limit with no delivery.

### Decision ID: DD-064

- **Problem:** Repeated route calculation after each successful step caused a
  deterministic DFS branch to return the robot to previously visited cells.
- **Finding:** The DFS planners were not deleted or replaced; the coordinator
  discarded their valid route after selecting one step.
- **Selected approach:** MovementCoordinator retains a protected per-robot
  route, consumes one route cell after successful movement and replans only for
  route invalidity, destination change or movement refusal. Explicit lifecycle
  invalidation covers assignment, charging, faults, recovery and deadlock
  yielding.
- **Justification:** This is the smallest correction at the route-consumer
  boundary and preserves the recursive/iterative planner public contracts,
  deterministic neighbour ordering and central movement approval.
- **Evidence status:** 286 tests passed. The corrected regression scenario
  delivered its order with positions `(1,0),(2,0),(2,1),(1,1)` and no repeated
  movement positions. Two logs had identical SHA-256
  `bd424f09acf621a557c1b9ec73bfef1b552ba820f038e25cb202a178174970f5`.

## Phase 15A UML corrections

The UML files remain unchanged. The route sequence should manually show a
retained route, one-step reservation and execution, route-step consumption and
replanning after invalidation. MovementCoordinator should show protected route
state; RecursivePlanner and IterativePlanner remain separate required
strategies. No UML file was modified.

## Phase 15B seeded-fault evidence

Before this phase, the seed was metadata only. Phase 15B added optional random
fault generation while preserving deterministic movement, assignment, routing,
charging and deadlock decisions. The final suite ran 296 tests successfully;
source-scoped branch coverage was 90%, with `simulation.py` at 91% and
`scenario_loader.py` at 85%.

### Decision ID: DD-065

- **Problem:** The simulation needed reproducible stochastic fault behavior
  without using uncontrolled global randomness or changing unrelated decisions.
- **Selected approach:** `SimulationEngine` owns one private
  `random.Random(effective_seed)` instance, initialized once. Robot candidates
  are evaluated in ascending robot-ID order. The fallback seed is 0 when no
  seed is supplied.
- **Justification:** Ownership and stable iteration make separate processes
  reproducible. Probability zero returns before consuming random values.
- **Evidence status:** Seeds 11, 42 and 99 produced genuinely different fault
  timing in the seeded demonstration scenario. Two separate seed-42 CLI runs
  produced identical logs.

### Decision ID: DD-066

- **Problem:** Random faults required configuration and safe recovery semantics
  without changing existing scheduled fault behavior.
- **Selected approach:** Add optional `random_faults` configuration with finite
  probability in `[0,1]` and optional positive `recovery_ticks`. Generated
  faults call the existing `report_fault()` path. Configured recovery is stored
  as a controlled future tick; absent recovery duration means permanent fault.
- **Evidence status:** Probability-zero, probability-one, invalid-value,
  random-recovery, order-requeue, route-invalidation and scheduled/random
  distinction tests passed.

### Decision ID: DD-067

- **Problem:** Reports and logs needed to distinguish fault sources.
- **Selected approach:** Scheduled and random faults carry stable `source`
  fields in fault events. Statistics expose `scheduled_faults` and
  `random_faults` alongside the existing total fault/recovery counters.
- **Evidence status:** `seeded_random_fault_recovery.json` generated one random
  fault at tick 1, recovered at tick 3 and delivered at tick 5. Its two
  separate-process event logs both hashed to
  `99841b21ad86f3e3c99b1c7dd0ce105cc9eaa26ef1370dc90c57cfdb60455ed5`.

## Phase 15B UML corrections

UML files remain unchanged. Manual updates should add
`RandomFaultConfiguration`, show SimulationEngine ownership of the seeded RNG,
represent the scheduled/random fault source distinction and show configured
recovery timing. The model should be labelled as a simulation parameter model,
not a measured real-world reliability model.

## Phase 15C comprehensive testing evidence

Phase 15C added ten focused tests for malformed scenario files, optional
collection shapes, nested validation boundaries, duplicate fault/recovery
events, robot/cell consistency and direct CLI paths. The full regression suite
increased from 296 to 306 passing tests. Branch-aware source coverage increased
from 90% to 93%; `scenario_loader.py` increased to 96% and
`simulation_report.py` to 91%. The final commands and raw outputs are recorded
in `docs/phase15c_coverage_results.md` and `logs/phase15c/`.

### Decision ID: DD-068

- **Problem:** Phase 15B evidence did not exercise enough malformed-input and
  boundary combinations to substantiate the loader and CLI contracts.
- **Selected approach:** Add meaningful tests at public input boundaries and
  retain the existing production design. Tests cover invalid file/root shapes,
  nested domain validation, duplicate event definitions, consistency rules,
  direct CLI status handling and existing seeded-fault determinism.
- **Justification:** These cases validate externally observable contracts and
  regression behaviour without introducing implementation-specific or
  percentage-only tests.
- **Evidence status:** 306 tests passed; source-scoped branch coverage was 93%.
  `compileall`, HTML coverage and JSON coverage generation also completed.

## Phase 15C UML corrections

No UML files were modified. A manual review should show the tested
`ScenarioLoader` validation boundary, the optional `RandomFaultConfiguration`,
the direct CLI/reporting boundary and the fact that test coverage is evidence
about implementation paths rather than a new domain class. The remaining
coordinator defensive branches are implementation details and do not require
new UML entities. Phase 15D was not started.

## Phase 15D evaluation evidence

Phase 15D added evaluation-only scripts under `benchmarks/` and saved generated
inputs and results under `evidence/phase15d/`. Production modules were not
changed. The controlled matrix used bounded horizons so larger workloads could
be compared without allowing one congested case to monopolise the experiment.

### Decision ID: DD-069

- **Problem:** End-to-end stress evidence was needed without conflating grid
  size, fleet size and order workload in one measurement.
- **Selected approach:** Separate warehouse-size, fleet-size, order-workload
  and combined experiments using deterministic generated mappings. Timing
  excludes scenario construction and file logging; memory is explicitly
  labelled as traced Python allocation.
- **Justification:** The independent matrices expose scalability pressure while
  the combined matrix represents an integrated bounded workload. Repetition
  counts are recorded per row; the largest cases use one run because repeated
  execution was disproportionately expensive.
- **Evidence status:** The 30×30/24-robot/20-order combined case took
  1,704.865 ms, used 1,002,560 traced bytes and delivered 14/20 orders within
  100 ticks. No production feature was introduced.

### Decision ID: DD-070

- **Problem:** Energy comparison needed more than the previous one-movement
  demonstration.
- **Selected approach:** Compare PickerRobot and EcoRobot on identical 20-move,
  no-charge, no-fault small-order workloads from 100 battery.
- **Evidence status:** PickerRobot consumed 20 points; EcoRobot consumed 10.0
  points; both delivered at tick 21 and terminated at tick 22. The measured
  modelled reduction was 50.0%. This is not a real-world energy claim.

### Decision ID: DD-071

- **Problem:** Fault tolerance, charging contention and deadlock behaviour
  required integrated evidence under controlled workloads.
- **Selected approach:** Compare random fault probabilities 0.0, 0.02, 0.05
  and 0.10 using the same 20×20/8-robot/25-order workload and seed; rerun the
  existing recoverable and unresolvable deadlock scenarios; use one limited
  charging dock with three low-battery robots.
- **Evidence status:** Fault counts were 0, 19, 42 and 86 respectively;
  recoveries were 0, 18, 41 and 83. The recoverable deadlock resolved and
  delivered both orders; the unresolvable scenario terminated explicitly with
  both orders undelivered. Charging contention completed two charging cycles,
  released dock reservations and reached its maximum-tick boundary with one of
  two orders delivered.

## Phase 15D UML corrections

UML files remain unchanged. Manual documentation may show the benchmark/evidence
boundary as an evaluation artefact, but it should not add benchmark classes to
the production domain model. Existing manual corrections for EcoRobot,
RandomFaultConfiguration, retained routes, scheduled/random faults and
fractional battery remain applicable. Phase 15E was not started.

## Phase 15E final compliance evidence

Phase 15E performed requirements traceability, stress-outcome diagnostics,
statistics reconciliation, README command validation, code-quality review and
manual UML comparison. The original assignment brief was not available at
`docs/assignment_brief.pdf`, so brief-specific compliance is explicitly marked
unverified where appropriate. No UML files or Git metadata were modified.

### Decision ID: DD-072

- **Problem:** The 30×30 stress result stopped with six undelivered orders and
  required a distinction between unreachable work and bounded congestion.
- **Selected approach:** Re-run the preserved scenario, inspect order/robot
  states and wait-for occupancy, then run a diagnostic copy with a 300-tick
  horizon without changing the original evidence.
- **Evidence status:** At 100 ticks, 14/20 were delivered; five orders were
  assigned but not complete and one was in progress. At 300 ticks, 19/20 were
  delivered. The remaining work was blocked by live occupancy/congestion, not
  loader-reported unreachable destinations.

### Decision ID: DD-073

- **Problem:** One-dock charging contention delivered only one of two orders.
- **Finding:** The charged EcoRobot remained physically on the only dock cell;
  the waiting forklift could not reserve that occupied cell and remained in
  `WAITING`, leaving the second order pending. Extending the horizon to 300
  ticks did not change that state.
- **Decision:** Record this as a known charging-contention limitation in the
  final compliance documents. No unrequested dock-departure policy was added
  during the verification-only phase.

### Decision ID: DD-074

- **Problem:** Final documentation and CLI examples contained stale Phase 1
  instructions and the CLI had minor unused code.
- **Selected approach:** Remove the unused `asdict` import and unused
  `statistics` local from `__main__.py`; update README execution examples to
  the required `--scenario` command and verify log/summary creation.
- **Evidence status:** README commands executed successfully and produced the
  expected JSON summary and JSONL log. All 306 tests remained passing.

### Decision ID: DD-075

- **Problem:** Releasing a charging reservation did not move the charged robot
  off the dock cell, so a waiting robot could never acquire the only dock.
- **Selected approach:** Add one explicit `MovementCoordinator` departure
  operation. After charging completion, `SimulationEngine` invokes it only
  when another live robot requires charging. The coordinator selects the first
  legal four-directional neighbour, applies existing reservation, restriction,
  fault and battery rules, and otherwise leaves the robot safely waiting.
- **Evidence:** The preserved pre-correction workload delivered 1/2 orders at
  the 100-tick bound. The corrected deterministic run delivered 2/2 in 29
  ticks with departures at ticks 3 and 9. Eight focused Phase 15F tests and
  all 314 regression tests passed. The original evidence was retained.

### Decision ID: DD-076

- **Problem:** The three existing Draw.io diagrams contain historical names,
  incomplete classes and generic messages that do not exactly match the frozen
  Phase 15F implementation.
- **Decision:** Keep all original UML files unchanged and produce manual
  correction guides for the class, state-machine and sequence diagrams. The
  guides use exact source signatures, supported relationships and the final
  charging-dock departure operation; they do not redesign production code.
- **Evidence:** Inspected the three editable `.drawio` files and all final
  production modules. No exported diagram images or local assignment brief
  were present. The 314-test and compilation baseline remains the required
  software-freeze validation.

### Decision ID: DD-077

- **Problem:** Phase 16 required the verified UML corrections to be applied
  while preserving the original Draw.io files.
- **Decision:** Create three revised editable files in `diagram/final/` with
  the exact frozen class, state and sequence design. Original diagrams remain
  historical evidence. No production code was changed.
- **Evidence:** Python XML parsing validated all three files, with 35, 33 and
  20 cells respectively, unique IDs and no invalid parent/source/target
  references. The frozen baseline remains 314 passing tests and successful
  compilation. Visual rendering/export remains manual because no local Draw.io
  renderer was available.

