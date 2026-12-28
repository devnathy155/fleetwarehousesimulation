# Phase 15B seeded fault simulation

## Previous limitation

Before Phase 15B, `Scenario.random_seed` was validated and reported but did not
influence simulation decisions. This phase adds only optional stochastic fault
generation; movement, assignment, routing and other operations remain
deterministic.

## Configuration and validation

```json
"random_faults": {
  "probability": 0.2,
  "recovery_ticks": 2
}
```

The configuration is optional. Missing configuration and probability `0.0`
disable random faults. Probability must be finite, non-boolean and in
`[0.0, 1.0]`. `recovery_ticks`, when present, must be a positive integer. If
it is absent, generated faults are permanent. These are simulation parameters,
not measured real-world failure probabilities.

## Random generator ownership

Each `SimulationEngine` creates one private `random.Random` instance at
construction. It uses the scenario or CLI seed and is never reseeded. If no
seed is supplied, the deterministic fallback seed is `0`. Global random state,
wall-clock time and unordered collection iteration are not used.

Eligible robots are evaluated in ascending robot-ID order. Faulted robots and
robots already targeted by a scheduled fault in the current tick are skipped.
When random faults are disabled, no random numbers are consumed.

## Tick order

Each tick performs order arrivals, scheduled faults, scheduled/random recovery,
random fault evaluation, charging, assignment, robot movement or scanning,
deadlock handling, then statistics and termination evaluation. Generated faults
call `MovementCoordinator.report_fault()`, preserving physical occupancy,
reservation cleanup, order identity, route invalidation and battery state.
Random recovery calls the existing controlled recovery operation and never
teleports a robot or restores battery artificially.

## Actual scenario results

| Scenario | Seed | Ticks | Orders | Random faults | Recoveries | Termination |
|---|---:|---:|---:|---:|---:|---|
| `seeded_random_faults.json` | 42 | 8 | 0/1 | 2 | 0 | `no_eligible_robot` |
| `seeded_random_fault_recovery.json` | 42 | 6 | 1/1 | 1 | 1 | `all_orders_delivered` |
| `random_faults_disabled.json` | 42 | 4 | 1/1 | 0 | 0 | `all_orders_delivered` |
| `random_fault_probability_one.json` | 42 | 1 | 0/0 | 1 | 0 | `all_orders_delivered` |

The existing scheduled-fault scenario still reports one scheduled fault and no
random faults. Existing deadlock and route-stability scenarios remain valid.

## Same-seed experiment

`seeded_random_fault_recovery.json` was executed in two separate CLI processes
with `--seed 42`. Both runs generated one random fault for `eco-1` at tick 1,
recovered at tick 3, reassigned the order and delivered at tick 5.

Both event-log SHA-256 hashes were:

`99841b21ad86f3e3c99b1c7dd0ce105cc9eaa26ef1370dc90c57cfdb60455ed5`

The logs were byte-identical.

## Different-seed comparison

For `seeded_random_faults.json`:

| Seed | Fault sequence | Ticks | Orders | Termination |
|---:|---|---:|---:|---|
| 11 | `(3, eco-1), (6, picker-1)` | 8 | 0/1 | `no_eligible_robot` |
| 42 | `(0, picker-1), (6, eco-1)` | 8 | 0/1 | `no_eligible_robot` |
| 99 | `(1, eco-1), (16, picker-1)` | 18 | 0/1 | `no_eligible_robot` |

These are genuine behavior differences in fault timing and total ticks.

## Validation

The final suite ran 296 tests successfully. Source-scoped branch coverage was
90%; `simulation.py` reached 91%, `scenario_loader.py` 85% and
`movement_coordinator.py` 86%. `python -m compileall warehouse_sim` succeeded.

## UML and limitations

UML files were not modified. They require manual additions for
`RandomFaultConfiguration`, the private seeded RNG owned by SimulationEngine,
the scheduled/random fault distinction and configured recovery timing.

The model is a deterministic seeded simulation mechanism, not a calibrated
reliability model. Probability-one runs can fault all eligible robots and
legitimately make no delivery progress. Phase 15C was not started.
