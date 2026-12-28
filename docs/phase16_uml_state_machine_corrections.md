# Phase 16: state-machine correction guide

Source diagram: `diagram/stateMachineDiagram.drawio`. The diagram already has
the seven implemented `RobotStatus` states and a start node, but several edges
are unlabeled, charging departure is absent, and the diagram does not show
requeue/fault-source/deadlock effects. Do not add a new departure state.

## Complete transition table

| Source | Trigger / guard | Action and supporting implementation | Destination |
| --- | --- | --- | --- |
| Initial | construction with default `state=IDLE` | `Robot.__init__` validates state and battery | `IDLE` |
| `IDLE` | pending order assigned and suitable | `OrderManager.assign_order` -> `Robot.assign_order`; order becomes assigned | `PICKING` |
| `PICKING` | not at pickup | `Robot._perform_order_step` calls `MovementCoordinator.request_move` | `PICKING` on success or `WAITING` on refusal/congestion |
| `PICKING` | at pickup | `Robot.start_order`; package pickup, order becomes in progress | `DELIVERING` |
| `DELIVERING` | not at delivery | `request_move`; one authorised step consumes energy and route step | `DELIVERING` or `WAITING` if refused |
| `DELIVERING` | at delivery | `OrderManager.mark_delivered`; `Robot.complete_order` releases order | `IDLE` |
| Active task | battery strictly below threshold | `MovementCoordinator.handle_low_battery`; order is requeued, dock is selected | `SEEKING_CHARGE` or `WAITING` if no dock is available |
| `WAITING` | a suitable order/dock becomes available | order assignment or charging selection | `PICKING` or `SEEKING_CHARGE` |
| `SEEKING_CHARGE` | dock reserved and route remains available | `select_charging_dock`, `advance_charging_travel` and normal movement | `SEEKING_CHARGE` until arrival |
| `SEEKING_CHARGE` | robot reaches owned dock | `MovementCoordinator.start_charging`; `Robot._begin_charging` | `CHARGING` |
| `CHARGING` | charge tick not complete | `charge_tick` applies configured charging rate | `CHARGING` |
| `CHARGING` | battery reaches 100% | release dock reservation; set robot idle | `IDLE` |
| `IDLE` after charging | another live robot requires a dock | `SimulationEngine._charging_access_needed`; `depart_charging_dock` performs at most one legal adjacent move | `IDLE` at neighbouring cell |
| `IDLE` after charging | no legal departure cell | coordinator returns `False`; no teleport or state invention | `IDLE` at dock, safely waiting physically |
| Any non-faulted operational state | scheduled or seeded random fault trigger | `SimulationEngine` calls `report_fault`; current order is requeued where applicable | `FAULTED` |
| `FAULTED` | configured recovery tick / explicit `recover_robot` | `recover_from_fault`; state depends on battery and order availability | `IDLE` or `WAITING` |
| Any waiting movement state | reservation conflict | `request_move` returns `False`, records wait edge; deadlock processing may yield/replan | same state, or `WAITING` |
| Deadlock cycle | `detect_deadlock()` true and resolution succeeds | `resolve_deadlock` yields/replans one robot | existing operational state |
| Deadlock cycle | no safe resolution | `resolve_deadlock` reports unresolved; engine terminates | simulation termination, robot states retained |

## Manual changes

1. Label the existing `IDLE -> PICKING` edge `order assigned / assign_order`.
2. Label pickup and delivery edges with the actual guards above.
3. Replace generic “Route approved” with `request_move(...) == True /
   execute_move; consume movement energy` and add a refusal self-loop or
   `WAITING` edge as appropriate.
4. Label low-battery flow with “strictly below low_battery_threshold / requeue
   current order / select dock”.
5. Add the charging path `SEEKING_CHARGE -> CHARGING -> IDLE`, including dock
   reservation, arrival and release.
6. Add an action note on `CHARGING -> IDLE`: optional
   `depart_charging_dock(robot_id, dock_location)` when another robot needs
   access; no new state is permitted.
7. Add scheduled and random fault transitions to `FAULTED`, and recovery guards
   to `IDLE` or `WAITING`.

Priority: missing guards/actions and the charging-departure effect are
mandatory accuracy corrections. Separate visual notes for deadlock yielding
and simulation termination are recommended readability improvements.
