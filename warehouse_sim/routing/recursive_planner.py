"""Depth-first recursive warehouse route planner."""

from collections.abc import Iterable

from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.routing.route_planner import Coordinate, RoutePlanner
from warehouse_sim.warehouse import Warehouse


class RecursivePlanner(RoutePlanner):
    """Find routes with recursive depth-first search.

    The search depth can approach the number of cells in a long corridor and
    is therefore limited by Python's recursion limit. This planner is useful
    for comparing recursive search behaviour, while the iterative planner is
    safer for large production layouts.
    """

    def find_route(
        self,
        start: GridCell,
        destination: GridCell,
        warehouse: Warehouse,
        robot: Robot,
        excluded: Iterable[Coordinate] | None = None,
    ) -> list[GridCell] | None:
        prepared = self._prepare_route(
            start, destination, warehouse, robot, excluded
        )
        if prepared is None:
            return None

        canonical_start, canonical_destination, excluded_coordinates = prepared
        if canonical_start.get_position() == canonical_destination.get_position():
            return [canonical_start]

        grid = warehouse.grid
        visited: set[Coordinate] = {canonical_start.get_position()}
        path: list[GridCell] = [canonical_start]

        def search(current: GridCell) -> bool:
            """Explore neighbours recursively in Grid's fixed order."""
            if current.get_position() == canonical_destination.get_position():
                return True

            for neighbor in grid.get_neighbors(current):
                position = neighbor.get_position()
                if position in visited or position in excluded_coordinates:
                    continue
                if not robot.can_enter(neighbor):
                    continue
                visited.add(position)
                path.append(neighbor)
                if search(neighbor):
                    return True
                path.pop()
            return False

        if search(canonical_start):
            return path.copy()
        return None
