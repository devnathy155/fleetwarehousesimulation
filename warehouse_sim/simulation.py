"""Deterministic, bounded tick orchestration for the warehouse simulation."""

from __future__ import annotations

from dataclasses import dataclass
import random

from warehouse_sim.enums import RobotStatus
from warehouse_sim.order_manager import OrderManager
from warehouse_sim.routing.iterative_planner import IterativePlanner
from warehouse_sim.scenario_loader import Scenario
from warehouse_sim.simulation_logger import SimulationLogger
from warehouse_sim.robots.base_robot import Robot


@dataclass(frozen=True, slots=True)
class SimulationStatistics:
    """Immutable summary of the current or completed engine run."""

    scenario_name: str
    total_ticks: int
    total_orders: int
    delivered_orders: int
    undelivered_orders: int
    faults_processed: int
    deadlocks_detected: int
    deadlocks_resolved: int
    charging_events: int
    faults_recovered: int
    deadlocks_unresolved: int
    scheduled_faults: int
    random_faults: int
    drone_scans: int
    scanned_cells: int
    termination_reason: str | None


class SimulationEngine:
    """Coordinate one deterministic simulation operation per robot per tick."""

    __slots__ = (
        "_scenario", "_robots", "_order_manager", "_coordinator", "_max_ticks",
        "_current_tick", "_ticks_processed", "_terminated", "_termination_reason",
        "_registered_orders", "_unreachable_orders", "_faults_processed",
        "_deadlocks_detected", "_deadlocks_unresolved", "_charging_events",
        "_faults_recovered", "_drone_scans", "_scanned_cells", "_scan_results",
        "_planner", "_logger", "_started", "_fault_detected_ticks",
        "_rng", "_effective_seed", "_random_recovery_ticks",
        "_scheduled_faults", "_random_faults", "_charging_departures",
    )

    def __init__(self, scenario: Scenario, logger: SimulationLogger | None = None) -> None:
        if not isinstance(scenario, Scenario):
            raise TypeError("scenario must be a Scenario")
        self._scenario = scenario
        self._robots = scenario.robots
        self._order_manager = scenario.order_manager
        self._coordinator = scenario.movement_coordinator
        self._max_ticks = scenario.max_ticks
        self._current_tick = 0
        self._ticks_processed = 0
        self._terminated = False
        self._termination_reason: str | None = None
        self._registered_orders = {
            order.order_id for order in self._order_manager.pending_orders
        }
        self._unreachable_orders: set[str] = set()
        self._faults_processed = 0
        self._deadlocks_detected = 0
        self._deadlocks_unresolved = 0
        self._charging_events = 0
        self._faults_recovered = 0
        self._drone_scans = 0
        self._scanned_cells = 0
        self._scan_results: dict[str, tuple] = {}
        self._planner = IterativePlanner()
        self._logger = logger or SimulationLogger()
        self._started = False
        self._fault_detected_ticks: dict[str, int] = {}
        self._effective_seed = scenario.random_seed if scenario.random_seed is not None else 0
        self._rng = random.Random(self._effective_seed)
        self._random_recovery_ticks: dict[str, int] = {}
        self._scheduled_faults = 0
        self._random_faults = 0
        self._charging_departures: set[str] = set()

    @property
    def scenario(self) -> Scenario:
        return self._scenario

    @property
    def current_tick(self) -> int:
        return self._current_tick

    @property
    def terminated(self) -> bool:
        return self._terminated

    @property
    def termination_reason(self) -> str | None:
        return self._termination_reason

    @property
    def scan_results(self) -> dict[str, tuple]:
        """Return a copy of the latest deterministic scan results."""
        return dict(self._scan_results)

    @property
    def logger(self) -> SimulationLogger:
        return self._logger

    @property
    def effective_seed(self) -> int:
        return self._effective_seed

    @property
    def statistics(self) -> SimulationStatistics:
        delivered = sum(
            order.status.value == "delivered" for order in self._scenario.orders
        )
        return SimulationStatistics(
            scenario_name=self._scenario.name,
            total_ticks=self._ticks_processed,
            total_orders=len(self._scenario.orders),
            delivered_orders=delivered,
            undelivered_orders=len(self._scenario.orders) - delivered,
            faults_processed=self._faults_processed,
            deadlocks_detected=self._deadlocks_detected,
            deadlocks_resolved=self._coordinator.deadlocks_resolved,
            charging_events=self._charging_events,
            faults_recovered=self._faults_recovered,
            deadlocks_unresolved=self._deadlocks_unresolved,
            scheduled_faults=self._scheduled_faults,
            random_faults=self._random_faults,
            drone_scans=self._drone_scans,
            scanned_cells=self._scanned_cells,
            termination_reason=self._termination_reason,
        )

    def run(self) -> SimulationStatistics:
        """Run until a documented termination condition is reached."""
        while not self._terminated:
            self.step()
        return self.statistics

    def step(self) -> bool:
        """Process one tick; return whether a tick was processed."""
        if self._terminated:
            return False
        if self._current_tick >= self._max_ticks:
            self._terminate("maximum_ticks_reached")
            return False
        if not self._started:
            self._log("simulation_started", scenario=self._scenario.name, seed=self._effective_seed)
            self._started = True
        self._log("tick_started", tick_number=self._current_tick)
        self._coordinator.begin_tick()
        self._charging_departures.clear()
        self._process_order_arrivals()
        self._process_fault_events()
        self._process_recovery_events()
        self._process_random_faults()
        self._process_charging()
        self._assign_pending_orders()
        self._execute_robot_tasks()
        self._process_deadlocks()
        self._ticks_processed += 1
        self._evaluate_termination()
        if not self._terminated:
            self._current_tick += 1
        return True

    def recover_robot(self, robot_id: str) -> None:
        """Expose explicit fault recovery without changing simulation time."""
        self._coordinator.recover_from_fault(robot_id)
        self._faults_recovered += 1
        self._log("robot_recovered", robot_id=robot_id)

    def _process_order_arrivals(self) -> None:
        for order in self._scenario.orders:
            if order.order_id in self._registered_orders:
                continue
            if order.created_tick <= self._current_tick:
                self._order_manager.add_order(order)
                self._registered_orders.add(order.order_id)
                self._log("order_arrived", order_id=order.order_id, created_tick=order.created_tick)

    def _process_fault_events(self) -> None:
        for event in self._scenario.faults:
            if event.tick != self._current_tick:
                continue
            robot = self._coordinator.get_robot(event.robot_id)
            interrupted_order_id = (
                robot.current_order.order_id if robot.current_order is not None else None
            )
            self._coordinator.report_fault(event.robot_id, event.reason, self._order_manager)
            self._faults_processed += 1
            self._scheduled_faults += 1
            self._fault_detected_ticks[event.robot_id] = self._current_tick
            self._log("fault_detected", robot_id=event.robot_id, reason=event.reason, source="scheduled")
            self._log("robot_faulted", robot_id=event.robot_id, source="scheduled")
            if interrupted_order_id is not None:
                self._log("order_requeued", order_id=interrupted_order_id, robot_id=event.robot_id)

    def _process_fault_recovery(self) -> None:
        for robot in self._robots:
            detected_tick = self._fault_detected_ticks.get(robot.robot_id)
            if robot.state is not RobotStatus.FAULTED or detected_tick is None:
                continue
            if detected_tick < self._current_tick and robot.current_order is None:
                self._coordinator.recover_from_fault(robot.robot_id)
                self._faults_recovered += 1
                self._log("robot_recovered", robot_id=robot.robot_id)

    def _process_recovery_events(self) -> None:
        """Apply only explicitly scheduled, non-interactive recoveries."""
        for event in self._scenario.recoveries:
            if event.tick != self._current_tick:
                continue
            robot = self._coordinator.get_robot(event.robot_id)
            if robot.state is not RobotStatus.FAULTED:
                continue
            self._coordinator.recover_from_fault(event.robot_id)
            self._faults_recovered += 1
            self._log("robot_recovered", robot_id=event.robot_id, scheduled=True, source="scheduled")

        for robot_id, recovery_tick in tuple(self._random_recovery_ticks.items()):
            if recovery_tick != self._current_tick:
                continue
            robot = self._coordinator.get_robot(robot_id)
            if robot.state is RobotStatus.FAULTED:
                self._coordinator.recover_from_fault(robot_id)
                self._faults_recovered += 1
                self._log("robot_recovered", robot_id=robot_id, scheduled=True, source="random")
            self._random_recovery_ticks.pop(robot_id, None)

    def _process_random_faults(self) -> None:
        configuration = self._scenario.random_faults
        if configuration.probability == 0.0:
            return
        scheduled_ids = {
            event.robot_id for event in self._scenario.faults
            if event.tick == self._current_tick
        }
        for robot in sorted(self._robots, key=lambda candidate: candidate.robot_id):
            if robot.state is RobotStatus.FAULTED or robot.robot_id in scheduled_ids:
                continue
            if self._rng.random() >= configuration.probability:
                continue
            interrupted_order_id = (
                robot.current_order.order_id if robot.current_order is not None else None
            )
            self._coordinator.report_fault(
                robot.robot_id, "stochastic fault", self._order_manager
            )
            self._faults_processed += 1
            self._random_faults += 1
            self._fault_detected_ticks[robot.robot_id] = self._current_tick
            self._log(
                "fault_detected", robot_id=robot.robot_id,
                reason="stochastic fault", source="random",
            )
            self._log("robot_faulted", robot_id=robot.robot_id, source="random")
            if interrupted_order_id is not None:
                self._log(
                    "order_requeued", order_id=interrupted_order_id,
                    robot_id=robot.robot_id, source="random",
                )
            if configuration.recovery_ticks is not None:
                self._random_recovery_ticks[robot.robot_id] = (
                    self._current_tick + configuration.recovery_ticks
                )

    def _process_charging(self) -> None:
        for robot in self._robots:
            if robot.state is RobotStatus.CHARGING:
                dock = self._coordinator.charging_reservations.get(robot.robot_id)
                dock_location = dock.location if dock is not None else None
                if self._coordinator.charge_tick(robot.robot_id):
                    self._charging_events += 1
                    self._log("charging_completed", robot_id=robot.robot_id, battery=robot.battery)
                    self._log("charging_dock_released", robot_id=robot.robot_id)
                    if (
                        dock_location is not None
                        and self._charging_access_needed(robot.robot_id)
                    ):
                        before_battery = robot.battery
                        if self._coordinator.depart_charging_dock(
                            robot.robot_id, dock_location
                        ):
                            self._charging_departures.add(robot.robot_id)
                            self._log(
                                "charging_dock_departed",
                                robot_id=robot.robot_id,
                                position=list(robot.position.get_position()),
                            )
                            self._log(
                                "movement_completed",
                                robot_id=robot.robot_id,
                                position=list(robot.position.get_position()),
                                battery=robot.battery,
                            )
                            self._log(
                                "battery_consumed",
                                robot_id=robot.robot_id,
                                amount=before_battery - robot.battery,
                            )
                continue
            if robot.state is RobotStatus.SEEKING_CHARGE:
                self._log("charging_travel_started", robot_id=robot.robot_id)
                before_battery = robot.battery
                before_state = robot.state
                self._coordinator.advance_charging_travel(robot.robot_id)
                if robot.state is RobotStatus.CHARGING and before_state is not RobotStatus.CHARGING:
                    self._log("charging_started", robot_id=robot.robot_id)
                if robot.battery != before_battery:
                    self._log("battery_consumed", robot_id=robot.robot_id, amount=before_battery - robot.battery)
                continue
            if robot.state is RobotStatus.IDLE and robot.requires_charging:
                dock = self._coordinator.handle_low_battery(robot.robot_id, self._order_manager)
                self._log("low_battery_detected", robot_id=robot.robot_id, battery=robot.battery)
                if dock is not None:
                    self._log("charging_dock_reserved", robot_id=robot.robot_id, position=list(dock.location.get_position()))
            elif robot.state is RobotStatus.WAITING and robot.requires_charging:
                self._coordinator.request_charging(robot.robot_id)

    def _charging_access_needed(self, charged_robot_id: str) -> bool:
        """Return whether another live robot needs a charging dock."""
        return any(
            robot.robot_id != charged_robot_id
            and robot.state is not RobotStatus.FAULTED
            and robot.requires_charging
            and robot.state in {
                RobotStatus.IDLE,
                RobotStatus.WAITING,
                RobotStatus.SEEKING_CHARGE,
            }
            for robot in self._robots
        )

    def _assign_pending_orders(self) -> None:
        for order in self._order_manager.pending_orders:
            if order.order_id in self._unreachable_orders:
                continue
            robot = self._order_manager.select_robot(order)
            if robot is None:
                eligible = [
                    candidate for candidate in self._robots
                    if candidate.current_order is None
                    and candidate.state is RobotStatus.IDLE
                    and candidate.can_carry(order.load_size)
                ]
                if eligible and not any(
                    self._order_is_reachable(candidate, order) for candidate in eligible
                ):
                    self._unreachable_orders.add(order.order_id)
                continue
            if not self._order_is_reachable(robot, order):
                self._unreachable_orders.add(order.order_id)
                continue
            self._order_manager.assign_order(order, self._current_tick)
            self._coordinator.invalidate_route(robot.robot_id)
            self._log("order_assigned", order_id=order.order_id, robot_id=robot.robot_id)

    def _order_is_reachable(self, robot: Robot, order) -> bool:
        pickup_route = self._planner.find_route(
            robot.position, order.pickup, self._scenario.warehouse, robot
        )
        delivery_route = self._planner.find_route(
            order.pickup, order.delivery, self._scenario.warehouse, robot
        )
        return pickup_route is not None and delivery_route is not None

    def _execute_robot_tasks(self) -> None:
        for robot in self._robots:
            if robot.robot_id in self._charging_departures:
                continue
            if robot.state is RobotStatus.FAULTED:
                continue
            if robot.get_type() == "DroneScanner":
                if robot.state in {RobotStatus.CHARGING, RobotStatus.SEEKING_CHARGE}:
                    continue
                if not robot._can_consume_movement_energy():
                    self._coordinator.handle_low_battery(robot.robot_id, self._order_manager)
                    continue
                self._scan_results[robot.robot_id] = robot.perform_task(
                    self._scenario.warehouse
                )
                robot._consume_movement_energy()
                self._drone_scans += 1
                self._scanned_cells += len(self._scan_results[robot.robot_id])
                self._log("scan_performed", robot_id=robot.robot_id, cells=len(self._scan_results[robot.robot_id]))
                continue
            if robot.current_order is not None:
                if robot.requires_charging:
                    self._coordinator.handle_low_battery(robot.robot_id, self._order_manager)
                    continue
                before_position = robot.position.get_position()
                before_order_status = robot.current_order.status.value
                target = (
                    robot.current_order.pickup
                    if before_order_status == "assigned"
                    else robot.current_order.delivery
                )
                self._log(
                    "movement_requested",
                    robot_id=robot.robot_id,
                    target=list(target.get_position()),
                )
                before_battery = robot.battery
                robot.perform_task(self._coordinator, self._order_manager, self._current_tick)
                if robot.position.get_position() != before_position:
                    self._log("movement_approved", robot_id=robot.robot_id)
                    self._log("movement_completed", robot_id=robot.robot_id, position=list(robot.position.get_position()), battery=robot.battery)
                elif robot.position.get_position() != target.get_position():
                    self._log("movement_refused", robot_id=robot.robot_id, target=list(target.get_position()))
                if robot.battery != before_battery:
                    self._log("battery_consumed", robot_id=robot.robot_id, amount=before_battery - robot.battery)
                if before_order_status == "assigned" and robot.current_order is not None and robot.current_order.status.value == "in_progress":
                    self._log("package_picked_up", robot_id=robot.robot_id, order_id=robot.current_order.order_id)
                if robot.current_order is None:
                    self._log("order_delivered", robot_id=robot.robot_id, completion_tick=self._current_tick)

    def _process_deadlocks(self) -> None:
        if not self._coordinator.detect_deadlock():
            return
        self._deadlocks_detected += 1
        self._log("deadlock_detected", cycle=list(self._coordinator.last_deadlock_cycle))
        victim = self._coordinator.resolve_deadlock()
        self._log("deadlock_recovery_attempted", status=self._coordinator.last_deadlock_status)
        if self._coordinator.last_deadlock_status == "unresolved":
            self._deadlocks_unresolved += 1
            self._log("deadlock_unresolved")
            self._terminate("unresolvable_deadlock")
        elif self._coordinator.last_deadlock_status == "recovered":
            self._log("deadlock_resolved", victim=victim)

    def _evaluate_termination(self) -> None:
        charging = any(
            robot.state in {RobotStatus.SEEKING_CHARGE, RobotStatus.CHARGING}
            for robot in self._robots
        )
        if all(order.status.value == "delivered" for order in self._scenario.orders):
            future_events = any(
                order.order_id not in self._registered_orders
                or order.created_tick > self._current_tick
                for order in self._scenario.orders
            ) or any(event.tick > self._current_tick for event in self._scenario.faults)
            future_events = future_events or any(
                event.tick > self._current_tick for event in self._scenario.recoveries
            )
            future_events = future_events or any(
                tick > self._current_tick
                for tick in self._random_recovery_ticks.values()
            )
            if not future_events and not charging:
                self._terminate("all_orders_delivered")
                return
        if self._current_tick + 1 >= self._max_ticks:
            self._terminate("maximum_ticks_reached")
            return
        pending = self._order_manager.pending_orders
        future_orders = any(
            order.order_id not in self._registered_orders for order in self._scenario.orders
        )
        active = any(robot.current_order is not None for robot in self._robots)
        if pending and not active and not charging and not future_orders:
            if any(event.tick > self._current_tick for event in self._scenario.recoveries) or any(
                tick > self._current_tick
                for tick in self._random_recovery_ticks.values()
            ):
                return
            if all(order.order_id in self._unreachable_orders for order in pending):
                self._terminate("unreachable_orders")
            elif (
                not any(robot.state is RobotStatus.IDLE for robot in self._robots)
                and not any(
                    robot.state is RobotStatus.FAULTED
                    and self._fault_detected_ticks.get(robot.robot_id) == self._current_tick
                    for robot in self._robots
                )
            ):
                self._terminate("no_eligible_robot")

    def _terminate(self, reason: str) -> None:
        self._terminated = True
        self._termination_reason = reason
        self._log("simulation_terminated", reason=reason)

    def _log(self, name: str, **details) -> None:
        self._logger.record(self._current_tick, name, **details)
