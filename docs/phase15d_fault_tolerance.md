# Phase 15D fault tolerance and deadlock evidence

The same 20×20, 8-robot, 25-order workload and effective seed 777 were run with
random fault probabilities 0.0, 0.02, 0.05 and 0.10. Recovery duration was two
ticks.

| Probability | Faults | Recoveries | Delivered | Undelivered | Ticks | Termination |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0.00 | 0 | 0 | 14 | 11 | 125 | maximum ticks |
| 0.02 | 19 | 18 | 15 | 10 | 125 | maximum ticks |
| 0.05 | 42 | 41 | 19 | 6 | 125 | maximum ticks |
| 0.10 | 86 | 83 | 18 | 7 | 125 | maximum ticks |

These are finite simulation observations, not real-world failure rates and do
not imply monotonic delivery behaviour. The 0.05 and 0.10 runs retained some
charging reservations at the maximum-tick boundary; this is reported in the
stress result invariant field.

Existing deadlock scenarios were also rerun:

- `recoverable_deadlock`: 1 detected, 1 resolved, 2/2 delivered, 7 ticks.
- `unresolvable_deadlock`: 1 detected, 0 resolved, 1 unresolved, 0/2
  delivered, explicit `unresolvable_deadlock` termination after 2 ticks.

Charging contention used one dock and three low-battery robots. It produced two
charging starts and completions, released all dock reservations, delivered one
of two orders and terminated at the 100-tick bound. This exposed a workload
limitation under contention rather than a reservation leak.

Raw evidence is in `evidence/phase15d/stress_results.json` and
`evidence/phase15d/additional_experiments.json`.
