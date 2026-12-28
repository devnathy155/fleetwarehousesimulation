# Phase 15E UML correction checklist

The three Draw.io files were inspected but not modified. The following exact
corrections should be applied manually in Phase 16.

## Class diagram: `diagram/warehousesimulationclassDiagram.drawio`

- Replace the `SimulationEngine` fields `tick`, `seed`, `warehouse`,
  `robots`, `order_manager: MovementCoordinator` and misspelled logger fields
  with the actual composition: protected `_scenario: Scenario`, robot tuple,
  `OrderManager`, `MovementCoordinator`, `SimulationLogger`, `IterativePlanner`,
  effective seed/RNG and tick/fault/deadlock counters. Public methods are
  `__init__(scenario: Scenario, logger: SimulationLogger | None = None)`,
  `run() -> SimulationStatistics`, `step() -> bool`, and the documented
  properties such as `statistics`, `current_tick`, `terminated` and
  `effective_seed`.
- Replace `execute_tick()` and `generate_summary()` with `step()` and the
  separate class method `SimulationReport.from_engine(engine)`.
- Add `SimulationStatistics` and its actual fields, including
  `scheduled_faults`, `random_faults`, scan counters and termination reason.
- Change `ScenarioLoader.load()` to
  `load(path: str | Path) -> Scenario` and add
  `from_mapping(data: Any, *, source: str = "scenario") -> Scenario`.
  Remove the diagram's non-existent `createwarehouse`, `create_robots` and
  `create_orders` public methods.
- Add `Scenario`, `FaultConfiguration`, `RecoveryConfiguration` and
  `RandomFaultConfiguration` dataclasses and their validated relationships.
- Correct `Grid` storage to protected mapping keyed by `tuple[int, int]` and
  show `get_cell(x: int, y: int) -> GridCell`,
  `get_neighbors(cell: GridCell) -> list[GridCell]` and
  `in_bounds(x: int, y: int) -> bool`.
- Correct `GridCell` to immutable `x: int`, `y: int`, `cell_type: CellType`.
  Remove the obsolete `cell_route: Cell` attribute.
- Correct `Order` fields to include `delivery`, `load_size`, status and tick /
  ownership fields; methods are `assign`, `start`, `complete`, `requeue` with
  their actual tick/robot arguments.
- Correct `OrderManager` association to `Warehouse` and `list[Robot]`, and
  show `select_robot(order: Order) -> Robot | None`, `assign_order`,
  `release_order` and `recover_robot_for_charging`.
- Add `Warehouse(grid: Grid, docks: list[ChargingDock])`, immutable dock
  access snapshots, and its `get_cell`, `get_charging_docks` and
  `get_available_docks` methods.
- Correct `ChargingDock` to own one immutable `GridCell` location and protected
  reservation owner, with `reserve(robot_id: str)` and
  `release(robot_id: str)`.
- Replace `VariantRobot` with `EcoRobot`; keep `PickerRobot`, `ForkliftRobot`
  and `DroneScanner` as concrete subclasses of abstract `Robot`.
- Show actual abstract operations:
  `perform_task(...)`, `can_enter(cell: GridCell) -> bool`,
  `can_carry(load_size: LoadSize) -> bool` and `get_type() -> str`.
- Add EcoRobot's `DEFAULT_MOVEMENT_ENERGY_COST = 0.5` and small-load
  capability. Add DroneScanner's `scan_range: int` and `scan_area`.
- Correct collection types and multiplicities: `Warehouse` has one `Grid` and
  one-or-more `ChargingDock` objects; `Scenario` aggregates a Warehouse,
  robots, orders and coordinator; `OrderManager` owns queue/completed views;
  `MovementCoordinator` registers many robots.
- Show `MovementCoordinator` as the authority for occupancy, reservations,
  charging reservations, retained routes, wait-for state, fault state and
  deadlock counters. Its relevant public signatures include
  `reserve_move`, `execute_move`, `request_move`, `request_charging`,
  `advance_charging_travel`, `start_charging`, `charge_tick`,
  `report_fault`, `recover_from_fault`, `detect_deadlock` and
  `resolve_deadlock`.
- Show `MappingProxyType` / tuple snapshots as read-only access, not mutable
  public collections.

## State machine: `diagram/stateMachineDiagram.drawio`

- Retain the actual states from `RobotStatus`: `IDLE`, `PICKING`,
  `DELIVERING`, `WAITING`, `SEEKING_CHARGE`, `CHARGING` and `FAULTED`.
- Add labels for assignment (`Robot.assign_order`), package pickup,
  delivery completion, low-battery detection, dock reservation, dock arrival,
  charging completion, fault detection and explicit recovery.
- Show movement refusal as a self/retained-state outcome; it does not imply a
  teleport or an automatic state reset.
- Show `PICKING -> DELIVERING` only after pickup and
  `DELIVERING -> IDLE` only after `OrderManager.mark_delivered` releases the
  owner.
- Show low battery from an active task requeues the order before
  `SEEKING_CHARGE`; show `SEEKING_CHARGE -> CHARGING` only at the owned dock.
- Show `CHARGING -> IDLE` only after the charging tick reaches the battery cap
  and releases the dock.
- Show `FAULTED -> IDLE` or `FAULTED -> WAITING` only through
  `recover_from_fault`, depending on the battery threshold; fault detection
  does not change physical position.
- Show deadlock yielding and alternative routing as coordinator-controlled
  movement outcomes, not new robot states.

## Sequence diagram: `diagram/sequencediagram.drawio`

- Replace generic `move_to(new_cell)` with the actual sequence:
  Robot task -> `MovementCoordinator.request_move` -> route planner ->
  `reserve_move` -> `execute_move` -> robot position/energy update -> logger.
- Show refusal branch returning `False`, recording a conflict/wait edge, then
  alternative route calculation where allowed.
- Add order flow: CLI -> `ScenarioLoader.load` -> `SimulationEngine.run` /
  `step` -> `OrderManager.assign_order` -> Robot task ->
  `OrderManager.mark_delivered` -> `SimulationReport.from_engine`.
- Add charging flow: low-battery detection -> dock selection/reservation ->
  one-step travel -> `start_charging` -> `charge_tick` -> dock release.
- Add scheduled and random fault branches, including order requeue and
  configured recovery tick.
- Add deadlock flow: wait-for cycle -> `detect_deadlock` -> `resolve_deadlock`
  -> safe yield/replan or explicit unresolved termination.
- Show `SimulationLogger.record` on every tick/event and the final report/log
  writes from the CLI.
- Show coordinator approval as the gate before every physical movement and
  retain the deterministic left/right/up/down route-planner contract.

## Phase 15F additions

- Add `MovementCoordinator.depart_charging_dock(robot_id, dock_location) -> bool`
  and show that it uses normal reservation and movement authorization.
- Show `SimulationEngine` invoking departure after charging completion only when
  another live robot needs a dock, with a safe-wait branch when no neighbour is
  legal.
- Show `CHARGING -> IDLE` followed by an optional one-step physical departure,
  retaining dock ownership and release semantics. Include deterministic
  neighbour selection, occupancy/restriction checks, battery consumption and
  the one-movement-per-tick guard.

These are manual corrections; no UML file was modified.
