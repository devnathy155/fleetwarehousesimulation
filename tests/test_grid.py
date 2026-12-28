"""Focused tests for the immutable GridCell value object."""

import unittest
from dataclasses import FrozenInstanceError

from warehouse_sim.enums import CellType
from warehouse_sim.grid import Grid, GridCell


class GridCellTests(unittest.TestCase):
    def test_valid_cell_creation(self) -> None:
        cell = GridCell(2, 3, CellType.FLOOR)
        self.assertEqual(cell.x, 2)
        self.assertEqual(cell.y, 3)
        self.assertIs(cell.cell_type, CellType.FLOOR)

    def test_invalid_x_type(self) -> None:
        with self.assertRaisesRegex(TypeError, "x coordinate"):
            GridCell("2", 3, CellType.FLOOR)  # type: ignore[arg-type]

    def test_invalid_y_type(self) -> None:
        with self.assertRaisesRegex(TypeError, "y coordinate"):
            GridCell(2, 3.5, CellType.FLOOR)  # type: ignore[arg-type]

    def test_boolean_coordinates_are_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "x coordinate"):
            GridCell(True, 3, CellType.FLOOR)

    def test_invalid_cell_type(self) -> None:
        with self.assertRaisesRegex(TypeError, "cell_type"):
            GridCell(2, 3, "floor")  # type: ignore[arg-type]

    def test_get_position_returns_x_then_y(self) -> None:
        self.assertEqual(GridCell(-1, 4, CellType.FLOOR).get_position(), (-1, 4))

    def test_floor_is_walkable(self) -> None:
        self.assertTrue(GridCell(0, 0, CellType.FLOOR).is_walkable())

    def test_charging_dock_and_narrow_aisle_are_generally_walkable(self) -> None:
        self.assertTrue(GridCell(0, 0, CellType.CHARGING_DOCK).is_walkable())
        self.assertTrue(GridCell(0, 0, CellType.NARROW_AISLE).is_walkable())

    def test_shelf_and_blocked_cells_are_not_walkable(self) -> None:
        self.assertFalse(GridCell(0, 0, CellType.SHELF).is_walkable())
        self.assertFalse(GridCell(0, 0, CellType.BLOCKED).is_walkable())

    def test_coordinates_are_immutable(self) -> None:
        cell = GridCell(2, 3, CellType.FLOOR)
        with self.assertRaises(FrozenInstanceError):
            cell.x = 4  # type: ignore[misc]

    def test_cell_type_is_immutable(self) -> None:
        cell = GridCell(2, 3, CellType.FLOOR)
        with self.assertRaises(FrozenInstanceError):
            cell.cell_type = CellType.BLOCKED  # type: ignore[misc]

    def test_equivalent_cells_are_equal_and_hashable(self) -> None:
        first = GridCell(2, 3, CellType.FLOOR)
        second = GridCell(2, 3, CellType.FLOOR)
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertEqual(len({first, second}), 1)


class GridConstructorTests(unittest.TestCase):
    @staticmethod
    def make_cells(width: int, height: int) -> list[GridCell]:
        return [
            GridCell(x, y, CellType.FLOOR)
            for x in range(width)
            for y in range(height)
        ]

    def test_valid_grid_construction(self) -> None:
        grid = Grid(2, 2, self.make_cells(2, 2))
        self.assertEqual(grid._width, 2)
        self.assertEqual(grid._height, 2)
        self.assertEqual(len(grid._cells), 4)

    def test_non_integer_width_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "width"):
            Grid("2", 2, self.make_cells(2, 2))  # type: ignore[arg-type]

    def test_boolean_width_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "width"):
            Grid(True, 2, self.make_cells(2, 2))

    def test_zero_width_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "width"):
            Grid(0, 2, [])

    def test_negative_width_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "width"):
            Grid(-1, 2, [])

    def test_non_integer_height_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "height"):
            Grid(2, "2", self.make_cells(2, 2))  # type: ignore[arg-type]

    def test_boolean_height_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "height"):
            Grid(2, False, self.make_cells(2, 2))

    def test_zero_height_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "height"):
            Grid(2, 0, [])

    def test_negative_height_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "height"):
            Grid(2, -1, [])

    def test_non_grid_cell_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "GridCell"):
            Grid(1, 1, ["not a cell"])  # type: ignore[list-item]

    def test_non_list_cells_collection_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "cells must be a list"):
            Grid(1, 1, (GridCell(0, 0, CellType.FLOOR),))  # type: ignore[arg-type]

    def test_out_of_bounds_x_is_rejected(self) -> None:
        cells = self.make_cells(2, 2) + [GridCell(2, 0, CellType.FLOOR)]
        with self.assertRaisesRegex(ValueError, "outside the grid"):
            Grid(2, 2, cells)

    def test_out_of_bounds_y_is_rejected(self) -> None:
        cells = self.make_cells(2, 2) + [GridCell(0, 2, CellType.FLOOR)]
        with self.assertRaisesRegex(ValueError, "outside the grid"):
            Grid(2, 2, cells)

    def test_duplicate_coordinate_is_rejected(self) -> None:
        cells = self.make_cells(2, 2)
        cells.append(GridCell(0, 0, CellType.SHELF))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            Grid(2, 2, cells)

    def test_missing_coordinate_is_rejected(self) -> None:
        cells = self.make_cells(2, 2)
        cells.pop()
        with self.assertRaisesRegex(ValueError, "missing"):
            Grid(2, 2, cells)

    def test_empty_cell_list_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing"):
            Grid(1, 1, [])

    def test_internal_storage_cannot_be_modified_through_mapping(self) -> None:
        grid = Grid(1, 1, self.make_cells(1, 1))
        with self.assertRaises(TypeError):
            grid._cells[(0, 0)] = GridCell(0, 0, CellType.BLOCKED)  # type: ignore[index]


class GridInBoundsTests(unittest.TestCase):
    @staticmethod
    def make_grid(width: int = 3, height: int = 3) -> Grid:
        cells = [
            GridCell(x, y, CellType.FLOOR)
            for x in range(width)
            for y in range(height)
        ]
        return Grid(width, height, cells)

    def test_inside_coordinates_are_in_bounds(self) -> None:
        grid = self.make_grid()
        self.assertTrue(grid.in_bounds(0, 0))
        self.assertTrue(grid.in_bounds(2, 2))
        self.assertTrue(grid.in_bounds(1, 1))

    def test_outside_coordinates_are_not_in_bounds(self) -> None:
        grid = self.make_grid()
        self.assertFalse(grid.in_bounds(-1, 0))
        self.assertFalse(grid.in_bounds(0, -1))
        self.assertFalse(grid.in_bounds(3, 0))
        self.assertFalse(grid.in_bounds(0, 3))

    def test_boolean_x_coordinate_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "x coordinate"):
            self.make_grid().in_bounds(True, 0)

    def test_boolean_y_coordinate_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "y coordinate"):
            self.make_grid().in_bounds(0, False)

    def test_non_integer_coordinates_are_rejected(self) -> None:
        grid = self.make_grid()
        with self.assertRaisesRegex(TypeError, "x coordinate"):
            grid.in_bounds("0", 0)  # type: ignore[arg-type]
        with self.assertRaisesRegex(TypeError, "y coordinate"):
            grid.in_bounds(0, 0.5)  # type: ignore[arg-type]


class GridGetCellTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cells = [
            GridCell(x, y, CellType.FLOOR)
            for x in range(2)
            for y in range(2)
        ]
        self.grid = Grid(2, 2, self.cells)

    def test_returns_original_cell_object(self) -> None:
        self.assertIs(self.grid.get_cell(1, 0), self.cells[2])

    def test_returns_boundary_cells(self) -> None:
        self.assertIs(self.grid.get_cell(0, 0), self.cells[0])
        self.assertIs(self.grid.get_cell(1, 1), self.cells[3])

    def test_out_of_bounds_coordinates_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the grid"):
            self.grid.get_cell(-1, 0)
        with self.assertRaisesRegex(ValueError, "outside the grid"):
            self.grid.get_cell(2, 0)
        with self.assertRaisesRegex(ValueError, "outside the grid"):
            self.grid.get_cell(0, 2)

    def test_invalid_coordinate_types_are_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "x coordinate"):
            self.grid.get_cell(True, 0)
        with self.assertRaisesRegex(TypeError, "y coordinate"):
            self.grid.get_cell(0, False)
        with self.assertRaisesRegex(TypeError, "x coordinate"):
            self.grid.get_cell("0", 0)  # type: ignore[arg-type]
        with self.assertRaisesRegex(TypeError, "y coordinate"):
            self.grid.get_cell(0, 0.5)  # type: ignore[arg-type]


class GridNeighborsTests(unittest.TestCase):
    @staticmethod
    def make_grid(width: int, height: int) -> Grid:
        cells = [
            GridCell(x, y, CellType.FLOOR)
            for x in range(width)
            for y in range(height)
        ]
        return Grid(width, height, cells)

    @staticmethod
    def positions(cells: list[GridCell]) -> list[tuple[int, int]]:
        return [cell.get_position() for cell in cells]

    def test_corner_has_two_neighbours(self) -> None:
        grid = self.make_grid(3, 3)
        self.assertEqual(
            self.positions(grid.get_neighbors(grid.get_cell(0, 0))),
            [(1, 0), (0, 1)],
        )

    def test_edge_has_three_neighbours(self) -> None:
        grid = self.make_grid(3, 3)
        self.assertEqual(
            self.positions(grid.get_neighbors(grid.get_cell(1, 0))),
            [(0, 0), (2, 0), (1, 1)],
        )

    def test_interior_has_four_neighbours_in_left_right_up_down_order(self) -> None:
        grid = self.make_grid(3, 3)
        self.assertEqual(
            self.positions(grid.get_neighbors(grid.get_cell(1, 1))),
            [(0, 1), (2, 1), (1, 0), (1, 2)],
        )

    def test_single_cell_grid_has_no_neighbours(self) -> None:
        grid = self.make_grid(1, 1)
        self.assertEqual(grid.get_neighbors(grid.get_cell(0, 0)), [])

    def test_diagonal_cells_are_excluded(self) -> None:
        grid = self.make_grid(3, 3)
        positions = self.positions(grid.get_neighbors(grid.get_cell(0, 0)))
        self.assertNotIn((1, 1), positions)

    def test_order_is_deterministic(self) -> None:
        grid = self.make_grid(3, 3)
        cell = grid.get_cell(1, 1)
        first = self.positions(grid.get_neighbors(cell))
        second = self.positions(grid.get_neighbors(cell))
        self.assertEqual(first, second)

    def test_non_grid_cell_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "GridCell"):
            self.make_grid(1, 1).get_neighbors("not a cell")  # type: ignore[arg-type]

    def test_out_of_bounds_grid_cell_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the grid"):
            self.make_grid(1, 1).get_neighbors(
                GridCell(-1, 0, CellType.FLOOR)
            )

    def test_neighbour_discovery_does_not_modify_storage(self) -> None:
        grid = self.make_grid(3, 3)
        before = dict(grid._cells)
        grid.get_neighbors(grid.get_cell(1, 1))
        self.assertEqual(dict(grid._cells), before)


if __name__ == "__main__":
    unittest.main()
