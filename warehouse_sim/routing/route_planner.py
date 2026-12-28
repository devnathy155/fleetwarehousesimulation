"""Shared interface and validation for warehouse route planners."""

from abc import ABC, abstractmethod
from collections.abc import Iterable

from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.warehouse import Warehouse

Coordinate = tuple[int, int]


class RoutePlanner(ABC):
    """Abstract contract for deterministic warehouse route planners.

    Returned routes contain both the canonical start and destination cells.
    ``None`` means that the destination is unreachable under the supplied
    robot restrictions and exclusions. Invalid object types and out-of-bounds
    coordinates raise clear exceptions before searching begins.
    """

    @abstractmethod
    def find_route(
        self,
        start: GridCell,
        destination: GridCell,
        warehouse: Warehouse,
        robot: Robot,
        excluded: Iterable[Coordinate] | None = None,
    ) -> list[GridCell] | None:
        """Return a connected route or ``None`` when no route exists."""
        raise NotImplementedError

    @staticmethod
    def _prepare_route(
        start: GridCell,
        destination: GridCell,
        warehouse: Warehouse,
        robot: Robot,
        excluded: Iterable[Coordinate] | None,
    ) -> tuple[GridCell, GridCell, set[Coordinate]] | None:
        """Validate inputs and return canonical cells plus exclusions."""
        if not isinstance(start, GridCell):
            raise TypeError("start must be a GridCell")
        if not isinstance(destination, GridCell):
            raise TypeError("destination must be a GridCell")
        if not isinstance(warehouse, Warehouse):
            raise TypeError("warehouse must be a Warehouse")
        if not isinstance(robot, Robot):
            raise TypeError("robot must be a Robot")

        excluded_coordinates: set[Coordinate] = set()
        if excluded is not None:
            if isinstance(excluded, (str, bytes)):
                raise TypeError("excluded must contain coordinate pairs")
            try:
                excluded_items = iter(excluded)
            except TypeError as error:
                raise TypeError(
                    "excluded must be an iterable of coordinate pairs"
                ) from error
            for coordinate in excluded_items:
                if (
                    not isinstance(coordinate, tuple)
                    or len(coordinate) != 2
                    or any(
                        isinstance(value, bool) or not isinstance(value, int)
                        for value in coordinate
                    )
                ):
                    raise TypeError(
                        "each excluded coordinate must be a pair of integers"
                    )
                if not warehouse.grid.in_bounds(*coordinate):
                    raise ValueError(
                        f"excluded coordinate {coordinate} is outside the grid"
                    )
                excluded_coordinates.add(coordinate)

        start_position = start.get_position()
        destination_position = destination.get_position()
        if not warehouse.grid.in_bounds(*start_position):
            raise ValueError(f"start coordinate {start_position} is outside the grid")
        if not warehouse.grid.in_bounds(*destination_position):
            raise ValueError(
                f"destination coordinate {destination_position} is outside the grid"
            )

        canonical_start = warehouse.get_cell(*start_position)
        canonical_destination = warehouse.get_cell(*destination_position)

        if start_position in excluded_coordinates:
            return None
        if destination_position in excluded_coordinates:
            return None
        if not robot.can_enter(canonical_start):
            return None
        if not robot.can_enter(canonical_destination):
            return None
        return canonical_start, canonical_destination, excluded_coordinates
