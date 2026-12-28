"""Integration and validation tests for Warehouse."""

import unittest

from warehouse_sim.charging_dock import ChargingDock
from warehouse_sim.enums import CellType
from warehouse_sim.grid import Grid, GridCell
from warehouse_sim.warehouse import Warehouse


class WarehouseTests(unittest.TestCase):
    def make_grid(self, dock_positions: set[tuple[int, int]]) -> Grid:
        cells = []
        for x in range(3):
            for y in range(2):
                cell_type = (
                    CellType.CHARGING_DOCK
                    if (x, y) in dock_positions
                    else CellType.FLOOR
                )
                cells.append(GridCell(x, y, cell_type))
        return Grid(3, 2, cells)

    def make_warehouse(self) -> Warehouse:
        grid = self.make_grid({(0, 0), (2, 1)})
        docks = [
            ChargingDock(grid.get_cell(2, 1)),
            ChargingDock(grid.get_cell(0, 0)),
        ]
        return Warehouse(grid, docks)

    def test_valid_warehouse_construction(self) -> None:
        warehouse = self.make_warehouse()
        self.assertIsInstance(warehouse, Warehouse)

    def test_invalid_grid_argument_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "grid must be a Grid"):
            Warehouse("not a grid", [])  # type: ignore[arg-type]

    def test_invalid_docks_collection_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0)})
        with self.assertRaisesRegex(TypeError, "docks must be a list"):
            Warehouse(grid, (ChargingDock(grid.get_cell(0, 0)),))  # type: ignore[arg-type]

    def test_valid_dock_collection_is_sorted_by_position(self) -> None:
        warehouse = self.make_warehouse()
        positions = [dock.location.get_position() for dock in warehouse.docks]
        self.assertEqual(positions, [(0, 0), (2, 1)])

    def test_invalid_charging_dock_object_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0)})
        with self.assertRaisesRegex(TypeError, "ChargingDock"):
            Warehouse(grid, ["not a dock"])  # type: ignore[list-item]

    def test_duplicate_dock_location_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0)})
        dock = ChargingDock(grid.get_cell(0, 0))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            Warehouse(grid, [dock, dock])

    def test_non_dock_grid_location_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0)})
        with self.assertRaisesRegex(ValueError, "CHARGING_DOCK"):
            Warehouse(grid, [ChargingDock(GridCell(1, 0, CellType.FLOOR))])

    def test_out_of_bounds_dock_location_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0)})
        out_of_bounds = GridCell(3, 0, CellType.CHARGING_DOCK)
        with self.assertRaisesRegex(ValueError, "not a dock cell"):
            Warehouse(grid, [ChargingDock(out_of_bounds)])

    def test_dock_with_equal_but_different_cell_instance_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0)})
        equivalent = GridCell(0, 0, CellType.CHARGING_DOCK)
        with self.assertRaisesRegex(ValueError, "owned by the grid"):
            Warehouse(grid, [ChargingDock(equivalent)])

    def test_missing_dock_object_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0), (2, 1)})
        with self.assertRaisesRegex(ValueError, "missing"):
            Warehouse(grid, [ChargingDock(grid.get_cell(0, 0))])

    def test_warehouse_without_docks_is_rejected(self) -> None:
        grid = self.make_grid({(0, 0)})
        with self.assertRaisesRegex(ValueError, "at least one"):
            Warehouse(grid, [])

    def test_grid_without_dock_cells_is_rejected(self) -> None:
        grid = self.make_grid(set())
        with self.assertRaisesRegex(ValueError, "dock cell"):
            Warehouse(grid, [])

    def test_grid_cell_access_delegates_to_grid(self) -> None:
        warehouse = self.make_warehouse()
        self.assertIs(warehouse.get_cell(0, 0), warehouse.grid.get_cell(0, 0))

    def test_charging_dock_retrieval_is_deterministic(self) -> None:
        warehouse = self.make_warehouse()
        self.assertEqual(
            [dock.location.get_position() for dock in warehouse.get_charging_docks()],
            [(0, 0), (2, 1)],
        )

    def test_reserved_dock_is_excluded_from_available_docks(self) -> None:
        warehouse = self.make_warehouse()
        warehouse.get_charging_docks()[0].reserve("robot-1")
        available = warehouse.get_available_docks()
        self.assertEqual(
            [dock.location.get_position() for dock in available], [(2, 1)]
        )

    def test_all_docks_are_available_initially(self) -> None:
        warehouse = self.make_warehouse()
        self.assertEqual(len(warehouse.get_available_docks()), 2)

    def test_dock_collection_cannot_be_mutated(self) -> None:
        warehouse = self.make_warehouse()
        self.assertIsInstance(warehouse.docks, tuple)
        with self.assertRaises(AttributeError):
            warehouse.docks.append(warehouse.docks[0])  # type: ignore[attr-defined]

    def test_grid_and_dock_objects_are_preserved(self) -> None:
        grid = self.make_grid({(0, 0)})
        dock = ChargingDock(grid.get_cell(0, 0))
        warehouse = Warehouse(grid, [dock])
        self.assertIs(warehouse.grid, grid)
        self.assertIs(warehouse.get_charging_docks()[0], dock)
        self.assertIs(warehouse.docks[0].location, grid.get_cell(0, 0))

    def test_repr_is_meaningful(self) -> None:
        representation = repr(self.make_warehouse())
        self.assertIn("Warehouse", representation)
        self.assertIn("width=3", representation)
        self.assertIn("height=2", representation)
        self.assertIn("docks=2", representation)


if __name__ == "__main__":
    unittest.main()
