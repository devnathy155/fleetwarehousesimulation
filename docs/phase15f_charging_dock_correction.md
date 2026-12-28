# Phase 15F charging-dock occupancy correction

## Scope

Phase 15F corrects the physical occupancy gap identified in the preserved
Phase 15D/15E one-dock contention experiment. It does not add navigation,
battery charging, fault recovery, or Phase 16 UML work.

## Root cause

`ChargingDock.release()` removed the reservation, but the charged robot still
occupied the dock cell in `MovementCoordinator`. The next robot therefore
could not reserve the cell or reach the dock. The original experiment reached
its 100-tick bound with one of two orders delivered; the waiting forklift
remained at `(3, 0)` in `WAITING` while the EcoRobot remained at `(0, 0)`.

## Correction

`MovementCoordinator.depart_charging_dock()` is the single controlled
departure operation. After a robot completes charging and releases its dock,
`SimulationEngine` calls it only when another live robot requires charging.
The coordinator verifies the robot is idle and at the dock, invalidates stale
routing, examines neighbours in deterministic Grid order, rejects occupied,
reserved, restricted or faulted destinations, and uses the normal reservation,
movement and battery-consumption path. If no legal adjacent cell exists, the
robot remains safely at the dock. A successful departure is recorded once and
the robot is excluded from further task movement in that tick.

## Evidence

| Check | Before | After |
| --- | --- | --- |
| Contention workload | 1/2 orders, max-tick termination | 2/2 orders, all-orders-delivered |
| Simulation duration | 100 ticks | 29 ticks |
| Dock departures | 0 | 2, at ticks 3 and 9 |
| Deadlocks | 1 detected/resolved | 0 detected |
| Waiting forklift | Waiting at `(3, 0)` | Delivered; final `(1, 1)` |
| Charged EcoRobot | Remained on `(0, 0)` | Departed to `(1, 0)` |

Original evidence is preserved in `evidence/phase15f/charging_contention_before.json`.
The corrected run is in `evidence/phase15f/charging_contention_after.json`.
Two separate seed-902 processes produced SHA-256
`06f466bd8a9d65d363e6c074162d61e219a4b8867a234f883976933b864759b7`.
Representative runs are in `evidence/phase15f/representative_runs.json`.

## Validation and limitation

`tests/test_phase15f_charging_departure.py` covers successful departure,
determinism, one movement per tick, wrong location, faulted robots, forklift
restrictions, occupied cells, and reserved cells. The complete suite ran 314
tests, all passing; `compileall` also passed. Production coverage is 95%
statements, 88% branch transitions and 93% combined.

The policy chooses the first legal geometric neighbour. It does not solve
general congestion or guarantee completion of every large workload within a
fixed horizon. If all adjacent cells are unavailable, safe waiting is
intentional and deterministic.
