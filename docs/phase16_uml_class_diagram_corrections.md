# Phase 16: class-diagram correction guide

## Scope and evidence

This is a manual correction guide. The editable source is
`diagram/warehousesimulationclassDiagram.drawio`; no UML file was modified.
There are no exported diagram images in `diagram/`. The inventory below was
checked against the final Python source, not against an earlier plan.

## Required class inventory

Use these exact class names. `Robot` and `RoutePlanner` are abstract classes;
the four concrete robot classes inherit from `Robot`, and both planner classes
inherit from `RoutePlanner`. `CellType`, `RobotStatus`, `OrderStatus` and
`LoadSize` are enumerations. `ScenarioValidationError` is a `ValueError`
subclass. `FaultConfiguration`, `RecoveryConfiguration`,
`RandomFaultConfiguration` and `Scenario` are frozen, slotted dataclasses.

### Value objects and environment

| Class | Exact attributes / members | Public operations |
| --- | --- | --- |
| `GridCell` | frozen fields `x: int`, `y: int`, `cell_type: CellType` | `get_position() -> tuple[int, int]`, `is_walkable() -> bool` |
| `Grid` | `_width: int`, `_height: int`, `_cells: MappingProxyType` | `width -> int`, `height -> int`, `in_bounds(x: int, y: int) -> bool`, `get_cell(x: int, y: int) -> GridCell`, `get_neighbors(cell: GridCell) -> list[GridCell]` |
| `ChargingDock` | `_location: GridCell`, `_reserved_by: str \| None` | `location -> GridCell`, `reserved_by -> str \| None`, `is_available() -> bool`, `reserve(robot_id: str) -> None`, `release(robot_id: str) -> None` |
| `Warehouse` | `_grid: Grid`, `_docks: tuple[ChargingDock, ...]` | `grid -> Grid`, `docks -> tuple[ChargingDock, ...]`, `get_cell(x: int, y: int) -> GridCell`, `get_charging_docks() -> tuple[ChargingDock, ...]`, `get_available_docks() -> tuple[ChargingDock, ...]` |

Replace the current Grid text `Gird cell` with `cells: Mapping[(int, int),
GridCell]` or, for readability, `width: int`, `height: int`, and
`cells: read-only mapping`. Do not show `cell_route`; it is not implemented.
Show `GridCell` as immutable and `Grid` as owning its validated cell
collection. The `Warehouse` to `Grid` relationship is composition because the
Warehouse stores the environment grid supplied as part of its construction;
the `Warehouse` to `ChargingDock` relationship is aggregation/association,
not a claim that docks are created by the Warehouse.

### Robots

`Robot` constructor:

```text
Robot(robot_id: str, position: GridCell, battery: int | float,
      movement_layer: str, current_order: Order | None = None,
      state: RobotStatus = RobotStatus.IDLE,
      low_battery_threshold: int | float = 20,
      movement_energy_cost: int | float = 1,
      charging_rate: int | float = 25) -> None
```

Show protected state with a single leading underscore or a note
“Python protected-by-convention”; do not label it public. Replace the stale
`Battery_THRESHOLD` with `MAX_BATTERY_LEVEL = 100`,
`DEFAULT_LOW_BATTERY_THRESHOLD = 20`, `DEFAULT_MOVEMENT_ENERGY_COST = 1`,
and `DEFAULT_CHARGING_RATE = 25`. Public read-only properties are
`robot_id -> str`, `position -> GridCell`, `battery -> int`,
`state -> RobotStatus`, `movement_layer -> str`, `current_order -> Order | None`,
`low_battery_threshold -> int | float`, `movement_energy_cost -> int | float`,
`charging_rate -> int | float`, and `requires_charging -> bool`.

Public/abstract operations are:

```text
assign_order(order: Order, assignment_tick: int = 0) -> None
start_order(order: Order, start_tick: int = 0) -> None
complete_order(order: Order, completion_tick: int = 0) -> None
requeue_order(order: Order) -> None
perform_task(...) -> None          [abstract contract]
can_enter(cell: GridCell) -> bool  [abstract]
can_carry(load_size: LoadSize) -> bool [abstract]
get_type() -> str                  [abstract]
```

Use the concrete signatures below rather than the old untyped methods:

| Class | Exact class members and operations |
| --- | --- |
| `PickerRobot` | `MOVEMENT_LAYER = 'ground'`, `MAX_LOAD_SIZE = LoadSize.SMALL`; `max_load -> LoadSize`; `perform_task(coordinator=None, order_manager=None, tick: int = 0) -> bool`; `can_enter(cell: GridCell) -> bool`; `can_carry(load_size: LoadSize) -> bool`; `get_type() -> str` |
| `ForkliftRobot` | `MOVEMENT_LAYER = 'ground'`, `MAX_LOAD_SIZE = LoadSize.LARGE`, `ALLOW_NARROW = False`; `max_load -> LoadSize`; `allow_narrow -> bool`; same typed task/capability operations as PickerRobot; `can_enter` rejects `NARROW_AISLE` |
| `DroneScanner` | `MOVEMENT_LAYER = 'air'`; `scan_range -> int`; `perform_task(warehouse: Warehouse) -> tuple[GridCell, ...]`; `can_enter`, `can_carry`, `scan_area(warehouse: Warehouse) -> tuple[GridCell, ...]`, `get_type` |
| `EcoRobot` | `MOVEMENT_LAYER = 'ground'`; `DEFAULT_MOVEMENT_ENERGY_COST = 0.5`; `max_load -> LoadSize`; same typed task/capability operations as PickerRobot; fractional energy is consumed by the inherited movement path |

Delete the `VariantRobot` class box. It does not exist. Personalised
tie-breaking is implemented in `OrderManager.select_robot(order: Order) ->
Robot | None`, using the project’s distance/battery/identifier ordering; do not
draw a separate tie-break class.

### Orders and coordination

| Class | Exact attributes / operations to show |
| --- | --- |
| `Order` | `_order_id: str`, `_pickup: GridCell`, `_delivery: GridCell`, `_load_size: LoadSize`, `_status: OrderStatus`, `_assigned_robot_id: str | None`, `_created_tick: int`, `_assigned_tick: int | None`, `_started_tick: int | None`, `_completed_tick: int | None`; read-only properties for each; `assign(robot_id: str, assignment_tick: int) -> None`, `start(start_tick: int) -> None`, `complete(completion_tick: int) -> None`, `requeue() -> None` |
| `OrderManager` | owns registered orders and pending/completed collections; `add_order`, `get_order`, `get_next_order`, `get_assigned_orders`, `get_in_progress_orders`, `select_robot`, `assign_order`, `start_order`, `mark_delivered`, `release_order`, `recover_robot_for_charging` with the typed signatures in `warehouse_sim/order_manager.py` |
| `MovementCoordinator` | constructor `(warehouse: Warehouse, robots: list[Robot] | None = None, route_planner: RoutePlanner | None = None)`; read-only snapshots for occupancy, reservations, routes, charging reservations, waits, fault reasons and deadlock status; movement, charging, fault and deadlock operations listed in the relationship guide |

The coordinator’s final correction must be represented exactly as:

```text
depart_charging_dock(robot_id: str, dock_location: GridCell) -> bool
```

It selects the first legal geometric neighbour in Grid order and calls the
normal reservation/execution path; it does not teleport the robot. Also show
`planned_routes: read-only mapping`, `invalidate_route(robot_id: str) -> None`,
route-step consumption and alternative routing as coordinator responsibilities.

### Loading, simulation and reporting

| Class | Exact correction |
| --- | --- |
| `FaultConfiguration` | frozen fields `robot_id: str`, `tick: int`, `reason: str` |
| `RecoveryConfiguration` | frozen fields `robot_id: str`, `tick: int` |
| `RandomFaultConfiguration` | frozen fields `probability: float = 0.0`, `recovery_ticks: int | None = None` |
| `Scenario` | frozen fields `name`, `warehouse`, `robots: tuple[Robot, ...]`, `orders: tuple[Order, ...]`, `order_manager`, `movement_coordinator`, `random_seed: int | None`, `max_ticks: int`, `faults`, `recoveries`, `random_faults` |
| `ScenarioLoader` | `DEFAULT_MAX_TICKS = 100`; `load(path: str | Path) -> Scenario`; `from_mapping(data: Any, *, source: str = 'scenario') -> Scenario`; private validation/construction helpers |
| `SimulationEngine` | owns a `Scenario`, seeded `random.Random`, tick counters, scheduled/random fault state, planner, logger and charging-departure guard; public `run() -> SimulationStatistics`, `step() -> bool`, `recover_robot(robot_id: str) -> None` and read-only properties |
| `SimulationStatistics` | frozen fields: scenario name, tick/order counts, fault/deadlock/charging counters, scan counters and `termination_reason: str | None` |
| `SimulationEvent` | frozen `tick: int`, `name: str`, `details: tuple[tuple[str, Any], ...]`; `as_dict() -> dict[str, Any]` |
| `SimulationLogger` | `events -> tuple[SimulationEvent, ...]`, `record(tick: int, name: str, **details) -> SimulationEvent`, `lines`, `to_bytes`, `write` |
| `SimulationReport` | read-only `summary -> MappingProxyType`, `to_dict`, `to_bytes`, `write`, `from_engine` |

## Relationship corrections

- General references to a `Robot` should be associations/dependencies, not
  composition. `MovementCoordinator` registers robots and stores occupancy
  keyed by robot/layer; it does not construct their lifecycle.
- `OrderManager` manages order lifecycle and references robots; it does not
  inherit from Robot and does not own robot construction.
- `ScenarioLoader` is a dependency/factory for domain construction, not a
  persistent owner of the constructed objects.
- `SimulationEngine` orchestrates a Scenario and collaborates with its manager,
  coordinator, planner and logger. Its seeded RNG is an implementation detail
  owned by the engine, not a separate domain class.

Priority: all stale names/signatures and the nonexistent `VariantRobot` are
mandatory accuracy corrections. Font/layout and optional visibility of private
helpers are presentation choices after the mandatory inventory is corrected.

## Constructor and helper appendix

Use these constructor signatures when the student chooses to show them:

```text
GridCell(x: int, y: int, cell_type: CellType)
Grid(width: int, height: int, cells: list[GridCell]) -> None
ChargingDock(location: GridCell) -> None
Warehouse(grid: Grid, docks: list[ChargingDock]) -> None
Order(order_id: str, pickup: GridCell, delivery: GridCell,
      load_size: LoadSize, created_tick: int) -> None
OrderManager(warehouse: Warehouse, robots: list[Robot]) -> None
PickerRobot(robot_id: str, position: GridCell, battery: int | float,
            current_order: Order | None = None, state: RobotStatus = IDLE,
            low_battery_threshold: int | float = 20,
            movement_energy_cost: int | float = 1,
            charging_rate: int | float = 25) -> None
ForkliftRobot(...same typed base parameters...) -> None
DroneScanner(robot_id: str, position: GridCell, battery: int | float,
             scan_range: int, current_order: object | None = None,
             state: RobotStatus = IDLE, low_battery_threshold: int | float = 20,
             movement_energy_cost: int | float = 1,
             charging_rate: int | float = 25) -> None
EcoRobot(...same typed base parameters...) -> None
```

The concrete robot defaults should be copied from their source files if the
student displays defaults in Draw.io. Protected/private helper operations are
not public UML API, but if shown, use these actual names: `Robot` has
`_validate_battery_configuration`, `_can_consume_movement_energy`,
`_consume_movement_energy`, `_set_state`, `_begin_charging`,
`_apply_charging_tick`, `_perform_order_step` and
`_apply_authorized_position`; `MovementCoordinator` has `_attempt_yield`,
`_replan_cycle_requests`, `_record_wait`, `_clear_wait`,
`_clear_waiters_for`, `_remove_robot_reservations`, `_find_deadlock_cycle`,
`_occupied_coordinates`, `_shortest_route_to_dock`, `_canonical_destination`,
`_is_adjacent` and `_key`; `ScenarioLoader` has its `_validate_*`, `_make_*`,
`_required`, `_coordinate*`, `_identifier`, numeric validators and `_error`
helpers. Python source uses single-underscore convention; no genuinely
name-mangled double-underscore private members are present.
