"""Warehouse environment aggregate for the fleet simulation."""

from warehouse_sim.charging_dock import ChargingDock
from warehouse_sim.grid import Grid, GridCell
from warehouse_sim.enums import CellType


class Warehouse:
    """Manage a Grid and its consistent collection of ChargingDock objects.

    The warehouse owns the physical environment only. Robot movement,
    reservations between cells, battery charging and fault recovery belong to
    later components.
    """

    __slots__ = ("_grid", "_docks")

    def __init__(self, grid: Grid, docks: list[ChargingDock]) -> None:
        if not isinstance(grid, Grid):
            raise TypeError("grid must be a Grid")
        if not isinstance(docks, list):
            raise TypeError("docks must be a list of ChargingDock objects")

        expected_locations = {
            cell.get_position()
            for cell in self._grid_cells(grid)
            if cell.cell_type is CellType.CHARGING_DOCK
        }
        if not expected_locations:
            raise ValueError(
                "grid must contain at least one charging-dock cell"
            )
        if not docks:
            raise ValueError("warehouse must contain at least one charging dock")

        docks_by_position: dict[tuple[int, int], ChargingDock] = {}
        for dock in docks:
            if not isinstance(dock, ChargingDock):
                raise TypeError("each item in docks must be a ChargingDock")

            location = dock.location
            position = location.get_position()
            if position in docks_by_position:
                raise ValueError(f"duplicate charging-dock location: {position}")
            if position not in expected_locations:
                raise ValueError(
                    f"charging-dock location {position} is not a dock cell in the grid"
                )
            if grid.get_cell(*position) is not location:
                raise ValueError(
                    f"charging dock at {position} must reference the GridCell "
                    "owned by the grid"
                )
            docks_by_position[position] = dock

        missing_locations = expected_locations - set(docks_by_position)
        if missing_locations:
            raise ValueError(
                "missing charging-dock objects for locations: "
                f"{sorted(missing_locations)}"
            )

        self._grid = grid
        self._docks = tuple(
            docks_by_position[position]
            for position in sorted(docks_by_position)
        )

    @staticmethod
    def _grid_cells(grid: Grid) -> tuple[GridCell, ...]:
        """Read all cells through the Grid's controlled access API."""
        return tuple(
            grid.get_cell(x, y)
            for x in range(grid.width)
            for y in range(grid.height)
        )

    @property
    def grid(self) -> Grid:
        """Return the warehouse's Grid instance."""
        return self._grid

    @property
    def docks(self) -> tuple[ChargingDock, ...]:
        """Return charging docks in deterministic coordinate order."""
        return self._docks

    def get_cell(self, x: int, y: int) -> GridCell:
        """Provide controlled access to a Grid cell."""
        return self._grid.get_cell(x, y)

    def get_charging_docks(self) -> tuple[ChargingDock, ...]:
        """Return all charging docks in deterministic coordinate order."""
        return self._docks

    def get_available_docks(self) -> tuple[ChargingDock, ...]:
        """Return currently unreserved charging docks in coordinate order."""
        return tuple(dock for dock in self._docks if dock.is_available())

    def __repr__(self) -> str:
        """Return a concise diagnostic representation."""
        return (
            f"Warehouse(width={self._grid.width}, "
            f"height={self._grid.height}, docks={len(self._docks)})"
        )

