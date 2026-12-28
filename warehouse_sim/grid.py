

"""Immutable grid-cell value object for the warehouse simulation."""

from dataclasses import dataclass
from types import MappingProxyType

from warehouse_sim.enums import CellType


@dataclass(frozen=True, slots=True)
class GridCell:
    """A coordinate and its static warehouse cell type.

    Occupancy and movement reservations deliberately do not belong here. They
    are transient coordination data and will be managed by
    ``MovementCoordinator`` in a later phase.
    """

    x: int
    y: int
    cell_type: CellType

    def __post_init__(self) -> None:
        """Validate the immutable value object's constructor arguments."""
        if isinstance(self.x, bool) or not isinstance(self.x, int):
            raise TypeError("x coordinate must be an integer")
        if isinstance(self.y, bool) or not isinstance(self.y, int):
            raise TypeError("y coordinate must be an integer")
        if not isinstance(self.cell_type, CellType):
            raise TypeError("cell_type must be a CellType value")

    def get_position(self) -> tuple[int, int]:
        """Return the coordinate in consistent (x, y) order."""
        return self.x, self.y

    def is_walkable(self) -> bool:
        """Return whether the cell is generally available to enter.

        Narrow-aisle restrictions and robot-specific movement rules are left
        to future movement logic; this method describes only static cell
        availability.
        """
        return self.cell_type not in {CellType.SHELF, CellType.BLOCKED}


class Grid:
    """Represents the two-dimensional warehouse grid."""

    def __init__(
        self,
        width: int,
        height: int,
        cells: list[GridCell],
    ) -> None:

        if isinstance(width, bool) or not isinstance(width, int):
            raise TypeError("width must be an integer")
        if width <= 0:
            raise ValueError("width must be a positive integer")

        if isinstance(height, bool) or not isinstance(height, int):
            raise TypeError("height must be an integer")
        if height <= 0:
            raise ValueError("height must be a positive integer")

        if not isinstance(cells, list):
            raise TypeError("cells must be a list of GridCell objects")

        coordinate_map: dict[tuple[int, int], GridCell] = {}

        for cell in cells:
            if not isinstance(cell, GridCell):
                raise TypeError("each item in cells must be a GridCell")

            x, y = cell.get_position()
            position = (x, y)

            if not (0 <= x < width and 0 <= y < height):
                raise ValueError(
                    f"cell coordinate {position} is outside the grid"
                )

            if position in coordinate_map:
                raise ValueError(f"duplicate cell coordinate: {position}")

            coordinate_map[position] = cell

        expected_coordinates = {
            (x, y) for x in range(width) for y in range(height)
        }
        missing_coordinates = expected_coordinates - set(coordinate_map)
        if missing_coordinates:
            raise ValueError(
                "grid is missing cell coordinates: "
                f"{sorted(missing_coordinates)}"
            )

        self._width = width
        self._height = height
        self._cells = MappingProxyType(coordinate_map)

    @property
    def width(self) -> int:
        """Return the number of columns in the grid."""
        return self._width

    @property
    def height(self) -> int:
        """Return the number of rows in the grid."""
        return self._height

    def in_bounds(self, x: int, y: int) -> bool:
        """Return whether an integer coordinate lies inside the grid."""
        if isinstance(x, bool) or not isinstance(x, int):
            raise TypeError("x coordinate must be an integer")
        if isinstance(y, bool) or not isinstance(y, int):
            raise TypeError("y coordinate must be an integer")
        return 0 <= x < self._width and 0 <= y < self._height

    def get_cell(self, x: int, y: int) -> GridCell:
        """Return the immutable cell at an in-bounds coordinate."""
        if not self.in_bounds(x, y):
            raise ValueError(f"coordinate {(x, y)} is outside the grid")
        return self._cells[(x, y)]

    def get_neighbors(self, cell: GridCell) -> list[GridCell]:
        """Return four-directional neighbours in deterministic order."""
        if not isinstance(cell, GridCell):
            raise TypeError("cell must be a GridCell")

        x, y = cell.get_position()
        if not self.in_bounds(x, y):
            raise ValueError(f"cell coordinate {(x, y)} is outside the grid")

        directions = ((-1, 0), (1, 0), (0, -1), (0, 1))
        neighbors: list[GridCell] = []
        for delta_x, delta_y in directions:
            neighbor_x = x + delta_x
            neighbor_y = y + delta_y
            if self.in_bounds(neighbor_x, neighbor_y):
                neighbors.append(self._cells[(neighbor_x, neighbor_y)])
        return neighbors
