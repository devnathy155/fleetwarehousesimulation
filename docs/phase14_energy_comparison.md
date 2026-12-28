# Phase 14 EcoRobot energy comparison

The `eco_robot_energy_comparison.json` scenario gives a PickerRobot and an
EcoRobot equivalent one-movement small-package workload. Both completed their
orders in the same simulation run.

| Robot | Successful moves | Movement energy cost | Actual battery consumed | Delivered |
|---|---:|---:|---:|---:|
| PickerRobot | 1 | 1.0 | 1.0 | Yes |
| EcoRobot | 1 | 0.5 | 0.5 | Yes |

This is a simulation parameter comparison only. It does not claim real-world
energy savings or faster delivery. Both robots completed in three ticks, so the
observed difference is energy consumption, not delivery speed.

The EcoRobot basic scenario produced two successful moves and 1.0 total battery
consumption, confirming the 0.5-per-move setting. Fractional battery values are
finite numeric values in the inclusive 0-to-100 range; booleans, NaN and
infinity are rejected.

## Phase 15D extended controlled comparison

The earlier one-movement comparison was extended to 20 equivalent successful
movements with no charging, faults or unrelated battery changes. Both robots
started at 100 battery on the same 21×1 layout and delivered one small order at
tick 21, terminating at tick 22.

| Robot | Successful movements | Final battery | Measured consumption |
| --- | ---: | ---: | ---: |
| PickerRobot | 20 | 80 | 20 |
| EcoRobot | 20 | 90.0 | 10.0 |

Measured modelled consumption reduction:

`((20 - 10) / 20) × 100 = 50.0%`

This confirms the configured half-point movement cost over a longer controlled
sample. It is a simulation parameter result and does not claim real-world
energy savings or faster delivery. Evidence is in
`evidence/phase15d/additional_experiments.json`.
