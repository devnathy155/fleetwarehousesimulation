"""Order queue and deterministic robot-assignment management."""

from collections import deque

from warehouse_sim.enums import OrderStatus, RobotStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.order import Order
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.warehouse import Warehouse


class OrderManager:
    """Own order collections and coordinate controlled robot assignment."""

    __slots__ = ("_warehouse", "_robots", "_orders", "_pending", "_completed")

    def __init__(self, warehouse: Warehouse, robots: list[Robot]) -> None:
        if not isinstance(warehouse, Warehouse):
            raise TypeError("warehouse must be a Warehouse")
        if not isinstance(robots, list):
            raise TypeError("robots must be a list of Robot objects")
        robot_ids: set[str] = set()
        for robot in robots:
            if not isinstance(robot, Robot):
                raise TypeError("each item in robots must be a Robot")
            if robot.robot_id in robot_ids:
                raise ValueError(f"duplicate robot identifier: {robot.robot_id}")
            robot_ids.add(robot.robot_id)
        self._warehouse = warehouse
        self._robots = tuple(robots)
        self._orders: dict[str, Order] = {}
        self._pending: deque[Order] = deque()
        self._completed: list[Order] = []

    @property
    def warehouse(self) -> Warehouse:
        return self._warehouse

    @property
    def robots(self) -> tuple[Robot, ...]:
        return self._robots

    @property
    def pending_orders(self) -> tuple[Order, ...]:
        return tuple(self._pending)

    @property
    def completed_orders(self) -> tuple[Order, ...]:
        return tuple(self._completed)

    def add_order(self, order: Order) -> None:
        """Register a new pending order once."""
        if not isinstance(order, Order):
            raise TypeError("order must be an Order")
        if order.order_id in self._orders:
            raise ValueError(f"duplicate order identifier: {order.order_id}")
        if order.status is not OrderStatus.PENDING:
            raise ValueError("only pending orders can be registered")
        self._orders[order.order_id] = order
        self._pending.append(order)

    def get_order(self, order_id: str) -> Order:
        if not isinstance(order_id, str):
            raise TypeError("order_id must be a string")
        try:
            return self._orders[order_id]
        except KeyError as error:
            raise ValueError(f"unknown order identifier: {order_id}") from error

    def get_next_order(self) -> Order | None:
        """Peek at the oldest pending order without removing it."""
        return self._pending[0] if self._pending else None

    def get_assigned_orders(self) -> tuple[Order, ...]:
        return tuple(
            order for order in self._orders.values()
            if order.status is OrderStatus.ASSIGNED
        )

    def get_in_progress_orders(self) -> tuple[Order, ...]:
        return tuple(
            order for order in self._orders.values()
            if order.status is OrderStatus.IN_PROGRESS
        )

    def select_robot(self, order: Order) -> Robot | None:
        """Return the closest suitable idle robot, with stable tie-breaking."""
        if not isinstance(order, Order):
            raise TypeError("order must be an Order")
        candidates: list[tuple[int, float, str, Robot]] = []
        for robot in self._robots:
            if robot.current_order is not None or robot.state is not RobotStatus.IDLE:
                continue
            if not robot.can_carry(order.load_size):
                continue
            distance = self._shortest_distance(robot.position, order.pickup, robot)
            if distance is not None:
                candidates.append((distance, -float(robot.battery), robot.robot_id, robot))
        if not candidates:
            return None
        return min(candidates, key=lambda item: (item[0], item[1], item[2]))[3]

    def assign_order(
        self, order: Order | None = None, assignment_tick: int = 0
    ) -> Order | None:
        """Assign a pending order to the closest suitable available robot."""
        if order is None:
            order = self.get_next_order()
            if order is None:
                return None
        if not isinstance(order, Order):
            raise TypeError("order must be an Order")
        if order.status is not OrderStatus.PENDING or order not in self._pending:
            raise ValueError("order must be pending in this manager")
        robot = self.select_robot(order)
        if robot is None:
            return None
        robot.assign_order(order, assignment_tick)
        self._pending.remove(order)
        return order

    def start_order(self, order_id: str, start_tick: int) -> Order:
        """Move an assigned order to IN_PROGRESS through its owner robot."""
        order = self.get_order(order_id)
        robot = self._owner_for(order)
        robot.start_order(order, start_tick)
        return order

    def mark_delivered(self, order_id: str, completion_tick: int) -> Order:
        """Complete an active order and release its robot."""
        order = self.get_order(order_id)
        robot = self._owner_for(order)
        robot.complete_order(order, completion_tick)
        if order not in self._completed:
            self._completed.append(order)
        return order

    def release_order(self, order_id: str) -> Order:
        """Requeue an assigned or active order and release its robot."""
        order = self.get_order(order_id)
        robot = self._owner_for(order)
        robot.requeue_order(order)
        if order not in self._pending:
            self._pending.append(order)
        return order

    def recover_robot_for_charging(self, robot_id: str) -> Order | None:
        """Requeue a robot's assigned or active order exactly once."""
        if not isinstance(robot_id, str):
            raise TypeError("robot_id must be a string")
        robot = next(
            (candidate for candidate in self._robots
             if candidate.robot_id == robot_id),
            None,
        )
        if robot is None:
            raise ValueError(f"unknown robot identifier: {robot_id}")
        if robot.current_order is None:
            return None
        order = robot.current_order
        if order.status not in {OrderStatus.ASSIGNED, OrderStatus.IN_PROGRESS}:
            raise ValueError("robot's current order cannot be requeued")
        return self.release_order(order.order_id)

    def _owner_for(self, order: Order) -> Robot:
        if order.assigned_robot_id is None:
            raise ValueError("order has no assigned robot")
        for robot in self._robots:
            if robot.robot_id == order.assigned_robot_id:
                return robot
        raise ValueError("assigned robot is not registered with this manager")

    def _shortest_distance(
        self, start: GridCell, destination: GridCell, robot: Robot
    ) -> int | None:
        """Calculate traversable BFS distance without changing DFS planners."""
        if not self._warehouse.grid.in_bounds(*start.get_position()):
            return None
        if not self._warehouse.grid.in_bounds(*destination.get_position()):
            return None
        if not robot.can_enter(start) or not robot.can_enter(destination):
            return None
        start_position = start.get_position()
        destination_position = destination.get_position()
        if start_position == destination_position:
            return 0
        queue: deque[tuple[GridCell, int]] = deque([(start, 0)])
        visited = {start_position}
        while queue:
            current, distance = queue.popleft()
            for neighbor in self._warehouse.grid.get_neighbors(current):
                position = neighbor.get_position()
                if position in visited or not robot.can_enter(neighbor):
                    continue
                if position == destination_position:
                    return distance + 1
                visited.add(position)
                queue.append((neighbor, distance + 1))
        return None

    def __repr__(self) -> str:
        return (
            f"OrderManager(pending={len(self._pending)}, "
            f"completed={len(self._completed)}, robots={len(self._robots)})"
        )
