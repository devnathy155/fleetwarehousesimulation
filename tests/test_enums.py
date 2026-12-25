"""Tests for the Phase 2 domain enumerations."""

import unittest

from warehouse_sim.enums import CellType, LoadSize, OrderStatus, RobotStatus


class EnumerationTests(unittest.TestCase):
    def test_cell_type_members_match_requirement(self) -> None:
        self.assertEqual(
            set(CellType),
            {
                CellType.FLOOR,
                CellType.SHELF,
                CellType.CHARGING_DOCK,
                CellType.NARROW_AISLE,
                CellType.BLOCKED,
            },
        )

    def test_robot_status_members_match_requirement(self) -> None:
        self.assertEqual(
            set(RobotStatus),
            {
                RobotStatus.IDLE,
                RobotStatus.PICKING,
                RobotStatus.DELIVERING,
                RobotStatus.WAITING,
                RobotStatus.SEEKING_CHARGE,
                RobotStatus.CHARGING,
                RobotStatus.FAULTED,
            },
        )

    def test_order_status_members_match_requirement(self) -> None:
        self.assertEqual(
            set(OrderStatus),
            {
                OrderStatus.PENDING,
                OrderStatus.ASSIGNED,
                OrderStatus.IN_PROGRESS,
                OrderStatus.DELIVERED,
            },
        )

    def test_load_size_members_match_requirement(self) -> None:
        self.assertEqual(set(LoadSize), {LoadSize.SMALL, LoadSize.LARGE})

    def test_enum_values_are_strings(self) -> None:
        self.assertEqual(CellType.FLOOR.value, "floor")
        self.assertEqual(RobotStatus.IDLE.value, "idle")
        self.assertEqual(OrderStatus.PENDING.value, "pending")
        self.assertEqual(LoadSize.SMALL.value, "small")


if __name__ == "__main__":
    unittest.main()
