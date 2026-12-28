# Phase 13 determinism evidence

For each sample, two fresh `ScenarioLoader`/`SimulationEngine` executions were
performed with the scenario's configured seed. The complete UTF-8 JSON-lines
event output was compared byte-for-byte. Every comparison was `True`.

| Scenario | SHA-256 of event log | Byte-identical repeat |
|---|---|---|
| `basic_warehouse.json` | `48e763f508068031baf1852311114043926f32d53b0a94abe860cf9aaa37b66c` | Yes |
| `fault_recovery.json` | `7ee1ad99c1f79f1e18b58a1a356945f1a13deede42547add1dee5309383d8ff2` | Yes |
| `fault_recovery_success.json` | `eb0c0706a6de52f93868c1e6222761c4ba3ef6e18774021a6d808e77a1af8b7f` | Yes, with the same explicit recovery action |
| `ground_air_layers.json` | `52f2da8750c58a606f6205055c847113b1d00a3c260a64c44f93f3ed44b9f3b4` | Yes |
| `larger_warehouse.json` | `9848285381dfb871bda066266fe9156dd30b9af0ad9e0a6aa31840b4b1b790e9` | Yes |
| `low_battery_charging.json` | `8c92470f18d5bdfac100ae78525a3e6fe7d1d618dfb012f6ed4899ff0696b2cd` | Yes |
| `movement_restrictions.json` | `f301711429495e7e10984bad645a7132635f6afcca584186e7dd280f5a44d296` | Yes |
| `multiple_robots_orders.json` | `e81e9e2439785581a974b80216bbccf8f6b1cbbbd681f03c77cef6b1e3f3c7c2` | Yes |
| `recoverable_deadlock.json` | `bac150f49caa7e34a95bf092d90b539ba2085c7d3ca420d7f8c820b7bb943e9a` | Yes |
| `unresolvable_deadlock.json` | `3837df5e32a311811a7618b66526cd46c382c85f4f0c272ed7c48fc3bc53335f` | Yes |

The CLI seed override was also tested with `--seed 42`; the emitted report
recorded `effective_seed: 42` and the log/summary files were valid UTF-8.
