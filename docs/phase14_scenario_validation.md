# Phase 14 scenario validation

Executed with Python 3.11.9 and the project CLI/engine. The effective seed is
shown separately from behaviour because the current engine does not use random
decisions.

| Scenario | Purpose | Seed | Ticks | Orders | Movement/fault/charge/scan result | Termination |
|---|---|---:|---:|---:|---|---|
| `eco_robot_basic.json` | EcoRobot small delivery | 11 | 4 | 1/1 | 2 moves, 1.0 battery consumed | `all_orders_delivered` |
| `eco_robot_energy_comparison.json` | Equivalent Eco/Picker work | 12 | 3 | 2/2 | Picker 1.0, Eco 0.5 battery; 1 move each | `all_orders_delivered` |
| `personalised_tie_break.json` | Equal distance, higher battery | 13 | 4 | 1/1 | `eco-high` selected; 2 moves | `all_orders_delivered` |
| `eco_robot_mixed_fleet.json` | Four robot types | 42 override | 3 | 2/2 | Eco/Forklift delivery, 3 drone scans | `all_orders_delivered` |
| `eco_robot_charging.json` | Charging then task | 15 | 12 | 1/1 | 1 charging event, 2 task moves | `all_orders_delivered` |
| `eco_robot_fault_recovery.json` | Scheduled fault recovery | 16 | 5 | 1/1 | 1 fault, 1 recovery, requeue/reassignment | `all_orders_delivered` |
| `fault_recovery.json` | Permanent fault regression | 6 | 2 | 0/1 | 1 fault, 0 recoveries | `no_eligible_robot` |

The mixed-fleet CLI command was executed as:

```powershell
.\.venv\Scripts\python.exe -m warehouse_sim --scenario scenarios/eco_robot_mixed_fleet.json --seed 42 --log logs/eco_mixed_fleet.log --summary logs/eco_mixed_fleet.json
```

The report recorded four final robot types, 2/2 delivered orders,
`effective_seed: 42`, 3 drone scans and `all_orders_delivered`.

## Threshold and recovery checks

EcoRobot battery exactly at 20% does not seek charging; 19.5% does. A move
requires sufficient energy independently of that threshold. Scheduled recovery
is explicit, non-interactive and only recovers a robot at the configured tick.
Permanent faults remain faulted.
