# Design Decision Log

Use one entry per design decision. Record decisions as they are made; do not
create retrospective evidence.

## Decision ID: [DD-000]

- **Date:** [YYYY-MM-DD]
- **Problem:** [What problem required a decision?]
- **Options considered:**
  - [Option A]
  - [Option B]
- **Selected approach:** [Chosen option]
- **Justification:** [Why this option was selected]
- **Limitations:** [Known trade-offs or constraints]
- **Related classes:** [Class names or `None`]

## Phase 2 confirmed decisions

The following entries record requirements supplied in the Phase 2 development
request. They are distinguished from later AI suggestions and do not claim
that an unavailable assignment brief has been independently verified.

### Decision ID: DD-001

- **Date:** 2026-12-25
- **Problem:** Domain states and categories must be represented consistently.
- **Options considered:** Unrestricted strings; Python `Enum` members.
- **Selected approach:** Use `Enum` members with string values for `CellType`,
  `RobotStatus`, `OrderStatus` and `LoadSize`.
- **Justification:** The supplied Phase 2 requirements and UML identify these
  four controlled vocabularies. Enumerations prevent accidental spelling
  variants, make valid values discoverable and remain straightforward to
  compare or serialize through their string values.
- **Limitations:** New states require an explicit design change. The supplied
  assignment brief was not present in the repository, so the requested member
  sets remain subject to student verification against the official brief.
- **Related classes:** `GridCell`, future `Robot` and `Order` classes.
- **Evidence status:** Student-supplied requirement; implementation assisted by
  AI.

### Decision ID: DD-002

- **Date:** 2026-12-25
- **Problem:** Grid coordinates and static cell types should not change after
  a cell is created.
- **Options considered:** Mutable class; frozen dataclass; named tuple.
- **Selected approach:** Use `@dataclass(frozen=True, slots=True)` for
  `GridCell`.
- **Justification:** A frozen dataclass provides concise type-annotated
  construction, value equality, hashing and runtime protection against normal
  attribute reassignment while remaining readable for coursework.
- **Limitations:** Frozen dataclasses do not make every referenced object
  recursively immutable. This class therefore stores only immutable
  coordinates and an enum member.
- **Related classes:** `GridCell`, future `Grid` and `Warehouse` classes.
- **Evidence status:** Student-supplied requirement; implementation assisted by
  AI.

### Decision ID: DD-003

- **Date:** 2026-12-25
- **Problem:** Temporary robot occupancy and movement reservations should not
  mutate the static map model.
- **Options considered:** Store reservations inside `GridCell`; maintain them
  in a movement coordination service.
- **Selected approach:** Keep reservation and occupancy information outside
  `GridCell`, for later management by `MovementCoordinator`.
- **Justification:** The supplied Phase 2 requirements explicitly separate
  static grid information from transient movement coordination data.
- **Limitations:** Later movement components must define reservation lifetime,
  conflict handling and concurrency rules.
- **Related classes:** `GridCell`, future `MovementCoordinator`.
- **Evidence status:** Student-supplied requirement; implementation assisted by
  AI.

### Decision ID: DD-004

- **Date:** 2026-12-25
- **Problem:** Invalid cells should fail early with clear diagnostics.
- **Options considered:** Rely only on type annotations; validate in
  `GridCell.__post_init__`.
- **Selected approach:** Validate integer coordinates and `CellType` values at
  construction, rejecting booleans as coordinates.
- **Justification:** Runtime validation catches malformed input at the domain
  boundary. Rejecting booleans avoids Python's `bool`-is-an-`int` subtype
  surprise and keeps coordinate semantics clear.
- **Limitations:** Validation does not enforce warehouse bounds because those
  belong to a future `Grid` container and are not a property of an isolated
  cell.
- **Related classes:** `GridCell`, future `Grid`.
- **Evidence status:** AI implementation suggestion based on the supplied
  validation requirement; student confirmation still recommended.

## UML consistency note

The assignment brief was not available in the workspace. The class diagram's
`GridCell` includes an additional `cell_route: Cell` entry, but the Phase 2
requirement explicitly defines only `x`, `y` and `cell_type`. This implementation
does not silently add `cell_route`; the discrepancy requires student/design
confirmation before a later phase changes the model.

