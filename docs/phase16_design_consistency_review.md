# Phase 16 design consistency review

## Files inspected

Editable diagrams found:

- `diagram/warehousesimulationclassDiagram.drawio`
- `diagram/stateMachineDiagram.drawio`
- `diagram/sequencediagram.drawio`

No exported PNG, SVG or PDF diagram was found in `diagram/`. The original
assignment brief is also unavailable at `docs/assignment_brief.pdf`; exact
brief-specific verification therefore remains incomplete. Existing project
checklists and final source code were used as the working reference.

## Final source inventory

The final production package contains the environment classes `GridCell`,
`Grid`, `ChargingDock` and `Warehouse`; order classes `Order` and
`OrderManager`; abstract `Robot` and concrete `PickerRobot`, `ForkliftRobot`,
`DroneScanner` and `EcoRobot`; abstract `RoutePlanner` and concrete
`RecursivePlanner` and `IterativePlanner`; `MovementCoordinator`;
`ScenarioLoader`, `Scenario` and three fault/recovery configuration dataclasses;
`SimulationEngine` and `SimulationStatistics`; `SimulationLogger` and
`SimulationEvent`; `SimulationReport`; four enumerations; and the CLI entry
point. This is the authoritative class list. `VariantRobot` is not a source
class.

## Mandatory class-diagram corrections

1. Replace `Gird cell`, `cell_route`, untyped methods and `Battery_THRESHOLD`.
2. Remove `VariantRobot` and move personalised tie-breaking to the
   `OrderManager.select_robot` operation.
3. Add `EcoRobot` with ground layer, small-load capability and
   `DEFAULT_MOVEMENT_ENERGY_COST = 0.5`.
4. Add `ChargingDock`, `OrderManager`, `MovementCoordinator`, `ScenarioLoader`,
   `Scenario`, `SimulationEngine`, logger/report classes and configuration
   dataclasses if absent.
5. Add retained-route state, route invalidation, alternative routing, seeded
   RNG, scheduled/random fault configuration and
   `depart_charging_dock(robot_id: str, dock_location: GridCell) -> bool`.
6. Correct inheritance, association and multiplicity using the relationship
   matrix; do not infer composition solely from a stored reference.

## Mandatory state/sequence corrections

- State diagram: retain exactly seven RobotStatus states; add guards/actions
  for requeue, charging completion, optional dock departure, scheduled/random
  faults, recovery and deadlock outcomes. Do not add a departure state.
- Sequence diagram: replace nonexistent `move_to`, `check reservation`,
  `Reserve cell`, `request_alternative` and `Task updated` messages with the
  exact request/reservation/execution/planner calls in the sequence guide.
  Show the refusal branch and the subsequent alternative route branch.

## EcoRobot and final corrections

EcoRobot is a direct Robot subclass, not a separate energy service. Its
fractional movement cost is configured through the actual class default and
the inherited energy-consumption path. Tie-breaking remains an OrderManager
policy. Persistent routes are coordinator-owned read-only snapshots and are
consumed one step at a time; invalid routes are removed before replanning.
Faults are represented by scheduled `FaultConfiguration`, optional seeded
`RandomFaultConfiguration`, coordinator fault reasons and engine recovery
events. Charging departure is an optional action after a completed charge,
performed centrally with normal movement authorization.

## Presentation recommendations

Use A4 landscape for the class diagram and split the large inventory into
readable packages if necessary. Use consistent 9–10 pt diagram text, bold
abstract class names, italic abstract operations, hollow-triangle inheritance
arrows, and explicit multiplicity labels. Keep connectors orthogonal and avoid
crossing the robot hierarchy. Use an A4 portrait state diagram with labelled
guards/actions. Use a sequence `alt` fragment for refusal versus alternative
routing, synchronous solid call arrows, dashed return arrows and activation
bars. Export at a resolution that keeps all signatures readable at report
scale.

## Software-freeze validation

Phase 16 made no production-code or UML-file changes. The required validation
commands must remain the final baseline:

```text
python -m unittest discover -s tests -v
Ran 314 tests ... OK

python -m compileall warehouse_sim
passed
```

The student must apply the correction guides manually in Draw.io and submit
the updated diagrams for a later verification pass. The diagrams are not
currently claimed to be corrected, and Phase 17 has not started.
