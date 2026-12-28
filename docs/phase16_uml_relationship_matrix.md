# Phase 16: UML relationship and multiplicity matrix

This matrix describes relationships supported by the final implementation.
Where lifecycle ownership is not proven, use association or dependency rather
than a filled composition diamond.

| Source | Relationship | Target | Multiplicity / direction | Basis |
| --- | --- | --- | --- | --- |
| `Warehouse` | composition of environment | `Grid` | one Warehouse -> one Grid | Warehouse stores one validated grid as its environment |
| `Grid` | aggregation of immutable values | `GridCell` | one Grid -> one or more cells | Grid owns protected coordinate mapping; GridCell is immutable |
| `Warehouse` | aggregation/association | `ChargingDock` | one Warehouse -> one or more docks | Docks are supplied to the constructor, not created by Warehouse |
| `ChargingDock` | association | `GridCell` | one dock -> one location | Dock stores immutable location |
| `Robot` | generalisation | `PickerRobot`, `ForkliftRobot`, `DroneScanner`, `EcoRobot` | one abstract superclass -> four concrete subclasses | Direct Python inheritance |
| `RoutePlanner` | generalisation | `RecursivePlanner`, `IterativePlanner` | one abstract superclass -> two implementations | Direct Python inheritance |
| `OrderManager` | association | `Warehouse` | one manager -> one Warehouse | Constructor reference |
| `OrderManager` | association | `Robot` | one manager -> many registered robots | Stores tuple of robot references |
| `OrderManager` | aggregation/lifecycle manager | `Order` | one manager -> many orders | Registers and transitions order objects; no separate Order construction claim |
| `Robot` | association | `Order` | one Robot -> zero or one current Order; one Order -> zero or one owner | `_current_order` and assigned ID |
| `MovementCoordinator` | association/registration | `Warehouse` | one coordinator -> one Warehouse | Constructor reference |
| `MovementCoordinator` | association/registration | `Robot` | one coordinator -> many robots | Registered robot mapping and occupancy |
| `MovementCoordinator` | association/dependency | `RoutePlanner` | one coordinator -> one planner | Default or supplied planner used for routes |
| `MovementCoordinator` | association | `ChargingDock` | many robots -> zero/one reserved dock; many docks available | Reservation mapping and dock ownership |
| `ScenarioLoader` | dependency/factory | `Scenario`, `Warehouse`, `Robot`, `Order`, `OrderManager`, `MovementCoordinator` | one loader -> many constructed objects over calls | `load/from_mapping` construction; no persistent ownership |
| `Scenario` | aggregation | `Warehouse`, `Robot`, `Order`, managers/configuration | one Scenario -> one Warehouse, many robots/orders, one manager/coordinator | Frozen container returned by loader |
| `SimulationEngine` | association/orchestration | `Scenario`, `OrderManager`, `MovementCoordinator`, `SimulationLogger`, `IterativePlanner` | one engine -> one of each; many ticks/events | Engine coordinates a run; it does not redefine domain ownership |
| `SimulationEngine` | composition of run-local service | `random.Random` | one engine -> one seeded RNG | Engine creates RNG from effective seed |
| `SimulationLogger` | aggregation | `SimulationEvent` | one logger -> zero or many events | Logger stores event list and exposes tuple snapshot |
| `SimulationReport` | dependency | `SimulationEngine` | report factory reads one engine | `from_engine` builds a summary; report does not own engine |

Use hollow triangles for both inheritance hierarchies. Use a filled diamond
only for the Warehouse–Grid environment relationship if the student’s chosen
notation treats the supplied grid as lifecycle-owned; otherwise use a plain
association. Do not use composition for every stored reference.
