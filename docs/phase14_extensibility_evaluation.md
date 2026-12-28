# Phase 14 extensibility evaluation

## Architecture before EcoRobot

`Robot` defined the common validated state and abstract operations. Picker,
Forklift and DroneScanner supplied polymorphic movement, load and task rules.
ScenarioLoader was the JSON-to-domain construction boundary. OrderManager
selected available robots and owned order assignment. MovementCoordinator
owned reservations, occupancy, movement energy consumption, charging and
deadlock handling. SimulationEngine dispatched one operation per robot per
tick, with a pre-existing special case for drone scans.

## EcoRobot changes

New class: `warehouse_sim.robots.eco_robot.EcoRobot`.

EcoRobot inherits directly from `Robot`, operates on the ground layer, carries
small loads, accepts walkable cells including narrow aisles and charging docks,
and uses a default movement energy cost of `0.5`. It reuses Robot's controlled
order-step implementation rather than copying PickerRobot logic.

Existing classes modified specifically for EcoRobot:

- `base_robot.py`: finite fractional battery/configuration validation and
  fractional arithmetic support.
- `order_manager.py`: personalised selection key
  `(distance, -remaining_battery, robot_id)`.
- `scenario_loader.py`: `eco` construction, per-robot battery overrides and
  recovery-event validation.
- `simulation.py`: explicit scheduled recovery processing and termination
  protection while a future recovery remains.

Existing classes preserved without EcoRobot-specific modification:

- `MovementCoordinator`: EcoRobot uses the existing Robot interface and
  movement authorisation, reservation, charging and deadlock code.
- `Warehouse`, `Grid`, `GridCell`, `ChargingDock`, `Order` and
  `SimulationReport`: existing contracts remain usable.
- PickerRobot, ForkliftRobot and DroneScanner: existing behavior remains
  intact apart from the shared battery/threshold correction.

## OOP and design evaluation

- Encapsulation: battery, position, state and order ownership remain protected;
  MovementCoordinator is the only movement authority.
- Abstraction: EcoRobot satisfies the abstract Robot contract.
- Inheritance: EcoRobot reuses common Robot lifecycle and validation behavior.
- Polymorphism: OrderManager, route planners and coordinator accept Robot and
  call `can_enter`, `can_carry`, `perform_task` and energy methods uniformly.
- Open/Closed Principle: adding EcoRobot required a new subclass and focused
  loader mapping, but the explicit loader factory and simulation's drone scan
  branch remain coupling points. Perfect OCP compliance is not claimed.
- Strategy/key design: assignment tie-breaking is centralized in one ordering
  key rather than repeated robot-type conditionals.

## Corrections separate from EcoRobot

The strict-below threshold correction applies to all robots and is separate
from EcoRobot. Scheduled recovery events are also a general simulation feature,
not an EcoRobot-only behavior. The original permanent-fault scenario remains a
regression case.

## UML corrections

UML files were not modified. Manual updates should add EcoRobot as a concrete
Robot subclass, show its `0.5` default movement cost as a student-selected
parameter, add the loader's `eco` mapping, show the assignment ordering key,
and distinguish scheduled recovery from permanent faults. The UML should also
show that MovementCoordinator remains the authority for movement and energy.

## Limitations

The seed is provenance metadata and does not drive stochastic decisions because
no random behavior is specified in the supplied requirements. The existing
DFS alternative-route planner can revisit a previously selected route step in
some open layouts; this was not rewritten as part of EcoRobot implementation.
