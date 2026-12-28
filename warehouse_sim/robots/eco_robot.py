"""Energy-efficient ground robot for small package transportation."""

from warehouse_sim.enums import LoadSize, RobotStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot


class EcoRobot(Robot):
    """Ground robot with a half-point movement energy cost."""

    MOVEMENT_LAYER = "ground"
    MAX_LOAD_SIZE = LoadSize.SMALL
    DEFAULT_MOVEMENT_ENERGY_COST = 0.5

    def __init__(
        self,
        robot_id: str,
        position: GridCell,
        battery: int | float,
        current_order: object | None = None,
        state: RobotStatus = RobotStatus.IDLE,
        low_battery_threshold: int | float = Robot.DEFAULT_LOW_BATTERY_THRESHOLD,
        movement_energy_cost: int | float = DEFAULT_MOVEMENT_ENERGY_COST,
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
        return self.MAX_LOAD_SIZE

    def perform_task(self, coordinator=None, order_manager=None, tick: int = 0) -> bool:
        return self._perform_order_step(coordinator, order_manager, tick)

    def can_enter(self, cell: GridCell) -> bool:
        if not isinstance(cell, GridCell):
            raise TypeError("cell must be a GridCell")
        return cell.is_walkable()

    def can_carry(self, load_size: LoadSize) -> bool:
        if not isinstance(load_size, LoadSize):
            raise TypeError("load_size must be a LoadSize value")
        return load_size is self.MAX_LOAD_SIZE

    def get_type(self) -> str:
        return type(self).__name__

    def __repr__(self) -> str:
        return f"{super().__repr__()[:-1]}, max_load={self.max_load.value!r})"
