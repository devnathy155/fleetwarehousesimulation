# Phase 15A route stability

## Reproduction before the correction

The issue was reproduced from the EcoRobot charging layout by changing the
post-charge pickup to `(2,1)`, delivery to `(1,1)` and limiting the run to 12
ticks. The robot started its task at `(0,0)` after charging. The existing
coordinator recalculated a DFS route on every tick. The observed movement
sequence was:

`(1,0) -> (0,0) -> (1,0) -> (0,0)`

It made four movements, consumed 2.0 battery units, delivered zero orders and
terminated with `maximum_ticks_reached`. The repetition was not necessary for
obstacle avoidance; the warehouse was open.

## Root cause

The RecursivePlanner and IterativePlanner contracts were not the defect. Both
remain deterministic DFS planners and continue to pass their comparison and
benchmark tests. `MovementCoordinator.request_move()` discarded the calculated
route after selecting one step. The next tick therefore started a new DFS from
the new position, and deterministic neighbour order repeatedly selected a
branch leading back toward the previous cell.

## Correction

MovementCoordinator now retains a protected route per robot. A route is stored
after planning, the next adjacent step is authorised normally, and successful
movement consumes the first route cell while retaining the remainder. Replanning
occurs when the route is absent, its current cell no longer matches, its target
changes, a cell becomes invalid for the robot, or movement reservation fails.

The route collection is exposed only through a read-only mapping snapshot.
Explicit invalidation is applied when a robot is assigned a new order, requests
charging, faults, recovers, or performs a deadlock-yielding movement. Destination
changes are also detected by route-target comparison.

## Before and after

| Case | Ticks | Moves | Positions | Battery consumed | Orders | Termination |
|---|---:|---:|---|---:|---:|---|
| Before, reproduced layout | 12 | 4 | `(1,0),(0,0),(1,0),(0,0)` | 2.0 | 0/1 | `maximum_ticks_reached` |
| After, `route_oscillation_regression.json` | 14 | 4 task moves | `(1,0),(2,0),(2,1),(1,1)` | 3.5 total including charging travel | 1/1 | `all_orders_delivered` |

The corrected scenario had zero repeated movement positions. Its total battery
events include charging travel and the order task, so the movement sequence is
the direct comparison for navigation progress.

## Safety and regression evidence

The correction retains central reservation approval, adjacent movement,
occupancy checks, ground/air separation, robot-specific restrictions and
battery consumption after successful execution. Existing recoverable and
unresolvable deadlock scenarios still produced their prior outcomes. All
existing scenarios ran without runtime errors.

The final suite ran 286 tests successfully. Source-scoped branch coverage was
89%; `simulation.py` was 90% and `movement_coordinator.py` was 86%. Compilation
with `python -m compileall warehouse_sim` succeeded.

## Determinism

Two executions of `route_oscillation_regression.json` produced identical event
bytes, movement sequences, final state and termination. The route-regression
log SHA-256 was
`bd424f09acf621a557c1b9ec73bfef1b552ba820f038e25cb202a178174970f5`.
The second execution produced the same hash.

## UML and limitations

The UML files were not modified. The route sequence should manually show a
retained route, one-step reservation/execution, route-step consumption and
replanning after invalidation. Recursive and iterative DFS remain required
public strategies and were not replaced by BFS or A*.

The existing DFS planner can still produce a non-shortest route; Phase 15A
corrects repeated replanning oscillation, not route optimality. Dynamic
obstacles can still force controlled replanning when a reservation is refused.
