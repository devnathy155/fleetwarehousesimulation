# Appendix A – Design Decision Log

This appendix summarises decisions recorded in `docs/design_decision_log.md`
and the related development reports. Git history was inspected read-only. The
repository contains four commits. Later implementation work is present in the
working tree and documented, but no corresponding commit hash is recorded; the
table therefore uses **Not recorded** rather than assigning a guessed hash.

## Table A1. Selected design decisions

| ID | Date | Decision | Alternatives considered | Rationale | Commit |
|---|---|---|---|---|---|
| DD-001 | 2026-12-25 | Represent domain categories with string-valued enums. | Unrestricted strings; enum members. | Enums prevent spelling variations and remain easy to compare and serialise. | `77c32be` |
| DD-002 | 2026-12-25 | Make `GridCell` a frozen, slotted dataclass. | Mutable class; frozen dataclass; named tuple. | It gives typed construction, value equality, hashing and protected coordinates. | `b382593` |
| DD-003 | 2026-12-25 | Keep occupancy and reservations outside `GridCell`. | Store them in cells; use a movement service. | Static map data remains separate from temporary coordination state. | Not recorded |
| DD-005 | 2026-12-25 | Store grid cells in a dictionary keyed by `(x, y)`. | Nested list; tuple-keyed dictionary. | Direct lookup and explicit validation support route planning and clear errors. | Not recorded |
| DD-006 | 2026-12-25 | Return neighbours in left, right, up, down order. | Four-way unordered traversal; diagonal adjacency. | Fixed ordering makes movement and tests deterministic. | Not recorded |
| DD-009 | 2026-12-25 | Model a charging dock as a separate object with one reservation owner. | Store state in `GridCell`; defer it to the coordinator. | Dock reservation is mutable and should not weaken cell immutability. | Not recorded |
| DD-013 | 2026-12-25 | Require `Warehouse` docks to match the Grid's charging-dock cells exactly. | Construct docks implicitly; tolerate inconsistencies. | The Grid remains the source of cell identity and invalid physical states fail early. | Not recorded |
| DD-016 | 2026-12-25 | Use an abstract `Robot` base class with shared state and capability methods. | Concrete utility class; duplicated state; abstract base class. | Common validation is reused while concrete robot behaviour remains polymorphic. | Not recorded |
| DD-020 | 2026-12-25 | Implement Picker, Forklift and Drone as `Robot` subclasses. | Duplicate validation; put rules in `Grid`; use subclass capability methods. | Inheritance removes duplication and allows one `list[Robot]` interface. | Not recorded |
| DD-024 | 2026-12-25 | Define one abstract route-planner contract for both planners. | Separate APIs; protocol; shared abstract interface. | A common validated contract supports interchangeable recursive and iterative planners. | Not recorded |
| DD-028 | 2026-12-25 | Enforce an explicit tick-based Order lifecycle. | Public mutable fields; unrestricted strings; transition methods. | Controlled transitions prevent illegal assignment/completion and are deterministic. | Not recorded |
| DD-033 | Not recorded | Let `MovementCoordinator` own transient occupancy using protected mappings. | Store occupancy in cells; expose mutable dictionaries. | This preserves cell immutability and separates ground and air occupancy. | Not recorded |
| DD-037 | Not recorded | Use configurable defaults of threshold 20, movement cost 1 and charging rate 25. | Hard-coded values; unspecified policy. | Explicit validated defaults make battery behaviour deterministic and overridable. | Not recorded |
| DD-046 | Not recorded | Require a validated JSON root with warehouse, robots and orders. | Accept incomplete input; silently correct malformed scenarios. | The format maps to domain constructors and makes scenario errors visible. | Not recorded |
| DD-049 | Not recorded | Implement a bounded `SimulationEngine` around immutable scenario data. | Put orchestration in the CLI; unbounded execution. | Tick orchestration belongs in the domain engine and needs a safety bound. | Not recorded |
| DD-053 | Not recorded | Store immutable simulation events and write deterministic JSON Lines. | Print-only logging; mutable event records. | JSON Lines supports replayable evidence and stable machine-readable logs. | Not recorded |
| DD-059 | Not recorded | Add `EcoRobot` as a direct `Robot` subclass with 0.5 movement cost. | Modify an existing robot; duplicate the base lifecycle. | A focused subclass reuses the common lifecycle while expressing the personalised energy parameter. | Not recorded |
| DD-060 | Not recorded | Centralise assignment ordering as distance, negative battery, then robot ID. | Registration order only; robot-type conditionals. | Nearest suitable robot wins; equal distance favours higher battery and then stable ID order. | Not recorded |

The selected rows cover the domain model, movement coordination, planning,
simulation, logging and EcoRobot extension. They are concise summaries of the
recorded decisions, not new decisions.
