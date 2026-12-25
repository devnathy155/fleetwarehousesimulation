"""Immutable grid-cell value object for the warehouse simulation."""

from dataclasses import dataclass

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
        """Return the coordinate in consistent ``(x, y)`` order."""
        return self.x, self.y

    def is_walkable(self) -> bool:
        """Return whether the cell is generally available to enter.

        Narrow-aisle restrictions and robot-specific movement rules are left
        to future movement logic; this method describes only static cell
        availability.
        """
        return self.cell_type not in {CellType.SHELF, CellType.BLOCKED}

