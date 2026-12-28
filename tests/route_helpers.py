"""Shared fixtures for route-planner tests."""

from warehouse_sim.charging_dock import ChargingDock
from warehouse_sim.enums import CellType
from warehouse_sim.grid import Grid, GridCell
from warehouse_sim.warehouse import Warehouse


def make_warehouse(
    width: int,
    height: int,
    *,
    blocked: set[tuple[int, int]] | None = None,
    shelves: set[tuple[int, int]] | None = None,
    narrow: set[tuple[int, int]] | None = None,
    dock_positions: set[tuple[int, int]] | None = None,
) -> Warehouse:
    blocked = blocked or set()
    shelves = shelves or set()
    narrow = narrow or set()
    dock_positions = dock_positions or {(0, 0)}
    cells: list[GridCell] = []
    for x in range(width):
        for y in range(height):
            position = (x, y)
            if position in blocked:
                cell_type = CellType.BLOCKED
            elif position in shelves:
                cell_type = CellType.SHELF
            elif position in narrow:
                cell_type = CellType.NARROW_AISLE
            elif position in dock_positions:
                cell_type = CellType.CHARGING_DOCK
            else:
                cell_type = CellType.FLOOR
            cells.append(GridCell(x, y, cell_type))
    grid = Grid(width, height, cells)
    docks = [ChargingDock(grid.get_cell(*position)) for position in dock_positions]
    return Warehouse(grid, docks)
