"""Forklift robot implementation."""

from warehouse_sim.enums import CellType, LoadSize, RobotStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot


class ForkliftRobot(Robot):
    """Ground robot for small and large loads, excluding narrow aisles."""

    MOVEMENT_LAYER = "ground"
    MAX_LOAD_SIZE = LoadSize.LARGE
    ALLOW_NARROW = False

    def __init__(
        self,
        robot_id: str,
        position: GridCell,
        battery: int | float,
        current_order: object | None = None,
        state: RobotStatus = RobotStatus.IDLE,
        low_battery_threshold: int | float = Robot.DEFAULT_LOW_BATTERY_THRESHOLD,
        movement_energy_cost: int | float = Robot.DEFAULT_MOVEMENT_ENERGY_COST,
        charging_rate: int | float = Robot.DEFAULT_CHARGING_RATE,
    ) -> None:
        super().__init__(
            robot_id,
            position,
            battery,
            self.MOVEMENT_LAYER,
            current_order=current_order,
            state=state,
            low_battery_threshold=low_battery_threshold,
            movement_energy_cost=movement_energy_cost,
            charging_rate=charging_rate,
        )

    @property
    def max_load(self) -> LoadSize:
        """Return the largest supported load category."""
        return self.MAX_LOAD_SIZE

    @property
    def allow_narrow(self) -> bool:
        """Return whether the forklift may enter narrow aisles."""
        return self.ALLOW_NARROW

    def perform_task(self, coordinator=None, order_manager=None, tick: int = 0) -> bool:
        """Execute one controlled step of the assigned pickup/delivery order."""
        return self._perform_order_step(coordinator, order_manager, tick)

    def can_enter(self, cell: GridCell) -> bool:
        """Return whether the forklift can use this ground cell."""
        if not isinstance(cell, GridCell):
            raise TypeError("cell must be a GridCell")
        return cell.is_walkable() and (
            self.allow_narrow or cell.cell_type is not CellType.NARROW_AISLE
        )

    def can_carry(self, load_size: LoadSize) -> bool:
        """Return whether the forklift supports the requested load category."""
        if not isinstance(load_size, LoadSize):
            raise TypeError("load_size must be a LoadSize value")
        return load_size in {LoadSize.SMALL, self.MAX_LOAD_SIZE}

    def get_type(self) -> str:
        """Return the concrete robot type name."""
        return type(self).__name__

    def __repr__(self) -> str:
        """Return a diagnostic representation including load capability."""
        return (
            f"{super().__repr__()[:-1]}, max_load={self.max_load.value!r}, "
            f"allow_narrow={self.allow_narrow})"
        )
