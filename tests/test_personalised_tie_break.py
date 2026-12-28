"""Tests for the personalised closest-robot tie-breaking policy."""

import unittest

from tests.route_helpers import make_warehouse
from warehouse_sim.enums import LoadSize, RobotStatus
from warehouse_sim.order import Order
from warehouse_sim.order_manager import OrderManager
from warehouse_sim.robots.eco_robot import EcoRobot
from warehouse_sim.robots.picker_robot import PickerRobot


class PersonalisedTieBreakTests(unittest.TestCase):
    def setUp(self) -> None:
        self.warehouse = make_warehouse(5, 2, dock_positions={(0, 0)})

    def order(self, pickup=(2, 1)) -> Order:
        return Order(
            "tie-order", self.warehouse.get_cell(*pickup), self.warehouse.get_cell(2, 0),
            LoadSize.SMALL, 0,
        )

    def test_closest_robot_wins_regardless_of_battery(self) -> None:
        close = PickerRobot("z-close", self.warehouse.get_cell(1, 1), 10)
        far = EcoRobot("a-far", self.warehouse.get_cell(4, 1), 100)
        manager = OrderManager(self.warehouse, [close, far])
        self.assertIs(manager.select_robot(self.order()), close)

    def test_highest_battery_wins_equal_distance(self) -> None:
        low = PickerRobot("low", self.warehouse.get_cell(1, 1), 40)
        high = EcoRobot("high", self.warehouse.get_cell(3, 1), 80)
        manager = OrderManager(self.warehouse, [low, high])
        self.assertIs(manager.select_robot(self.order()), high)

    def test_robot_id_wins_equal_distance_and_battery(self) -> None:
        later_id = PickerRobot("zeta", self.warehouse.get_cell(1, 1), 80)
        earlier_id = EcoRobot("alpha", self.warehouse.get_cell(3, 1), 80)
        manager = OrderManager(self.warehouse, [later_id, earlier_id])
        self.assertIs(manager.select_robot(self.order()), earlier_id)

    def test_busy_faulted_charging_and_unsuitable_robots_are_excluded(self) -> None:
        busy = PickerRobot("busy", self.warehouse.get_cell(1, 1), 90)
        busy._set_state(RobotStatus.PICKING)
        faulted = PickerRobot("faulted", self.warehouse.get_cell(3, 1), 90)
        faulted._set_state(RobotStatus.FAULTED)
        charging = EcoRobot("charging", self.warehouse.get_cell(2, 1), 90)
        charging._set_state(RobotStatus.CHARGING)
        suitable = EcoRobot("suitable", self.warehouse.get_cell(4, 1), 90)
        manager = OrderManager(self.warehouse, [busy, faulted, charging, suitable])
        self.assertIs(manager.select_robot(self.order((4, 1))), suitable)


if __name__ == "__main__":
    unittest.main()
