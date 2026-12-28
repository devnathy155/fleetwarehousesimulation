# Phase 15E known limitations

1. `docs/assignment_brief.pdf` is not present, so this phase uses the supplied
   requirement checklist rather than claiming independent brief verification.
2. The 30×30 stress case delivered 14/20 orders at 100 ticks. Extending the
   same diagnostic horizon to 300 ticks delivered 19/20, showing that the
   original six-order shortfall was primarily a bounded-horizon/congestion
   limitation, not an unreachable destination set. One order remained in
   progress behind a live occupancy wait.
3. Phase 15F corrected the one-dock physical-occupancy case with a deterministic
   one-step departure through `MovementCoordinator`. The preserved pre-correction
   result remains 1/2 at 100 and 300 ticks; the corrected scenario delivered
   2/2 in 29 ticks. If every adjacent cell is occupied, reserved or restricted,
   the charged robot intentionally waits at the dock.
4. Larger workloads use DFS route planning and can incur repeated route
   searches, contention and deadlock-yield work. DFS does not guarantee a
   shortest path.
5. `tracemalloc` reports traced Python allocations, not total process memory or
   operating-system RSS.
6. The benchmark matrix adjusted the suggested 100-order workload to a maximum
   25-order controlled workload and a 20-order combined case for practical
   execution time. The adjustment and actual configurations are recorded.
7. Coverage is high but not complete. Remaining paths are mostly defensive
   coordinator, simulation and logger branches.
8. UML diagrams contain historical names, attributes and signatures that do not
   match the final implementation. Phase 16 is required for diagram edits.
9. Git commands were prohibited during Phase 15E, so repository history was
   not independently rechecked in this phase.

10. Phase 15F does not solve general large-workload congestion or change the
    DFS routing strategy. UML files remain unchanged and require manual review.
