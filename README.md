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

The module names currently provide a clean foundation only. Business classes,
simulation behaviour and the UML-defined interfaces will be implemented in
later phases after the diagrams have been reviewed in detail.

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
documentation and local Git setup. The simulation is not functional yet.

## Testing

Automated tests are pending. For the current foundation validation, run:

```powershell
python -c "import warehouse_sim; print(warehouse_sim.__version__)"
python -m warehouse_sim
```

## Design evidence

The existing UML diagrams are kept in `diagram/`. The design decision log
template is in `docs/design_decision_log.md`; no design decisions have been
recorded in Phase 1.

## AI assistance acknowledgement

AI assistance was used for Phase 1 environment checks, project scaffolding and
documentation wording. Any acknowledgement or disclosure should be adapted to
the University's current permitted AI-use policy and the student's own
submission requirements.

