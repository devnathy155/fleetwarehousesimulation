# Appendix B – Sample Execution Log

## B.1 Scenario and command

The sample uses `scenarios/eco_robot_mixed_fleet.json`. The scenario contains
one PickerRobot, one ForkliftRobot, one EcoRobot, one DroneScanner and two
orders. The scenario's seed is overridden by the requested seed 42.

The supported CLI arguments are:

| Argument | Required | Purpose |
|---|---:|---|
| `--scenario PATH` | Yes | Input scenario JSON path. |
| `--seed INTEGER` | No | Non-negative deterministic seed override. |
| `--log PATH` | No | UTF-8 JSON-lines event log path. |
| `--summary PATH` | No | UTF-8 JSON final summary path. |

Successful execution command:

```powershell
.venv\Scripts\python.exe -m warehouse_sim --scenario scenarios\eco_robot_mixed_fleet.json --seed 42 --log logs\appendix_b_eco_robot_mixed_fleet_seed42.jsonl --summary logs\appendix_b_eco_robot_mixed_fleet_seed42_summary.json
```

The command completed successfully with exit code 0. The new files are:

- `logs/appendix_b_eco_robot_mixed_fleet_seed42.jsonl`
- `logs/appendix_b_eco_robot_mixed_fleet_seed42_summary.json`

## B.2 Actual tick-stamped log extract

The following is an extract from the generated JSON-lines log. It includes the
start, assignments, movement completion and termination events.

```text
{"details":{"scenario":"eco-robot-mixed-fleet","seed":42},"event":"simulation_started","tick":0}
{"details":{"tick_number":0},"event":"tick_started","tick":0}
{"details":{"order_id":"mixed-small","robot_id":"eco-1"},"event":"order_assigned","tick":0}
{"details":{"order_id":"mixed-large","robot_id":"forklift-1"},"event":"order_assigned","tick":0}
{"details":{"robot_id":"forklift-1","target":[3,1]},"event":"movement_requested","tick":0}
{"details":{"order_id":"mixed-large","robot_id":"forklift-1"},"event":"package_picked_up","tick":0}
{"details":{"robot_id":"eco-1","target":[1,0]},"event":"movement_requested","tick":0}
{"details":{"order_id":"mixed-small","robot_id":"eco-1"},"event":"package_picked_up","tick":0}
{"details":{"cells":8,"robot_id":"drone-1"},"event":"scan_performed","tick":0}
{"details":{"robot_id":"forklift-1"},"event":"movement_approved","tick":1}
{"details":{"battery":79,"position":[2,1],"robot_id":"forklift-1"},"event":"movement_completed","tick":1}
{"details":{"amount":1,"robot_id":"forklift-1"},"event":"battery_consumed","tick":1}
{"details":{"robot_id":"eco-1"},"event":"movement_approved","tick":1}
{"details":{"battery":79.5,"position":[0,0],"robot_id":"eco-1"},"event":"movement_completed","tick":1}
{"details":{"amount":0.5,"robot_id":"eco-1"},"event":"battery_consumed","tick":1}
{"details":{"completion_tick":2,"robot_id":"forklift-1"},"event":"order_delivered","tick":2}
{"details":{"completion_tick":2,"robot_id":"eco-1"},"event":"order_delivered","tick":2}
{"details":{"reason":"all_orders_delivered"},"event":"simulation_terminated","tick":2}
```

## B.3 Actual final summary

The summary file records:

| Measure | Actual result |
|---|---|
| Total simulation ticks | 3 |
| Orders delivered | 2 of 2 |
| Faults | 0 processed; 0 recovered |
| Deadlocks resolved | 0; 0 detected |
| Average delivery time | EcoRobot 2.0; ForkliftRobot 2.0; PickerRobot null; DroneScanner null |
| Termination reason | `all_orders_delivered` |

Other recorded results are 3 drone scans, 24 scanned cells, zero charging
events, effective seed 42, and no pending or undelivered orders. Final robot
states are PickerRobot idle at `[0,1]` with battery 80, ForkliftRobot idle at
`[2,1]` with battery 79, EcoRobot idle at `[0,0]` with battery 79.5, and
DroneScanner idle at `[2,2]` with battery 77.

## B.4 Files for the final source-code ZIP

The ZIP should include the following evidence files and folders:

- `warehouse_sim/` and `tests/`;
- `scenarios/eco_robot_mixed_fleet.json`;
- `README.md` and the two appendix files;
- `logs/appendix_b_eco_robot_mixed_fleet_seed42.jsonl`;
- `logs/appendix_b_eco_robot_mixed_fleet_seed42_summary.json`;
- the existing design, validation, testing, benchmark and coverage evidence
  required by the report.

Virtual environments, Python caches, credentials, Git metadata and unrelated
temporary files must remain excluded. No missing evidence is inferred by this
appendix.
