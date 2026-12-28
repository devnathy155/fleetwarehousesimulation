# Phase 12 scenario validation evidence

The nine sample JSON scenarios were loaded and executed with
`ScenarioLoader` and `SimulationEngine` on Python 3.11.9. No scenario raised
an exception. The engine does not claim full simulation execution for a
scenario with no orders; those scenarios terminate after their initial
deterministic work is complete.

| Scenario | Seed | Ticks | Orders | Delivered | Undelivered | Faults | Deadlocks | Resolved | Charging | Termination | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `basic_warehouse.json` | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | `all_orders_delivered` | Pass |
| `fault_recovery.json` | 6 | 11 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | `all_orders_delivered` | Pass |
| `ground_air_layers.json` | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | `all_orders_delivered` | Pass |
| `larger_warehouse.json` | 9 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | `all_orders_delivered` | Pass |
| `low_battery_charging.json` | 5 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | `all_orders_delivered` | Pass |
| `movement_restrictions.json` | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | `all_orders_delivered` | Pass |
| `multiple_robots_orders.json` | 2 | 6 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | `all_orders_delivered` | Pass |
| `recoverable_deadlock.json` | 7 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | `all_orders_delivered` | Pass |
| `unresolvable_deadlock.json` | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | `all_orders_delivered` | Pass |

The recoverable and unresolvable deadlock files describe initial layouts only;
they contain no orders or movement requests, so zero deadlocks is the correct
observed result. Physical deadlock recovery itself is tested in
`tests/test_deadlock_resolution.py` and `tests/test_fault_recovery.py`.

The multiple-robot scenario is the completed delivery example: both orders
were assigned and delivered in six ticks. The low-battery scenario reached a
reserved dock, charged to 100 and recorded one completed charging event. The
fault scenario processed its scheduled fault at tick 10 and retained the
faulted robot's physical occupancy.
