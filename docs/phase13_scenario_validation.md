# Phase 13 scenario validation

Executed from the project root with Python 3.11.9 using the standard-library
loader and `SimulationEngine`. Each scenario was run twice with its configured
seed; the two event-log byte sequences were equal. `orders` is delivered/total.

| Scenario | Ticks | Orders | Faults | Recovered | Deadlocks detected/resolved/unresolved | Charging | Scans | Termination |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `basic_warehouse.json` | 4 | 1/1 | 0 | 0 | 0/0/0 | 0 | 0 | `all_orders_delivered` |
| `fault_recovery.json` | 2 | 0/1 | 1 | 0 | 0/0/0 | 0 | 0 | `no_eligible_robot` |
| `fault_recovery_success.json` | 5 | 1/1 | 1 | 1 | 0/0/0 | 0 | 0 | `all_orders_delivered` |
| `ground_air_layers.json` | 1 | 0/0 | 0 | 0 | 0/0/0 | 0 | 1 | `all_orders_delivered` |
| `larger_warehouse.json` | 4 | 1/1 | 0 | 0 | 0/0/0 | 0 | 0 | `all_orders_delivered` |
| `low_battery_charging.json` | 8 | 0/0 | 0 | 0 | 0/0/0 | 1 | 0 | `all_orders_delivered` |
| `movement_restrictions.json` | 5 | 1/1 | 0 | 0 | 0/0/0 | 0 | 0 | `all_orders_delivered` |
| `multiple_robots_orders.json` | 6 | 2/2 | 0 | 0 | 0/0/0 | 0 | 0 | `all_orders_delivered` |
| `recoverable_deadlock.json` | 7 | 2/2 | 0 | 0 | 1/1/0 | 0 | 0 | `all_orders_delivered` |
| `unresolvable_deadlock.json` | 2 | 0/2 | 0 | 0 | 1/0/1 | 0 | 0 | `unresolvable_deadlock` |

The scheduled-fault sample deliberately preserves a faulted robot and reports
`no_eligible_robot`; automatic recovery is not invented. Explicit recovery is
available through `SimulationEngine.recover_robot()` and remains covered by
the fault-recovery tests. The additional `fault_recovery_success.json` scenario
demonstrates assignment, tick-1 faulting, requeueing of the original Order
object, explicit recovery, reassignment and successful delivery. The
recoverable deadlock fixture now contains two
orders whose deliveries require a head-on swap, while the unresolvable fixture
has no safe yield cell.

The exact commands used were:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m coverage erase
.\.venv\Scripts\python.exe -m coverage run --branch --source=warehouse_sim -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m coverage report -m
```

The suite ran 263 tests successfully. Source-scoped branch coverage was 89%.
