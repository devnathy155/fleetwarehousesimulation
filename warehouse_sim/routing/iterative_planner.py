"""Iterative depth-first warehouse route planner."""

from collections.abc import Iterable

from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.routing.route_planner import Coordinate, RoutePlanner
from warehouse_sim.warehouse import Warehouse


class IterativePlanner(RoutePlanner):
    """Find routes with an explicit-stack depth-first search."""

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
        start_position = canonical_start.get_position()
        destination_position = canonical_destination.get_position()
        if start_position == destination_position:
            return [canonical_start]

        grid = warehouse.grid
        # Each frame stores a cell, its already ordered neighbours and the
        # next neighbour index. This is an explicit equivalent of recursive
        # call frames and produces the same backtracking order.
        stack: list[tuple[GridCell, list[GridCell], int]] = [
            (canonical_start, grid.get_neighbors(canonical_start), 0)
        ]
        path: list[GridCell] = [canonical_start]
        visited: set[Coordinate] = {start_position}

        while stack:
            current, neighbors, next_index = stack[-1]
            current_position = current.get_position()
            if current_position == destination_position:
                return path.copy()

            if next_index >= len(neighbors):
                stack.pop()
                path.pop()
                continue

            neighbor = neighbors[next_index]
            stack[-1] = (current, neighbors, next_index + 1)
            position = neighbor.get_position()
            if position in visited or position in excluded_coordinates:
                continue
            if not robot.can_enter(neighbor):
                continue
            visited.add(position)
            path.append(neighbor)
            stack.append((neighbor, grid.get_neighbors(neighbor), 0))

        return None
