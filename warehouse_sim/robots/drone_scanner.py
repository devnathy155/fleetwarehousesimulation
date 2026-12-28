"""Drone scanner implementation."""

from warehouse_sim.enums import CellType, LoadSize, RobotStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot


class DroneScanner(Robot):
    """Air-layer robot for scanning, without package-carrying capability."""

    MOVEMENT_LAYER = "air"

    def __init__(
        self,
        robot_id: str,
        position: GridCell,
        battery: int | float,
        scan_range: int,
        current_order: object | None = None,
        state: RobotStatus = RobotStatus.IDLE,
        low_battery_threshold: int | float = Robot.DEFAULT_LOW_BATTERY_THRESHOLD,
        movement_energy_cost: int | float = Robot.DEFAULT_MOVEMENT_ENERGY_COST,
        charging_rate: int | float = Robot.DEFAULT_CHARGING_RATE,
    ) -> None:
        if isinstance(scan_range, bool) or not isinstance(scan_range, int):
            raise TypeError("scan_range must be an integer")
        if scan_range <= 0:
            raise ValueError("scan_range must be a positive integer")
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
        self._scan_range = scan_range

    @property
    def scan_range(self) -> int:
        """Return the configured scanning range."""
        return self._scan_range

    def perform_task(self, warehouse=None) -> tuple[GridCell, ...]:
        """Return the deterministic scan result for the current position."""
        return self.scan_area(warehouse)

    def can_enter(self, cell: GridCell) -> bool:
        """Return whether the drone may occupy the air above this cell.

        Blocked cells are excluded. Other cell types are scan-accessible from
        the air because shelves and narrow aisles are ground restrictions.
        """
        if not isinstance(cell, GridCell):
            raise TypeError("cell must be a GridCell")
        return cell.cell_type is not CellType.BLOCKED

    def can_carry(self, load_size: LoadSize) -> bool:
        """Return false because this scanner carries no packages."""
        if not isinstance(load_size, LoadSize):
            raise TypeError("load_size must be a LoadSize value")
        return False

    def scan_area(self, warehouse=None) -> tuple[GridCell, ...]:
        """Return non-blocked cells within Manhattan ``scan_range``."""
        from warehouse_sim.warehouse import Warehouse

        if not isinstance(warehouse, Warehouse):
            raise TypeError("warehouse must be a Warehouse")
        cells: list[GridCell] = []
        for x in range(warehouse.grid.width):
            for y in range(warehouse.grid.height):
                if abs(x - self.position.x) + abs(y - self.position.y) <= self.scan_range:
                    cell = warehouse.get_cell(x, y)
                    if self.can_enter(cell):
                        cells.append(cell)
        return tuple(cells)

    def get_type(self) -> str:
        """Return the concrete robot type name."""
        return type(self).__name__

    def __repr__(self) -> str:
        """Return a diagnostic representation including scan range."""
        return f"{super().__repr__()[:-1]}, scan_range={self.scan_range})"
