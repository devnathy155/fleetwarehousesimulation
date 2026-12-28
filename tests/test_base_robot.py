"""Tests for the abstract Robot contract."""

import unittest

from warehouse_sim.enums import CellType, LoadSize, RobotStatus
from warehouse_sim.grid import GridCell
from warehouse_sim.robots.base_robot import Robot


class TestRobot(Robot):
    """Minimal concrete test double for the abstract Robot contract."""

    def perform_task(self) -> None:
        return None

    def can_enter(self, cell: GridCell) -> bool:
        return cell.is_walkable()

    def can_carry(self, load_size: LoadSize) -> bool:
        return load_size is LoadSize.SMALL

    def get_type(self) -> str:
        return "TestRobot"


class IncompleteRobot(Robot):
    """Test double intentionally missing abstract methods."""

    def perform_task(self) -> None:
        return None


class RobotTests(unittest.TestCase):
    def make_position(self) -> GridCell:
        return GridCell(1, 2, CellType.FLOOR)

    def make_robot(self, **overrides: object) -> TestRobot:
        values: dict[str, object] = {
            "robot_id": "robot-1",
            "position": self.make_position(),
            "battery": 100,
            "movement_layer": "ground",
        }
        values.update(overrides)
        return TestRobot(**values)  # type: ignore[arg-type]

    def test_abstract_robot_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            Robot("robot-1", self.make_position(), 100, "ground")

    def test_incomplete_subclass_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            IncompleteRobot("robot-1", self.make_position(), 100, "ground")

    def test_valid_concrete_subclass_construction(self) -> None:
        robot = self.make_robot()
        self.assertEqual(robot.robot_id, "robot-1")
        self.assertEqual(robot.get_type(), "TestRobot")

    def test_invalid_robot_identifier(self) -> None:
        with self.assertRaises(TypeError):
            self.make_robot(robot_id=7)
        with self.assertRaises(ValueError):
            self.make_robot(robot_id="")
        with self.assertRaises(ValueError):
            self.make_robot(robot_id="   ")

    def test_invalid_position(self) -> None:
        with self.assertRaises(TypeError):
            self.make_robot(position=(1, 2))

    def test_battery_boundaries_are_valid(self) -> None:
        self.assertEqual(self.make_robot(battery=0).battery, 0)
        self.assertEqual(self.make_robot(battery=100).battery, 100)

    def test_invalid_battery_values(self) -> None:
        with self.assertRaises(TypeError):
            self.make_robot(battery=True)
        with self.assertRaises(ValueError):
            self.make_robot(battery=float("nan"))
        with self.assertRaises(ValueError):
            self.make_robot(battery=-1)
        with self.assertRaises(ValueError):
            self.make_robot(battery=101)

    def test_invalid_robot_state(self) -> None:
        with self.assertRaises(TypeError):
            self.make_robot(state="IDLE")
        robot = self.make_robot(state=RobotStatus.WAITING)
        self.assertIs(robot.state, RobotStatus.WAITING)

    def test_invalid_movement_layer(self) -> None:
        with self.assertRaises(TypeError):
            self.make_robot(movement_layer=1)
        with self.assertRaises(ValueError):
            self.make_robot(movement_layer="")
        with self.assertRaises(ValueError):
            self.make_robot(movement_layer="   ")

    def test_initial_state_is_idle(self) -> None:
        self.assertIs(self.make_robot().state, RobotStatus.IDLE)

    def test_current_order_is_optional(self) -> None:
        self.assertIsNone(self.make_robot().current_order)

    def test_accessors_are_read_only(self) -> None:
        robot = self.make_robot()
        with self.assertRaises(AttributeError):
            robot.robot_id = "other"  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            robot.position = self.make_position()  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            robot.battery = 50  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            robot.state = RobotStatus.FAULTED  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            robot.movement_layer = "air"  # type: ignore[misc]

    def test_protected_attributes_exist(self) -> None:
        robot = self.make_robot()
        self.assertEqual(robot._robot_id, "robot-1")
        self.assertIs(robot._position, robot.position)
        self.assertEqual(robot._battery, 100)

    def test_class_level_battery_member_exists(self) -> None:
        self.assertEqual(Robot.MAX_BATTERY_LEVEL, 100)

    def test_abstract_behaviour_is_available_on_concrete_subclass(self) -> None:
        robot = self.make_robot()
        self.assertIsNone(robot.perform_task())
        self.assertTrue(robot.can_enter(self.make_position()))
        self.assertTrue(robot.can_carry(LoadSize.SMALL))
        self.assertFalse(robot.can_carry(LoadSize.LARGE))

    def test_abstract_method_bodies_raise_when_called_directly(self) -> None:
        robot = self.make_robot()
        with self.assertRaises(NotImplementedError):
            Robot.perform_task(robot)
        with self.assertRaises(NotImplementedError):
            Robot.can_enter(robot, self.make_position())
        with self.assertRaises(NotImplementedError):
            Robot.can_carry(robot, LoadSize.SMALL)
        with self.assertRaises(NotImplementedError):
            Robot.get_type(robot)

    def test_repr_is_meaningful(self) -> None:
        representation = repr(self.make_robot())
        self.assertIn("TestRobot", representation)
        self.assertIn("robot-1", representation)
        self.assertIn("battery=100", representation)
        self.assertIn("ground", representation)


if __name__ == "__main__":
    unittest.main()
