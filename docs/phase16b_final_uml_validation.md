# Phase 16B final UML validation

## Files

Original editable diagrams were preserved:

- `diagram/warehousesimulationclassDiagram.drawio`
- `diagram/stateMachineDiagram.drawio`
- `diagram/sequencediagram.drawio`

Revised editable diagrams are:

- `diagram/final/class_diagram.drawio`
- `diagram/final/state_machine_diagram.drawio`
- `diagram/final/sequence_diagram.drawio`

No original diagram was overwritten or deleted. No exported diagram images were
present before this phase.

## Corrections applied

### Class diagram

- Corrected `Gird cell` to `GridCell`.
- Removed the obsolete `cell_route` attribute and nonexistent `VariantRobot`.
- Added the implemented environment, order, coordination, planning, scenario,
  simulation, logger and report classes.
- Added the four concrete robot subclasses, including EcoRobot’s fractional
  movement cost and ForkliftRobot’s narrow-aisle restriction.
- Represented abstract `Robot` and `RoutePlanner` operations.
- Added protected/internal state only where architecturally useful.
- Added read-only collections and generic types.
- Added retained routes, route invalidation, seeded RNG/fault configuration,
  scheduled recovery and `depart_charging_dock(robot_id: str,
  dock_location: GridCell) -> bool`.
- Corrected inheritance and association/aggregation/composition notation and
  documented multiplicities in the relationship matrix.

### State machine

- Uses exactly `IDLE`, `PICKING`, `DELIVERING`, `WAITING`, `SEEKING_CHARGE`,
  `CHARGING` and `FAULTED`.
- Added order assignment, pickup, delivery, movement refusal, low-battery
  requeue, charging, fault/recovery and deadlock outcomes.
- Represents charging-dock departure as an action on the `IDLE` transition,
  not as a new state.

### Sequence diagram

- Uses `SimulationEngine`, a concrete `Robot`, `MovementCoordinator`,
  `IterativePlanner : RoutePlanner` and `Warehouse / Grid` lifelines.
- Replaced nonexistent `move_to()` and `check reservation` messages.
- Shows `request_move`, reservation, refusal, `find_route`, Grid validation,
  alternative next-step reservation, `execute_move`, position update, energy
  consumption, route-step consumption and returned results.

## XML validation

Validation used Python’s standard-library `xml.etree.ElementTree` parser.

| File | XML parse | Cells | Unique IDs | Invalid references |
| --- | --- | ---: | --- | --- |
| `class_diagram.drawio` | PASS | 35 | PASS | None |
| `state_machine_diagram.drawio` | PASS | 33 | PASS | None |
| `sequence_diagram.drawio` | PASS | 20 | PASS | None |

All connector `source`, `target` and `parent` values resolve to existing IDs.

## Visual/export status

No `drawio`, `diagrams.net`, LibreOffice or other local rendering/export tool
was available. Visual inspection and SVG/PNG export were therefore not
performed and are not claimed. The student should open each editable file in
Draw.io, inspect spacing/connector routing, and export using:

1. Open the `.drawio` file.
2. Select **File → Export as → SVG** and **File → Export as → PNG**.
3. Select a high-resolution scale suitable for A4 report insertion.
4. Save exports beside the editable file in `diagram/final/`.

## Software-freeze validation

```text
Ran 314 tests in 1.109s
OK
python -m compileall warehouse_sim: passed
```

Evidence is stored in `evidence/phase16b_tests_verbose.txt` and
`evidence/phase16b_compileall.txt`. No production Python file was modified.

## Remaining actions and discrepancies

- Draw.io visual inspection and SVG/PNG export remain manual because no local
  renderer was available.
- The original assignment brief is still unavailable at
  `docs/assignment_brief.pdf`; brief-specific verification remains incomplete.
- The student should review the generated layout in Draw.io and adjust label
  spacing or connector routing if required by the report format.
- Phase 17 has not started.
