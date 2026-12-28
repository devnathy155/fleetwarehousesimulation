"""Centralised movement authorisation and collision prevention."""

from types import MappingProxyType

from warehouse_sim.grid import GridCell
from warehouse_sim.charging_dock import ChargingDock
from warehouse_sim.enums import RobotStatus
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.routing.iterative_planner import IterativePlanner
from warehouse_sim.routing.route_planner import RoutePlanner
from warehouse_sim.warehouse import Warehouse

Coordinate = tuple[int, int]
LayerKey = tuple[str, Coordinate]


class MovementCoordinator:
    """Own robot occupancy and reservations outside immutable GridCell data.

    Movement is sequential. ``reserve_move`` authorises one adjacent target;
    ``execute_move`` consumes that reservation. ``request_move`` may receive a
    farther route goal, but executes only its next adjacent step, so every
    actual position change still passes collision and capability checks.
    """

    __slots__ = (
        "_warehouse", "_route_planner", "_robots", "_occupancy",
        "_reservations", "_last_conflict", "_last_alternative_route",
        "_charging_docks", "_charging_routes",
        "_planned_routes",
        "_waiting_for", "_waiting_targets", "_fault_reasons",
        "_last_deadlock_cycle", "_last_deadlock_status",
        "_deadlocks_resolved", "_deadlock_attempts", "_attempted_deadlocks",
    )

    def __init__(
        self,
        warehouse: Warehouse,
        robots: list[Robot] | None = None,
        route_planner: RoutePlanner | None = None,
    ) -> None:
        if not isinstance(warehouse, Warehouse):
            raise TypeError("warehouse must be a Warehouse")
        if robots is not None and not isinstance(robots, list):
            raise TypeError("robots must be a list of Robot objects")
        self._warehouse = warehouse
        self._route_planner = route_planner or IterativePlanner()
        if not isinstance(self._route_planner, RoutePlanner):
            raise TypeError("route_planner must be a RoutePlanner")
        self._robots: dict[str, Robot] = {}
        self._occupancy: dict[LayerKey, str] = {}
        self._reservations: dict[LayerKey, str] = {}
        self._last_conflict: Coordinate | None = None
        self._last_alternative_route: tuple[GridCell, ...] = ()
        self._charging_docks: dict[str, ChargingDock] = {}
        self._charging_routes: dict[str, tuple[GridCell, ...]] = {}
        self._planned_routes: dict[str, tuple[GridCell, ...]] = {}
        self._waiting_for: dict[str, str] = {}
        self._waiting_targets: dict[str, Coordinate] = {}
        self._fault_reasons: dict[str, str] = {}
        self._last_deadlock_cycle: tuple[str, ...] = ()
        self._last_deadlock_status = "none"
        self._deadlocks_resolved = 0
        self._deadlock_attempts = 0
        self._attempted_deadlocks: set[frozenset[str]] = set()
        for robot in robots or []:
            self.register_robot(robot)

    @property
    def warehouse(self) -> Warehouse:
        return self._warehouse

    @property
    def occupancy(self) -> MappingProxyType:
        return MappingProxyType(self._occupancy)

    @property
    def reservations(self) -> MappingProxyType:
        return MappingProxyType(self._reservations)

    @property
    def last_conflict(self) -> Coordinate | None:
        return self._last_conflict

    @property
    def last_alternative_route(self) -> tuple[GridCell, ...]:
        return self._last_alternative_route

    @property
    def planned_routes(self) -> MappingProxyType:
        """Return protected snapshots of currently retained task routes."""
        return MappingProxyType(self._planned_routes)

    def invalidate_route(self, robot_id: str) -> None:
        """Discard a robot's retained task route after a state change."""
        if not isinstance(robot_id, str):
            raise TypeError("robot_id must be a string")
        self.get_robot(robot_id)
        self._planned_routes.pop(robot_id, None)

    @property
    def charging_reservations(self) -> MappingProxyType:
        """Return a read-only view of robot-to-dock assignments."""
        return MappingProxyType(self._charging_docks)

    @property
    def waiting_for(self) -> MappingProxyType:
        """Return a read-only robot-to-blocker view for deadlock analysis."""
        return MappingProxyType(self._waiting_for)

    @property
    def fault_reasons(self) -> MappingProxyType:
        """Return recorded fault reasons without exposing mutable state."""
        return MappingProxyType(self._fault_reasons)

    @property
    def last_deadlock_cycle(self) -> tuple[str, ...]:
        """Return the most recently detected deadlock cycle."""
        return self._last_deadlock_cycle

    @property
    def last_deadlock_status(self) -> str:
        """Return ``none``, ``detected``, ``recovered`` or ``unresolved``."""
        return self._last_deadlock_status

    @property
    def deadlocks_resolved(self) -> int:
        """Return only physically recovered deadlock count."""
        return self._deadlocks_resolved

    @property
    def deadlock_attempts(self) -> int:
        """Return the number of recovery attempts made this coordinator run."""
        return self._deadlock_attempts

    def begin_tick(self) -> None:
        """Start a new simulation tick and permit new recovery attempts."""
        self._attempted_deadlocks.clear()

    def register_robot(self, robot: Robot) -> None:
        """Register a robot and reserve its initial layer-specific cell."""
        if not isinstance(robot, Robot):
            raise TypeError("robot must be a Robot")
        if robot.robot_id in self._robots:
            raise ValueError(f"duplicate robot identifier: {robot.robot_id}")
        position = robot.position
        if not self._warehouse.grid.in_bounds(*position.get_position()):
            raise ValueError("robot position is outside the warehouse grid")
        canonical = self._warehouse.get_cell(*position.get_position())
        if not robot.can_enter(canonical):
            raise ValueError("robot cannot occupy its initial cell")
        key = self._key(robot, canonical)
        if key in self._occupancy or key in self._reservations:
            raise ValueError("another robot occupies the same layer and cell")
        self._robots[robot.robot_id] = robot
        self._occupancy[key] = robot.robot_id

    def get_robot(self, robot_id: str) -> Robot:
        if not isinstance(robot_id, str):
            raise TypeError("robot_id must be a string")
        try:
            return self._robots[robot_id]
        except KeyError as error:
            raise ValueError(f"unknown robot identifier: {robot_id}") from error

    def reserve_move(self, robot_id: str, destination: GridCell) -> bool:
        """Reserve one adjacent destination without changing robot position."""
        robot = self.get_robot(robot_id)
        target = self._canonical_destination(destination)
        self._last_conflict = None
        current = robot.position
        if target.get_position() == current.get_position():
            return True
        if not self._is_adjacent(current, target):
            raise ValueError("reserve_move requires an adjacent destination")
        if robot.state in {RobotStatus.CHARGING, RobotStatus.FAULTED}:
            return False
        if not robot._can_consume_movement_energy():
            self._last_conflict = target.get_position()
            return False
        if not robot.can_enter(target):
            return False
        key = self._key(robot, target)
        conflict = self._occupancy.get(key) or self._reservations.get(key)
        if conflict is not None and conflict != robot.robot_id:
            self._last_conflict = target.get_position()
            self._record_wait(robot.robot_id, conflict, target.get_position())
            return False
        self._reservations[key] = robot.robot_id
        self._clear_wait(robot.robot_id)
        self._attempted_deadlocks.clear()
        return True

    def execute_move(self, robot_id: str, destination: GridCell) -> bool:
        """Consume the caller's reservation and apply one authorised move."""
        robot = self.get_robot(robot_id)
        target = self._canonical_destination(destination)
        current = robot.position
        if target.get_position() == current.get_position():
            return True
        if robot.state in {RobotStatus.CHARGING, RobotStatus.FAULTED}:
            return False
        if not robot._can_consume_movement_energy():
            return False
        key = self._key(robot, target)
        if self._reservations.get(key) != robot.robot_id:
            return False
        if self._occupancy.get(key) not in (None, robot.robot_id):
            self._reservations.pop(key, None)
            blocker = self._occupancy[key]
            self._record_wait(robot.robot_id, blocker, target.get_position())
            return False
        old_key = self._key(robot, current)
        robot._apply_authorized_position(target)
        robot._consume_movement_energy()
        self._occupancy.pop(old_key, None)
        self._occupancy[key] = robot.robot_id
        self._reservations.pop(key, None)
        self._clear_wait(robot.robot_id)
        self._attempted_deadlocks.clear()
        return True

    def release_reservation(self, robot_id: str, destination: GridCell) -> None:
        """Release a reservation only when it belongs to the caller."""
        robot = self.get_robot(robot_id)
        target = self._canonical_destination(destination)
        key = self._key(robot, target)
        owner = self._reservations.get(key)
        if owner is None:
            raise ValueError("movement reservation does not exist")
        if owner != robot.robot_id:
            raise ValueError("robot does not own the movement reservation")
        del self._reservations[key]

    def request_move(
        self, robot_id: str, destination: GridCell, allow_alternative: bool = True
    ) -> bool:
        """Attempt a step, planning one alternative step if refused."""
        robot = self.get_robot(robot_id)
        target = self._canonical_destination(destination)
        self._last_conflict = None
        self._last_alternative_route = ()
        if target.get_position() == robot.position.get_position():
            self._planned_routes.pop(robot.robot_id, None)
            return True
        if self._is_adjacent(robot.position, target):
            self._planned_routes.pop(robot.robot_id, None)
            if self.reserve_move(robot_id, target):
                return self.execute_move(robot_id, target)
            return False
        if not allow_alternative:
            raise ValueError("non-adjacent request requires route planning")
        excluded = {
            position
            for (layer, position), owner in self._occupancy.items()
            if layer == robot.movement_layer and owner != robot.robot_id
        }
        excluded.update(
            position
            for (layer, position), owner in self._reservations.items()
            if layer == robot.movement_layer and owner != robot.robot_id
        )
        excluded.discard(robot.position.get_position())
        route = self._planned_routes.get(robot.robot_id)
        if (
            route is None
            or len(route) < 2
            or route[0].get_position() != robot.position.get_position()
            or route[-1].get_position() != target.get_position()
            or any(
                not self._warehouse.grid.in_bounds(*cell.get_position())
                or not robot.can_enter(cell)
                for cell in route[1:]
            )
        ):
            route = self._route_planner.find_route(
                robot.position, target, self._warehouse, robot, excluded=excluded
            )
            if route is not None:
                self._planned_routes[robot.robot_id] = tuple(route)
        if route is None or len(route) < 2:
            self._planned_routes.pop(robot.robot_id, None)
            return False
        self._last_alternative_route = tuple(route)
        next_step = route[1]
        if not self.reserve_move(robot_id, next_step):
            self._planned_routes.pop(robot.robot_id, None)
            return False
        moved = self.execute_move(robot_id, next_step)
        if moved:
            remaining = tuple(route[1:])
            if len(remaining) >= 2:
                self._planned_routes[robot.robot_id] = remaining
            else:
                self._planned_routes.pop(robot.robot_id, None)
        else:
            self._planned_routes.pop(robot.robot_id, None)
        return moved

    def select_charging_dock(self, robot_id: str) -> ChargingDock | None:
        """Reserve the nearest energy-reachable dock for a robot.

        Distances are shortest traversable BFS distances. Candidate docks are
        considered in Warehouse's deterministic coordinate order, and a dock
        is reserved only after a route fits the robot's remaining battery.
        """
        robot = self.get_robot(robot_id)
        existing = self._charging_docks.get(robot.robot_id)
        if existing is not None:
            return existing
        if robot.current_order is not None:
            raise ValueError("robot must not retain an order while seeking charge")
        if robot.state not in {
            RobotStatus.IDLE, RobotStatus.WAITING, RobotStatus.SEEKING_CHARGE
        }:
            raise ValueError("robot is not available to seek charging")
        if robot.state is not RobotStatus.SEEKING_CHARGE:
            robot._set_state(RobotStatus.SEEKING_CHARGE)

        excluded = self._occupied_coordinates(robot)
        for dock in self._warehouse.get_available_docks():
            route = self._shortest_route_to_dock(robot, dock.location, excluded)
            if route is None:
                continue
            required = (len(route) - 1) * robot.movement_energy_cost
            if required > robot.battery:
                continue
            try:
                dock.reserve(robot.robot_id)
            except ValueError:
                continue
            self._charging_docks[robot.robot_id] = dock
            self._charging_routes[robot.robot_id] = tuple(route)
            return dock
        robot._set_state(RobotStatus.WAITING)
        return None

    def request_charging(self, robot_id: str, order_manager=None) -> ChargingDock | None:
        """Requeue a robot's order and begin a controlled charging request."""
        robot = self.get_robot(robot_id)
        self._planned_routes.pop(robot_id, None)
        if order_manager is not None:
            from warehouse_sim.order_manager import OrderManager

            if not isinstance(order_manager, OrderManager):
                raise TypeError("order_manager must be an OrderManager")
        if robot.current_order is not None:
            if order_manager is None:
                raise ValueError(
                    "order_manager is required to requeue the current order"
                )
            order_manager.recover_robot_for_charging(robot_id)
        return self.select_charging_dock(robot_id)

    def handle_low_battery(self, robot_id: str, order_manager=None) -> ChargingDock | None:
        """Start recovery when the robot is at or below its configured threshold."""
        robot = self.get_robot(robot_id)
        if not robot.requires_charging:
            return None
        return self.request_charging(robot_id, order_manager)

    def advance_charging_travel(self, robot_id: str) -> bool:
        """Execute at most one authorised step toward the reserved dock."""
        robot = self.get_robot(robot_id)
        dock = self._charging_docks.get(robot.robot_id)
        if dock is None:
            raise ValueError("robot has no reserved charging dock")
        if robot.state is RobotStatus.CHARGING:
            return False
        if robot.state is not RobotStatus.SEEKING_CHARGE:
            raise ValueError("robot must be seeking charge")
        if robot.position.get_position() == dock.location.get_position():
            self.start_charging(robot_id)
            return True

        route = self._charging_routes.get(robot.robot_id, ())
        next_step = None
        if len(route) >= 2 and route[0].get_position() == robot.position.get_position():
            next_step = route[1]
        if next_step is None:
            route = self._shortest_route_to_dock(
                robot, dock.location, self._occupied_coordinates(robot)
            )
            if route is None or len(route) < 2:
                return False
            next_step = route[1]
            self._charging_routes[robot.robot_id] = tuple(route)
        if not self.request_move(robot_id, next_step, allow_alternative=False):
            return False
        updated_route = self._charging_routes.get(robot.robot_id, ())
        if updated_route and len(updated_route) >= 2:
            self._charging_routes[robot.robot_id] = updated_route[1:]
        if robot.position.get_position() == dock.location.get_position():
            self.start_charging(robot_id)
        return True

    def travel_to_charging_dock(
        self, robot_id: str, max_steps: int | None = None
    ) -> bool:
        """Advance charging travel with a finite per-call safety bound."""
        if max_steps is None:
            max_steps = self._warehouse.grid.width * self._warehouse.grid.height * 2
        if isinstance(max_steps, bool) or not isinstance(max_steps, int):
            raise TypeError("max_steps must be an integer")
        if max_steps < 0:
            raise ValueError("max_steps must be non-negative")
        for _ in range(max_steps):
            robot = self.get_robot(robot_id)
            if robot.state is RobotStatus.CHARGING:
                return True
            if not self.advance_charging_travel(robot_id):
                return False
        return self.get_robot(robot_id).state is RobotStatus.CHARGING

    def start_charging(self, robot_id: str) -> None:
        """Enter CHARGING only at the robot's owned reserved dock."""
        robot = self.get_robot(robot_id)
        dock = self._charging_docks.get(robot.robot_id)
        if dock is None:
            raise ValueError("robot has no reserved charging dock")
        if robot.position.get_position() != dock.location.get_position():
            raise ValueError("robot has not reached its reserved charging dock")
        if dock.reserved_by != robot.robot_id:
            raise ValueError("robot does not own the charging-dock reservation")
        robot._begin_charging()

    def charge_tick(self, robot_id: str) -> bool:
        """Apply one charging tick and release the dock on completion."""
        robot = self.get_robot(robot_id)
        dock = self._charging_docks.get(robot.robot_id)
        if dock is None:
            raise ValueError("robot has no reserved charging dock")
        if robot.state is not RobotStatus.CHARGING:
            raise ValueError("robot is not charging")
        complete = robot._apply_charging_tick()
        if complete:
            dock.release(robot.robot_id)
            del self._charging_docks[robot.robot_id]
            self._charging_routes.pop(robot.robot_id, None)
            robot._set_state(RobotStatus.IDLE)
        return complete

    def depart_charging_dock(
        self, robot_id: str, dock_location: GridCell
    ) -> bool:
        """Move a charged robot one safe step away from its released dock.

        Departure is deliberately explicit: callers invoke it only when
        another robot needs access. The first legal geometric neighbour is
        selected in Grid's deterministic ordering. All movement still passes
        the normal reservation and energy checks; no movement means ``False``
        and the robot remains safely at the dock.
        """
        robot = self.get_robot(robot_id)
        if not isinstance(dock_location, GridCell):
            raise TypeError("dock_location must be a GridCell")
        if robot.position.get_position() != dock_location.get_position():
            raise ValueError("robot is not at the charging dock location")
        if robot.state is RobotStatus.FAULTED:
            return False
        if robot.state is not RobotStatus.IDLE:
            raise ValueError("robot must be idle before leaving a charging dock")
        self.invalidate_route(robot_id)
        for neighbour in self._warehouse.grid.get_neighbors(robot.position):
            key = self._key(robot, neighbour)
            if self._occupancy.get(key) not in (None, robot.robot_id):
                continue
            if self._reservations.get(key) not in (None, robot.robot_id):
                continue
            if not robot.can_enter(neighbour):
                continue
            if self.reserve_move(robot_id, neighbour) and self.execute_move(
                robot_id, neighbour
            ):
                self.invalidate_route(robot_id)
                return True
        return False

    def report_fault(
        self, robot_id: str, reason: str, order_manager=None
    ) -> None:
        """Place a robot into FAULTED without changing its physical location.

        Any active order is requeued through OrderManager before the fault is
        recorded. Temporary movement and charging reservations are cancelled;
        the robot's occupancy remains registered so other robots cannot enter
        its physical location until explicit recovery.
        """
        robot = self.get_robot(robot_id)
        self._planned_routes.pop(robot_id, None)
        if not isinstance(reason, str):
            raise TypeError("reason must be a string")
        if not reason.strip():
            raise ValueError("reason must not be empty")
        manager = self._validate_order_manager(order_manager)
        if robot.current_order is not None:
            if manager is None:
                raise ValueError(
                    "order_manager is required to recover the current order"
                )
            manager.recover_robot_for_charging(robot_id)
        dock = self._charging_docks.get(robot.robot_id)
        if dock is not None:
            if dock.reserved_by != robot.robot_id:
                raise ValueError("robot does not own its charging-dock reservation")
            dock.release(robot.robot_id)
            del self._charging_docks[robot.robot_id]
            self._charging_routes.pop(robot.robot_id, None)
        self._remove_robot_reservations(robot.robot_id)
        self._clear_wait(robot.robot_id)
        self._clear_waiters_for(robot.robot_id)
        self._fault_reasons[robot.robot_id] = reason.strip()
        robot._set_state(RobotStatus.FAULTED)

    def recover_from_fault(self, robot_id: str) -> None:
        """Explicitly leave FAULTED without restoring battery or teleporting."""
        robot = self.get_robot(robot_id)
        self._planned_routes.pop(robot_id, None)
        if robot.state is not RobotStatus.FAULTED:
            raise ValueError("robot is not faulted")
        if robot.current_order is not None:
            raise ValueError("faulted robot still owns an order")
        self._fault_reasons.pop(robot.robot_id, None)
        robot._set_state(
            RobotStatus.WAITING if robot.requires_charging else RobotStatus.IDLE
        )

    def detect_deadlock(self) -> bool:
        """Detect a cycle in the deterministic movement wait-for graph."""
        cycle = self._find_deadlock_cycle()
        self._last_deadlock_cycle = cycle
        self._last_deadlock_status = "detected" if cycle else "none"
        return bool(cycle)

    def resolve_deadlock(self) -> str | None:
        """Cancel one deterministic victim's temporary wait state.

        Resolution does not move a robot, change battery, or force a route. It
        removes the lexicographically greatest robot in the detected cycle
        from the wait graph and releases only that robot's reservations, so a
        later simulation tick can retry movement safely.
        """
        cycle = self._find_deadlock_cycle()
        self._last_deadlock_cycle = cycle
        if not cycle:
            self._last_deadlock_status = "none"
            return None
        cycle_key = frozenset(cycle)
        if cycle_key in self._attempted_deadlocks:
            self._last_deadlock_status = "already_attempted"
            return None
        self._attempted_deadlocks.add(cycle_key)
        self._deadlock_attempts += 1
        waiting_targets = {
            robot_id: self._waiting_targets.get(robot_id)
            for robot_id in cycle
        }
        for candidate_id in sorted(cycle, reverse=True):
            if self._attempt_yield(candidate_id):
                self._clear_wait(candidate_id)
                self._clear_waiters_for(candidate_id)
                self._replan_cycle_requests(cycle, waiting_targets, candidate_id)
                remaining = self._find_deadlock_cycle()
                self._last_deadlock_cycle = remaining
                if not remaining or not (set(remaining) & set(cycle)):
                    self._last_deadlock_status = "recovered"
                    self._deadlocks_resolved += 1
                    return candidate_id
        self._last_deadlock_status = "unresolved"
        return None

    def _attempt_yield(self, robot_id: str) -> bool:
        """Move a candidate into the first safe adjacent cell, if possible."""
        robot = self.get_robot(robot_id)
        if robot.state in {RobotStatus.FAULTED, RobotStatus.CHARGING}:
            return False
        for neighbor in self._warehouse.grid.get_neighbors(robot.position):
            key = self._key(robot, neighbor)
            if self._occupancy.get(key) not in (None, robot.robot_id):
                continue
            if self._reservations.get(key) not in (None, robot.robot_id):
                continue
            if not robot.can_enter(neighbor):
                continue
            if not robot._can_consume_movement_energy():
                continue
            if self.reserve_move(robot_id, neighbor) and self.execute_move(
                robot_id, neighbor
            ):
                self._planned_routes.pop(robot_id, None)
                return True
        return False

    def _replan_cycle_requests(
        self,
        cycle: tuple[str, ...],
        waiting_targets: dict[str, Coordinate | None],
        yielded_robot: str,
    ) -> None:
        """Retry affected requests after the yielding movement succeeds."""
        for robot_id in sorted(cycle):
            if robot_id == yielded_robot:
                continue
            target = waiting_targets.get(robot_id)
            if target is None:
                continue
            robot = self.get_robot(robot_id)
            if robot.state is RobotStatus.FAULTED:
                continue
            self.request_move(
                robot_id, self._warehouse.get_cell(*target), allow_alternative=True
            )

    def _record_wait(
        self, robot_id: str, blocker_id: str, target: Coordinate
    ) -> None:
        if blocker_id in self._robots and blocker_id != robot_id:
            self._waiting_for[robot_id] = blocker_id
            self._waiting_targets[robot_id] = target

    def _clear_wait(self, robot_id: str) -> None:
        self._waiting_for.pop(robot_id, None)
        self._waiting_targets.pop(robot_id, None)

    def _clear_waiters_for(self, robot_id: str) -> None:
        for waiting_robot, blocker in tuple(self._waiting_for.items()):
            if blocker == robot_id:
                self._clear_wait(waiting_robot)

    def _remove_robot_reservations(self, robot_id: str) -> None:
        for key, owner in tuple(self._reservations.items()):
            if owner == robot_id:
                del self._reservations[key]

    def _find_deadlock_cycle(self) -> tuple[str, ...]:
        for start in sorted(self._waiting_for):
            path: list[str] = []
            current = start
            while current in self._waiting_for:
                if current in path:
                    return tuple(path[path.index(current):])
                path.append(current)
                current = self._waiting_for[current]
        return ()

    @staticmethod
    def _validate_order_manager(order_manager):
        if order_manager is None:
            return None
        from warehouse_sim.order_manager import OrderManager

        if not isinstance(order_manager, OrderManager):
            raise TypeError("order_manager must be an OrderManager")
        return order_manager

    def _occupied_coordinates(self, robot: Robot) -> set[Coordinate]:
        """Return other same-layer occupied or reserved coordinates."""
        excluded = {
            position
            for (layer, position), owner in self._occupancy.items()
            if layer == robot.movement_layer and owner != robot.robot_id
        }
        excluded.update(
            position
            for (layer, position), owner in self._reservations.items()
            if layer == robot.movement_layer and owner != robot.robot_id
        )
        excluded.discard(robot.position.get_position())
        return excluded

    def _shortest_route_to_dock(
        self,
        robot: Robot,
        dock_location: GridCell,
        excluded: set[Coordinate],
    ) -> list[GridCell] | None:
        """Find a deterministic shortest traversable route by BFS."""
        from collections import deque

        start = self._warehouse.get_cell(*robot.position.get_position())
        destination = self._warehouse.get_cell(*dock_location.get_position())
        if not robot.can_enter(start) or not robot.can_enter(destination):
            return None
        start_position = start.get_position()
        destination_position = destination.get_position()
        queue = deque([(start, [start])])
        visited = {start_position}
        while queue:
            current, route = queue.popleft()
            if current.get_position() == destination_position:
                return route
            for neighbor in self._warehouse.grid.get_neighbors(current):
                position = neighbor.get_position()
                if position in visited or position in excluded:
                    continue
                if not robot.can_enter(neighbor):
                    continue
                visited.add(position)
                queue.append((neighbor, [*route, neighbor]))
        return None

    def _canonical_destination(self, destination: GridCell) -> GridCell:
        if not isinstance(destination, GridCell):
            raise TypeError("destination must be a GridCell")
        position = destination.get_position()
        if not self._warehouse.grid.in_bounds(*position):
            raise ValueError("destination is outside the warehouse grid")
        return self._warehouse.get_cell(*position)

    @staticmethod
    def _is_adjacent(first: GridCell, second: GridCell) -> bool:
        return abs(first.x - second.x) + abs(first.y - second.y) == 1

    @staticmethod
    def _key(robot: Robot, cell: GridCell) -> LayerKey:
        return robot.movement_layer, cell.get_position()

    def __repr__(self) -> str:
        return (
            f"MovementCoordinator(robots={len(self._robots)}, "
            f"reservations={len(self._reservations)})"
        )
