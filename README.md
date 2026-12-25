# LogiTech Warehouse Fleet Simulation Engine

Foundation project for the Object-Oriented Programming for Software Development
module (2219) at University College Birmingham. The planned system will model
warehouse robots, orders, movement and reporting using Python's standard
library.

## Requirements

- Python 3.11 or later
- Git
- Optional testing tools such as `pytest` and coverage tooling in later phases

## Project structure

```text
warehouse_sim/       Python package and future domain modules
  robots/            Robot types
  routing/           Route-planning strategies
scenarios/           Scenario input files
tests/               Automated tests
logs/                Generated simulation logs
docs/                Design documentation
diagram/             Existing UML diagrams
```

Phase 2 now defines the four requested enumerations and an immutable
`GridCell` value object. The remaining business classes, simulation behaviour
and UML-defined interfaces will be implemented in later phases.

## Environment setup

From the project root on Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

The Phase 1 foundation has no runtime dependencies outside the Python standard
library. Testing dependencies will be added only when tests are introduced.

## Run the foundation check

```powershell
python -m warehouse_sim
```

Expected output:

```text
LogiTech Warehouse Fleet Simulation Engine: Phase 1 foundation ready
```

## Planned simulation features

- Warehouse grid and cell types
- Picker, forklift and drone robot types
- Order management and charging docks
- Movement coordination and route-planning strategies
- Scenario loading, logging and simulation reports

`VariantRobot` is present in the UML design but is intentionally deferred until
the first three robot types are working. Movement, order assignment, battery
management, collision detection, route planning and a graphical interface are
not implemented in Phase 1.

## Development status

Phase 1 is complete: environment verification, project scaffolding, initial
documentation and local Git setup. Phase 2 is complete for the requested
enumerations, immutable `GridCell` model and focused unit tests. The simulation
is not functional yet.

## Testing

Run the standard-library test suite with:

```powershell
python -m unittest discover -s tests -v
```

Coverage measurement is not configured in this phase. If a permitted coverage
tool is installed later, it can be run against the same test suite.

The Phase 2 tests cover enumeration membership, valid and invalid `GridCell`
construction, coordinate retrieval, walkability, immutability, equality and
hashing.

## Phase 2 design notes

The supplied UML class diagram shows `GridCell` attributes `x`, `y`,
`cell_route: Cell` and `cell_type: CellType`; the Phase 2 requirement specifies
only `x`, `y` and `cell_type`. The implementation follows the Phase 2
requirement and does not introduce the unconfirmed `cell_route` attribute.
The UML also contains several spelling and naming inconsistencies elsewhere;
the diagrams remain unchanged for review.

`GridCell.is_walkable()` describes static cell availability only. Shelf and
blocked cells are unavailable; floor, charging-dock and narrow-aisle cells are
generally enterable. Robot-specific restrictions and temporary occupancy are
not stored in a cell and will be handled by later movement logic.

## Design evidence

The existing UML diagrams are kept in `diagram/`. The design decision log
template is in `docs/design_decision_log.md`; no design decisions have been
recorded in Phase 1.

## AI assistance acknowledgement

AI assistance was used for Phase 1 environment checks, project scaffolding and
documentation wording. Any acknowledgement or disclosure should be adapted to
the University's current permitted AI-use policy and the student's own
submission requirements.

