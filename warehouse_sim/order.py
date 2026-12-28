"""Order value and lifecycle model for the warehouse simulation."""

from warehouse_sim.enums import LoadSize, OrderStatus
from warehouse_sim.grid import GridCell


class Order:
    """A pickup-and-delivery request with an explicit simulation lifecycle."""

    __slots__ = (
        "_order_id", "_pickup", "_delivery", "_load_size", "_status",
        "_assigned_robot_id", "_created_tick", "_assigned_tick",
        "_started_tick", "_completed_tick",
    )

    def __init__(
        self,
        order_id: str,
        pickup: GridCell,
        delivery: GridCell,
        load_size: LoadSize,
        created_tick: int = 0,
    ) -> None:
        self._validate_identifier(order_id)
        if not isinstance(pickup, GridCell):
            raise TypeError("pickup must be a GridCell")
        if not isinstance(delivery, GridCell):
            raise TypeError("delivery must be a GridCell")
        if pickup.get_position() == delivery.get_position():
            raise ValueError("pickup and delivery locations must differ")
        if not isinstance(load_size, LoadSize):
            raise TypeError("load_size must be a LoadSize value")
        self._validate_tick(created_tick, "created_tick")

        self._order_id = order_id
        self._pickup = pickup
        self._delivery = delivery
        self._load_size = load_size
        self._status = OrderStatus.PENDING
        self._assigned_robot_id: str | None = None
        self._created_tick = created_tick
        self._assigned_tick: int | None = None
        self._started_tick: int | None = None
        self._completed_tick: int | None = None

    @staticmethod
    def _validate_identifier(order_id: str) -> None:
        if not isinstance(order_id, str):
            raise TypeError("order_id must be a string")
        if not order_id.strip():
            raise ValueError("order_id must not be empty")

    @staticmethod
    def _validate_tick(tick: int, name: str) -> None:
        if isinstance(tick, bool) or not isinstance(tick, int):
            raise TypeError(f"{name} must be a non-negative integer")
        if tick < 0:
            raise ValueError(f"{name} must be non-negative")

    @property
    def order_id(self) -> str:
        return self._order_id

    @property
    def pickup(self) -> GridCell:
        return self._pickup

    @property
    def delivery(self) -> GridCell:
        return self._delivery

    @property
    def load_size(self) -> LoadSize:
        return self._load_size

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def assigned_robot_id(self) -> str | None:
        return self._assigned_robot_id

    @property
    def created_tick(self) -> int:
        return self._created_tick

    @property
    def assigned_tick(self) -> int | None:
        return self._assigned_tick

    @property
    def started_tick(self) -> int | None:
        return self._started_tick

    @property
    def completed_tick(self) -> int | None:
        return self._completed_tick

    def assign(self, robot_id: str, assignment_tick: int) -> None:
        """Transition PENDING to ASSIGNED and record ownership."""
        self._validate_identifier(robot_id)
        self._validate_tick(assignment_tick, "assignment_tick")
        if self._status is not OrderStatus.PENDING:
            raise ValueError("only pending orders can be assigned")
        if assignment_tick < self._created_tick:
            raise ValueError("assignment_tick cannot precede created_tick")
        self._assigned_robot_id = robot_id
        self._assigned_tick = assignment_tick
        self._status = OrderStatus.ASSIGNED

    def start(self, start_tick: int) -> None:
        """Transition ASSIGNED to IN_PROGRESS."""
        self._validate_tick(start_tick, "start_tick")
        if self._status is not OrderStatus.ASSIGNED:
            raise ValueError("only assigned orders can start")
        if start_tick < self._assigned_tick:  # type: ignore[operator]
            raise ValueError("start_tick cannot precede assigned_tick")
        self._started_tick = start_tick
        self._status = OrderStatus.IN_PROGRESS

    def complete(self, completion_tick: int) -> None:
        """Transition IN_PROGRESS to DELIVERED exactly once."""
        self._validate_tick(completion_tick, "completion_tick")
        if self._status is not OrderStatus.IN_PROGRESS:
            raise ValueError("only in-progress orders can be completed")
        if completion_tick < self._started_tick:  # type: ignore[operator]
            raise ValueError("completion_tick cannot precede started_tick")
        self._completed_tick = completion_tick
        self._status = OrderStatus.DELIVERED

    def requeue(self) -> None:
        """Reset an assigned or active order to PENDING without losing it."""
        if self._status not in {OrderStatus.ASSIGNED, OrderStatus.IN_PROGRESS}:
            raise ValueError("only assigned or in-progress orders can be requeued")
        self._assigned_robot_id = None
        self._assigned_tick = None
        self._started_tick = None
        self._completed_tick = None
        self._status = OrderStatus.PENDING

    def __repr__(self) -> str:
        return (
            f"Order(order_id={self.order_id!r}, status={self.status.name}, "
            f"load_size={self.load_size.value!r}, "
            f"assigned_robot_id={self.assigned_robot_id!r})"
        )
