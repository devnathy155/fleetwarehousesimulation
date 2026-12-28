# Phase 15D determinism results

The 20×20, 8-robot, 25-order workload with seed 4242 and random-fault
probability 0.05 was executed in two separate Python processes. Both runs
produced the same event-log SHA-256:

`8a45cac6bd666876d07de579bc2dfbbae47c56539822ac09fb9c298131e22ca9`

Both runs also produced 17 delivered orders, 8 undelivered orders, 51 faults,
51 recoveries, 4 detected/resolved deadlocks and 125 ticks. Wall-clock times
were intentionally excluded from the event logs and differed as expected.

With seed 99, the event-log SHA-256 changed to
`be465a3ec6b911c1195428a4bc3e60600dd21fac50173d3c19f1422cabf2f2ed`; the run
delivered 11 orders and generated 53 faults. This is genuine stochastic
behavioural variation, not a claim that every seed must produce a worse or
better result.

Evidence files:

- `evidence/phase15d/determinism_run_1.json`
- `evidence/phase15d/determinism_run_2.json`
- `evidence/phase15d/determinism_different_seed.json`
