"""Abstract base class for warehouse robots."""

from abc import ABC, abstractmethod
import math
from numbers import Real
from typing import TYPE_CHECKING

from warehouse_sim.enums import LoadSize, RobotStatus
from warehouse_sim.grid import GridCell

if TYPE_CHECKING:
    from warehouse_sim.order import Order


class Robot(ABC):
    """Common state and behavioural contracts for all robot types."""

    MAX_BATTERY_LEVEL = 100
    DEFAULT_LOW_BATTERY_THRESHOLD = 20
    DEFAULT_MOVEMENT_ENERGY_COST = 1
    DEFAULT_CHARGING_RATE = 25

    __slots__ = (
        "_robot_id",
        "_position",
        "_battery",
        "_state",
        "_movement_layer",
        "_current_order",
        "_low_battery_threshold",
        "_movement_energy_cost",
        "_charging_rate",
    )

    def __init__(
        self,
        robot_id: str,
        position: GridCell,
        battery: int | float,
        movement_layer: str,
        current_order: "Order | None" = None,
        state: RobotStatus = RobotStatus.IDLE,
        low_battery_threshold: int | float = DEFAULT_LOW_BATTERY_THRESHOLD,
        movement_energy_cost: int | float = DEFAULT_MOVEMENT_ENERGY_COST,
        charging_rate: int | float = DEFAULT_CHARGING_RATE,
    ) -> None:
        if not isinstance(robot_id, str):
            raise TypeError("robot_id must be a string")
        if not robot_id.strip():
            raise ValueError("robot_id must not be empty")
        if not isinstance(position, GridCell):
            raise TypeError("position must be a GridCell")
        if isinstance(battery, bool) or not isinstance(battery, Real):
            raise TypeError("battery must be a numeric percentage")
        if not math.isfinite(battery):
            raise ValueError("battery must be finite")
        if not 0 <= battery <= self.MAX_BATTERY_LEVEL:
            raise ValueError(
                f"battery must be between 0 and {self.MAX_BATTERY_LEVEL}"
            )
        if not isinstance(state, RobotStatus):
            raise TypeError("state must be a RobotStatus value")
        if not isinstance(movement_layer, str):
            raise TypeError("movement_layer must be a string")
        if not movement_layer.strip():
            raise ValueError("movement_layer must not be empty")
        self._validate_battery_configuration(
            low_battery_threshold, movement_energy_cost, charging_rate
        )

        self._robot_id = robot_id
        self._position = position
        self._battery = battery
        self._state = state
        self._movement_layer = movement_layer
        self._current_order = current_order
        self._low_battery_threshold = low_battery_threshold
        self._movement_energy_cost = movement_energy_cost
        self._charging_rate = charging_rate

    @property
    def robot_id(self) -> str:
        """Return the robot's identifier."""
        return self._robot_id

    @property
    def position(self) -> GridCell:
        """Return the robot's immutable current GridCell."""
        return self._position

    @property
    def battery(self) -> int:
        """Return the robot's battery percentage."""
        return self._battery

    @property
    def state(self) -> RobotStatus:
        """Return the robot's current state."""
        return self._state

    @property
    def movement_layer(self) -> str:
        """Return the layer on which this robot operates."""
        return self._movement_layer

    @property
    def current_order(self) -> "Order | None":
        """Return the current order, if one has been assigned."""
        return self._current_order

    @property
    def low_battery_threshold(self) -> int | float:
        """Return the configured strict low-battery threshold."""
        return self._low_battery_threshold

    @property
    def movement_energy_cost(self) -> int | float:
        """Return the battery percentage consumed by one successful move."""
        return self._movement_energy_cost

    @property
    def charging_rate(self) -> int | float:
        """Return the battery percentage gained per charging tick."""
        return self._charging_rate

    @property
    def requires_charging(self) -> bool:
        """Return whether battery is strictly below the threshold."""
        return self._battery < self._low_battery_threshold

    @staticmethod
    def _validate_battery_configuration(
        low_battery_threshold: int | float,
        movement_energy_cost: int | float,
        charging_rate: int | float,
    ) -> None:
        for value, name in (
            (low_battery_threshold, "low_battery_threshold"),
            (movement_energy_cost, "movement_energy_cost"),
            (charging_rate, "charging_rate"),
        ):
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"{name} must be numeric")
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if not 0 <= low_battery_threshold <= Robot.MAX_BATTERY_LEVEL:
            raise ValueError("low_battery_threshold must be between 0 and 100")
        for value, name in ((movement_energy_cost, "movement_energy_cost"), (charging_rate, "charging_rate")):
            if value <= 0:
                raise ValueError(f"{name} must be positive")

    def _can_consume_movement_energy(self) -> bool:
        """Return whether one configured movement can be paid for."""
        return self._battery >= self._movement_energy_cost

    def _consume_movement_energy(self) -> None:
        """Consume one movement's energy after movement was authorised."""
        if not self._can_consume_movement_energy():
            raise ValueError("robot has insufficient battery for movement")
        self._battery -= self._movement_energy_cost

    def _set_state(self, state: RobotStatus) -> None:
        """Set a state for a trusted coordinator or order manager."""
        if not isinstance(state, RobotStatus):
            raise TypeError("state must be a RobotStatus value")
        self._state = state

    def _begin_charging(self) -> None:
        """Enter CHARGING after the coordinator verifies dock arrival."""
        if self._state is not RobotStatus.SEEKING_CHARGE:
            raise ValueError("robot must be seeking charge before charging")
        self._state = RobotStatus.CHARGING

    def _apply_charging_tick(self) -> bool:
        """Apply one deterministic tick and return whether charging is complete."""
        if self._state is not RobotStatus.CHARGING:
            raise ValueError("robot must be charging")
        self._battery = min(
            self.MAX_BATTERY_LEVEL, self._battery + self._charging_rate
        )
        return self._battery == self.MAX_BATTERY_LEVEL

    def _perform_order_step(self, coordinator, order_manager, tick: int) -> bool:
        """Execute one controlled pickup or delivery step for the engine."""
        from warehouse_sim.movement_coordinator import MovementCoordinator
        from warehouse_sim.order_manager import OrderManager

        if not isinstance(coordinator, MovementCoordinator):
            raise TypeError("coordinator must be a MovementCoordinator")
        if not isinstance(order_manager, OrderManager):
            raise TypeError("order_manager must be an OrderManager")
        if isinstance(tick, bool) or not isinstance(tick, int) or tick < 0:
            raise ValueError("tick must be a non-negative integer")
        if self._current_order is None:
            return False
        if self._state in {
            RobotStatus.SEEKING_CHARGE, RobotStatus.CHARGING, RobotStatus.FAULTED
        }:
            return False
        order = self._current_order
        if self._state is RobotStatus.PICKING:
            if self.position.get_position() != order.pickup.get_position():
                return coordinator.request_move(self.robot_id, order.pickup)
            self.start_order(order, tick)
            self._state = RobotStatus.DELIVERING
            return True
        if self._state is RobotStatus.DELIVERING:
            if self.position.get_position() != order.delivery.get_position():
                return coordinator.request_move(self.robot_id, order.delivery)
            order_manager.mark_delivered(order.order_id, tick)
            return True
        return False

    def assign_order(self, order: "Order", assignment_tick: int = 0) -> None:
        """Atomically claim a pending order for this robot."""
        from warehouse_sim.order import Order

        if not isinstance(order, Order):
            raise TypeError("order must be an Order")
        if self._current_order is not None:
            raise ValueError("robot already has an assigned order")
        order.assign(self.robot_id, assignment_tick)
        self._current_order = order
        self._state = RobotStatus.PICKING

    def start_order(self, order: "Order", start_tick: int = 0) -> None:
        """Move the robot's current order into active execution."""
        from warehouse_sim.order import Order

        if self._current_order is not order or not isinstance(order, Order):
            raise ValueError("order is not assigned to this robot")
        order.start(start_tick)

    def complete_order(self, order: "Order", completion_tick: int = 0) -> None:
        """Complete and release the robot's current order."""
        from warehouse_sim.order import Order

        if self._current_order is not order or not isinstance(order, Order):
            raise ValueError("order is not assigned to this robot")
        order.complete(completion_tick)
        self._current_order = None
        self._state = RobotStatus.IDLE

    def requeue_order(self, order: "Order") -> None:
        """Return this robot's current order to the pending lifecycle state."""
        from warehouse_sim.order import Order

        if self._current_order is not order or not isinstance(order, Order):
            raise ValueError("order is not assigned to this robot")
        order.requeue()
        self._current_order = None
        self._state = RobotStatus.IDLE

    def _apply_authorized_position(self, position: GridCell) -> None:
        """Apply a position supplied by MovementCoordinator only."""
        if not isinstance(position, GridCell):
            raise TypeError("position must be a GridCell")
        self._position = position

    @abstractmethod
    def perform_task(self) -> None:
        """Perform the robot-specific task for a simulation step."""
        raise NotImplementedError

    @abstractmethod
    def can_enter(self, cell: GridCell) -> bool:
        """Return whether this robot type may enter ``cell``."""
        raise NotImplementedError

    @abstractmethod
    def can_carry(self, load_size: LoadSize) -> bool:
        """Return whether this robot type may carry ``load_size``."""
        raise NotImplementedError

    @abstractmethod
    def get_type(self) -> str:
        """Return the concrete robot type name."""
        raise NotImplementedError

    def __repr__(self) -> str:
        """Return a concise diagnostic representation."""
        return (
            f"{type(self).__name__}(robot_id={self.robot_id!r}, "
            f"position={self.position.get_position()}, battery={self.battery}, "
            f"state={self.state.name}, movement_layer={self.movement_layer!r})"
        )

