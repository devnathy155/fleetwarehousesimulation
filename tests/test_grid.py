"""Focused tests for the immutable GridCell value object."""

import unittest
from dataclasses import FrozenInstanceError

from warehouse_sim.enums import CellType
from warehouse_sim.grid import GridCell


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


if __name__ == "__main__":
    unittest.main()
