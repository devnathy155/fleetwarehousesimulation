# Phase 14 preparation: assessment verification and integration corrections

## Assessment information status

The project was searched for `docs/assignment_brief.pdf`, personalised
assessment specifications, student-specific parameters and fourth-robot
requirements. None were present. The following information must be supplied
before implementing the personalised robot:

- The fourth robot's required name, superclass and movement layer.
- Its load capacity, cell restrictions, battery/charging rules and task
  behaviour.
- The personalised order-assignment tie-breaking rule.
- Battery threshold, movement cost, charging rate and boundary values.
- Fault-generation model, probabilities or schedules, and recovery semantics.
- Whether seeded randomness must affect decisions and the required seed
  reproducibility/different-seed expectations.
- Required constructor signatures, output format or UML relationships.

No personalised values were invented.

## Fault recovery finding

The existing `scenarios/fault_recovery.json` is a permanent-fault scenario. Its
fault occurs before assignment, no recovery event is scheduled, and the engine
correctly terminates with `no_eligible_robot` rather than silently recovering
the robot. Automatic recovery was not added because the project contract makes
`SimulationEngine.recover_robot()` explicit and existing regression tests
require the scheduled-fault robot to remain `FAULTED`.

The new `scenarios/fault_recovery_success.json` demonstrates the valid flow:

1. The order is assigned at tick 0.
2. The scheduled fault occurs at tick 1.
3. The same `Order` object is requeued and ownership is cleared.
4. The caller explicitly invokes `recover_robot()` at tick 2.
5. The order is reassigned and delivered at tick 4.

Observed result: 5 processed ticks, 1 fault, 1 recovery, 1/1 delivered and
`all_orders_delivered` termination. Repeated execution with the same explicit
recovery action produced identical log bytes.

## Seed review

`Scenario.random_seed` is validated, preserved in reports and can be overridden
with the CLI's non-negative `--seed` option. The implementation contains no
`random.Random` usage and therefore does not currently make stochastic
decisions. Same-seed reproducibility is demonstrated; different-seed
stochastic behaviour is not claimed. Scheduled faults are explicit deterministic
scenario events, not probability-based fault generation.

## Extension plan for the personalised robot

The abstract `Robot` contract provides validated identity, position, battery,
state, movement layer, `perform_task()`, `can_enter()`, `can_carry()` and
`get_type()`. Picker, forklift and drone subclasses demonstrate polymorphic
movement/load/scan behaviour. ScenarioLoader is the construction boundary,
OrderManager owns selection and assignment, MovementCoordinator owns movement
and reservations, and SimulationEngine dispatches through the shared interface.

The minimum expected extension is to add one subclass, one validated loader
mapping, focused capability/movement/task tests, and a confirmed selection
policy hook if the personalised tie-break replaces the current
`(distance, registration index)` ranking. SimulationEngine's drone-specific
scan branch should only be changed if the new robot has a distinct task
contract. This supports encapsulation, abstraction, inheritance and
polymorphism. Open/Closed Principle compliance is qualified: normal subclass
addition is mostly isolated, but the explicit loader mapping and drone branch
may need a small extension.

## Verification

The suite ran 264 tests successfully. Source-scoped branch coverage was 90%.
No Git commands or UML modifications were performed.
