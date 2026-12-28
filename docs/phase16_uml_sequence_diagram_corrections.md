# Phase 16: sequence-diagram correction guide

Source diagram: `diagram/sequencediagram.drawio`. The current participants are
`SimulationEngine`, `Robot`, `MovementCoordinator` and `RoutePlanner`, which
are appropriate, but the messages `move_to`, `check reservation`,
`Reserve cell`, `request_alternative` and `Task updated` are not exact source
operations. The diagram should use the following actual synchronous sequence.

## Lifelines

Retain `SimulationEngine`, `Robot` (a concrete subclass at runtime),
`MovementCoordinator`, `RoutePlanner` and add `Warehouse/Grid` only if the
diagram has room to show planner validation. `IterativePlanner` may replace
the generic planner lifeline because `SimulationEngine` constructs an
`IterativePlanner`; `RecursivePlanner` is an alternative implementation used
by direct planner clients, not a participant in every engine tick.

## Chronological message table

| # | Sender -> receiver | Exact message / result |
| --- | --- | --- |
| 1 | `SimulationEngine -> Robot` | `perform_task(coordinator, order_manager, tick) -> bool` |
| 2 | `Robot -> MovementCoordinator` | `request_move(robot_id, destination, allow_alternative=True) -> bool` |
| 3 | `MovementCoordinator -> MovementCoordinator` | Canonicalise destination; clear last conflict/alternative; test adjacency |
| 4 | Coordinator -> Coordinator | `reserve_move(robot_id, destination) -> bool` checks layer occupancy, reservations, adjacency, robot restriction and battery |
| 5 | Coordinator -> Coordinator | On reservation success, `execute_move(robot_id, destination) -> bool` updates position, consumes energy, clears wait state and reservation |
| 6 | Coordinator -> Robot | Return `True` for approved movement, or `False` for refusal |
| 7 | SimulationEngine -> logger | On refusal, record `movement_refused`; on position change, record `movement_approved`, `movement_completed` and any `battery_consumed` |
| 8 | Coordinator -> RoutePlanner | Only if the direct step was refused/non-adjacent and `allow_alternative=True`: `find_route(start, destination, warehouse, robot, excluded) -> list[GridCell] | None` |
| 9 | RoutePlanner -> Warehouse/Grid | `in_bounds`, `get_cell`, `get_neighbors`; planner applies `robot.can_enter` and exclusions |
| 10 | RoutePlanner -> Coordinator | Return route including canonical start and destination, or `None` |
| 11 | Coordinator -> Coordinator | Store route in `planned_routes`; choose `route[1]`; call `reserve_move` then `execute_move` |
| 12 | Coordinator -> Robot | Return `True` if the alternative one-step execution succeeds; otherwise `False` |
| 13 | SimulationEngine -> logger | Record movement/result and consume exactly one route step; later steps use retained route until invalidated |

Represent steps 4–6 as an `alt` fragment:

```text
alt [reservation and execution succeed]
    reserve_move -> execute_move -> True
else [occupied / reserved / restricted / insufficient battery]
    record conflict/wait -> False
    opt [allow_alternative]
        find_route(..., excluded) -> route | None
        alt [route exists and next reservation succeeds]
            reserve_move(next_step) -> execute_move(next_step) -> True
        else
            return False
```

## Charging-departure insertion

The final charging correction is a separate optional interaction after
`charge_tick(robot_id) -> bool` returns complete:

```text
SimulationEngine -> MovementCoordinator: depart_charging_dock(robot_id, dock_location) -> bool
MovementCoordinator -> Grid: get_neighbors(robot.position) -> list[GridCell]
MovementCoordinator -> Robot: can_enter(neighbour) -> bool
MovementCoordinator -> MovementCoordinator: reserve_move(...) -> bool
MovementCoordinator -> MovementCoordinator: execute_move(...) -> bool
MovementCoordinator -> SimulationEngine: True | False
```

The guard is “another live robot requires charging”; the false branch leaves
the robot at the dock. The engine’s `_charging_departures` set prevents the
robot from performing a second task movement in the same tick. Do not draw a
teleport, an invented `move_to()` method, or a new RobotStatus state.

Priority: replacing nonexistent messages and showing the real refusal/
alternative-route call order are mandatory. Activation-bar styling, return
arrow labels and a compact `alt` fragment are recommended presentation
improvements.
