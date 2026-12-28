"""Tests for Order validation and lifecycle transitions."""

import unittest

from warehouse_sim.enums import LoadSize, OrderStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.order import Order
from route_helpers import make_warehouse


class OrderTests(unittest.TestCase):
    def setUp(self) -> None:
        warehouse = make_warehouse(3, 3)
        self.pickup = warehouse.get_cell(1, 1)
        self.delivery = warehouse.get_cell(2, 2)

    def make_order(self, **overrides: object) -> Order:
        values: dict[str, object] = {
            "order_id": "order-1",
            "pickup": self.pickup,
            "delivery": self.delivery,
            "load_size": LoadSize.SMALL,
            "created_tick": 4,
        }
        values.update(overrides)
        return Order(**values)  # type: ignore[arg-type]

    def test_valid_order_starts_pending(self) -> None:
        order = self.make_order()
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertEqual(order.order_id, "order-1")
        self.assertIs(order.pickup, self.pickup)
        self.assertIs(order.delivery, self.delivery)
        self.assertIs(order.load_size, LoadSize.SMALL)
        self.assertIsNone(order.assigned_robot_id)
        self.assertEqual(order.created_tick, 4)

    def test_invalid_identifiers_locations_load_and_tick(self) -> None:
        with self.assertRaises(TypeError):
            self.make_order(order_id=7)
        with self.assertRaises(ValueError):
            self.make_order(order_id="   ")
        with self.assertRaises(TypeError):
            self.make_order(pickup=(1, 1))
        with self.assertRaises(TypeError):
            self.make_order(delivery=(2, 2))
        with self.assertRaises(ValueError):
            self.make_order(delivery=self.pickup)
        with self.assertRaises(TypeError):
            self.make_order(load_size="small")
        with self.assertRaises(TypeError):
            self.make_order(created_tick=True)
        with self.assertRaises(ValueError):
            self.make_order(created_tick=-1)

    def test_locations_are_immutable_through_accessors(self) -> None:
        order = self.make_order()
        with self.assertRaises(AttributeError):
            order.order_id = "other"  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            order.pickup = GridCell(0, 0, self.pickup.cell_type)  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            order.status = OrderStatus.DELIVERED  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            order.pickup.x = 8  # type: ignore[misc]

    def test_legal_lifecycle_records_ticks_and_owner(self) -> None:
        order = self.make_order()
        order.assign("robot-1", 5)
        self.assertEqual(order.status, OrderStatus.ASSIGNED)
        self.assertEqual(order.assigned_robot_id, "robot-1")
        self.assertEqual(order.assigned_tick, 5)
        order.start(7)
        self.assertEqual(order.status, OrderStatus.IN_PROGRESS)
        self.assertEqual(order.started_tick, 7)
        order.complete(10)
        self.assertEqual(order.status, OrderStatus.DELIVERED)
        self.assertEqual(order.completed_tick, 10)

    def test_illegal_transitions_and_duplicate_completion_are_rejected(self) -> None:
        order = self.make_order()
        with self.assertRaises(ValueError):
            order.start(4)
        with self.assertRaises(ValueError):
            order.complete(4)
        order.assign("robot-1", 5)
        with self.assertRaises(ValueError):
            order.assign("robot-2", 6)
        with self.assertRaises(ValueError):
            order.start(4)
        order.start(6)
        with self.assertRaises(ValueError):
            order.complete(5)
        order.complete(7)
        with self.assertRaises(ValueError):
            order.complete(8)
        with self.assertRaises(ValueError):
            order.requeue()

    def test_assignment_validation(self) -> None:
        order = self.make_order()
        with self.assertRaises(TypeError):
            order.assign("robot-1", True)
        with self.assertRaises(ValueError):
            order.assign("robot-1", 3)
        with self.assertRaises(ValueError):
            order.assign("", 5)

    def test_requeue_resets_ownership_and_timing(self) -> None:
        order = self.make_order()
        order.assign("robot-1", 5)
        order.start(6)
        order.requeue()
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertIsNone(order.assigned_robot_id)
        self.assertIsNone(order.assigned_tick)
        self.assertIsNone(order.started_tick)
        self.assertIsNone(order.completed_tick)

    def test_repr_is_meaningful(self) -> None:
        representation = repr(self.make_order())
        self.assertIn("order-1", representation)
        self.assertIn("PENDING", representation)
        self.assertIn("small", representation)


if __name__ == "__main__":
    unittest.main()
