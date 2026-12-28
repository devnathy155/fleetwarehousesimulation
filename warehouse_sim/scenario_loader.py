"""Validated, deterministic JSON scenario loading for the warehouse domain."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from numbers import Real
from pathlib import Path
from typing import Any

from warehouse_sim.charging_dock import ChargingDock
from warehouse_sim.enums import CellType, LoadSize
from warehouse_sim.grid import Grid, GridCell
from warehouse_sim.movement_coordinator import MovementCoordinator
from warehouse_sim.order import Order
from warehouse_sim.order_manager import OrderManager
from warehouse_sim.robots.base_robot import Robot
from warehouse_sim.robots.drone_scanner import DroneScanner
from warehouse_sim.robots.eco_robot import EcoRobot
from warehouse_sim.robots.forklift_robot import ForkliftRobot
from warehouse_sim.robots.picker_robot import PickerRobot
from warehouse_sim.warehouse import Warehouse


class ScenarioValidationError(ValueError):
    """Raised when a JSON scenario is malformed or violates domain rules."""


@dataclass(frozen=True, slots=True)
class FaultConfiguration:
    """A validated future-tick fault request; it does not execute a fault."""

    robot_id: str
    tick: int
    reason: str


@dataclass(frozen=True, slots=True)
class RecoveryConfiguration:
    """A validated future-tick robot recovery request."""

    robot_id: str
    tick: int


@dataclass(frozen=True, slots=True)
class RandomFaultConfiguration:
    """Validated optional stochastic fault settings."""

    probability: float = 0.0
    recovery_ticks: int | None = None


@dataclass(frozen=True, slots=True)
class Scenario:
    """Constructed initial state returned by :class:`ScenarioLoader`."""

    name: str
    warehouse: Warehouse
    robots: tuple[Robot, ...]
    orders: tuple[Order, ...]
    order_manager: OrderManager
    movement_coordinator: MovementCoordinator
    random_seed: int | None
    max_ticks: int
    faults: tuple[FaultConfiguration, ...]
    recoveries: tuple[RecoveryConfiguration, ...]
    random_faults: RandomFaultConfiguration


class ScenarioLoader:
    """Load and validate JSON without running simulation ticks."""

    DEFAULT_MAX_TICKS = 100

    def load(self, path: str | Path) -> Scenario:
        """Load a UTF-8 JSON file and construct one validated Scenario."""
        if not isinstance(path, (str, Path)):
            raise TypeError("path must be a string or pathlib.Path")
        scenario_path = Path(path)
        try:
            text = scenario_path.read_text(encoding="utf-8")
        except FileNotFoundError as error:
            raise FileNotFoundError(f"scenario file not found: {scenario_path}") from error
        except OSError as error:
            raise ScenarioValidationError(
                f"could not read scenario file {scenario_path}: {error}"
            ) from error
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise ScenarioValidationError(
                f"malformed JSON at line {error.lineno}, column {error.colno}"
            ) from error
        return self.from_mapping(data, source=str(scenario_path))

    def from_mapping(self, data: Any, *, source: str = "scenario") -> Scenario:
        """Validate a decoded JSON object and construct domain objects."""
        normalized = self._validate(data, source)
        try:
            return self._construct(normalized)
        except (TypeError, ValueError, KeyError) as error:
            raise ScenarioValidationError(
                f"{source}: scenario construction failed: {error}"
            ) from error

    def _validate(self, data: Any, source: str) -> dict[str, Any]:
        if not isinstance(data, dict):
            self._error(source, "root must be a JSON object")
        self._required(data, "name", str, source)
        if not data["name"].strip():
            self._error(source, "name must not be empty")
        warehouse_data = self._required(data, "warehouse", dict, source)
        robots_data = self._required(data, "robots", list, source)
        orders_data = self._required(data, "orders", list, source)
        width = self._positive_int(
            self._required(warehouse_data, "width", int, "warehouse"), "warehouse.width"
        )
        height = self._positive_int(
            self._required(warehouse_data, "height", int, "warehouse"), "warehouse.height"
        )
        cells_data = self._required(warehouse_data, "cells", list, "warehouse")
        cells = self._validate_cells(cells_data, width, height)
        dock_positions = self._validate_docks(
            warehouse_data.get("charging_docks"), cells, width, height
        )
        battery = self._validate_battery_config(data.get("battery_config"))
        robots = self._validate_robots(robots_data, cells, width, height, battery)
        orders = self._validate_orders(orders_data, width, height)
        simulation = data.get("simulation", {})
        if not isinstance(simulation, dict):
            self._error("simulation", "must be an object")
        random_seed = simulation.get("random_seed")
        if random_seed is not None:
            self._non_negative_int(random_seed, "simulation.random_seed")
        max_ticks = simulation.get("max_ticks", self.DEFAULT_MAX_TICKS)
        self._positive_int(max_ticks, "simulation.max_ticks")
        faults = self._validate_faults(data.get("faults", []), robots)
        recoveries = self._validate_recoveries(data.get("recoveries", []), robots)
        random_faults = self._validate_random_faults(data.get("random_faults"))
        return {
            "name": data["name"].strip(), "width": width, "height": height,
            "cells": cells, "dock_positions": dock_positions, "battery": battery,
            "robots": robots, "orders": orders, "random_seed": random_seed,
            "max_ticks": max_ticks, "faults": faults, "recoveries": recoveries,
            "random_faults": random_faults,
        }

    def _construct(self, data: dict[str, Any]) -> Scenario:
        cells = [GridCell(x, y, cell_type) for x, y, cell_type in data["cells"]]
        grid = Grid(data["width"], data["height"], cells)
        docks = [ChargingDock(grid.get_cell(*position)) for position in data["dock_positions"]]
        warehouse = Warehouse(grid, docks)
        robots = tuple(self._make_robot(spec, warehouse) for spec in data["robots"])
        robot_list = list(robots)
        order_manager = OrderManager(warehouse, robot_list)
        orders = tuple(self._make_order(spec, warehouse) for spec in data["orders"])
        for order in orders:
            if order.created_tick == 0:
                order_manager.add_order(order)
        coordinator = MovementCoordinator(warehouse, robot_list)
        faults = tuple(FaultConfiguration(**fault) for fault in data["faults"])
        return Scenario(
            name=data["name"], warehouse=warehouse, robots=robots, orders=orders,
            order_manager=order_manager, movement_coordinator=coordinator,
            random_seed=data["random_seed"], max_ticks=data["max_ticks"], faults=faults,
            recoveries=tuple(RecoveryConfiguration(**recovery) for recovery in data["recoveries"]),
            random_faults=data["random_faults"],
        )

    @classmethod
    def _validate_cells(cls, values, width: int, height: int) -> list[tuple[int, int, CellType]]:
        if not isinstance(values, list) or not values:
            cls._error("warehouse.cells", "must be a non-empty list")
        result = []
        seen: set[tuple[int, int]] = set()
        for index, value in enumerate(values):
            section = f"warehouse.cells[{index}]"
            if not isinstance(value, dict):
                cls._error(section, "must be an object")
            x, y = cls._coordinate(value.get("x"), value.get("y"), section, width, height)
            if (x, y) in seen:
                cls._error(section, f"duplicate coordinate {(x, y)}")
            cell_type = value.get("type")
            if not isinstance(cell_type, str):
                cls._error(f"{section}.type", "must be a string")
            try:
                parsed_type = CellType(cell_type)
            except ValueError as error:
                cls._error(f"{section}.type", f"unsupported cell type: {cell_type}", error)
            seen.add((x, y))
            result.append((x, y, parsed_type))
        expected = {(x, y) for x in range(width) for y in range(height)}
        missing = expected - seen
        if missing:
            cls._error("warehouse.cells", f"missing coordinates: {sorted(missing)}")
        return result

    @classmethod
    def _validate_docks(cls, values, cells, width: int, height: int) -> tuple[tuple[int, int], ...]:
        expected = {(x, y) for x, y, cell_type in cells if cell_type is CellType.CHARGING_DOCK}
        if values is None:
            return tuple(sorted(expected))
        if not isinstance(values, list):
            cls._error("warehouse.charging_docks", "must be a list")
        positions = []
        for index, value in enumerate(values):
            position = cls._coordinate_value(value, f"warehouse.charging_docks[{index}]", width, height)
            if position in positions:
                cls._error(f"warehouse.charging_docks[{index}]", "duplicate coordinate")
            positions.append(position)
            if position not in expected:
                cls._error(f"warehouse.charging_docks[{index}]", "must reference a charging_dock cell")
        if set(positions) != expected:
            cls._error("warehouse.charging_docks", "must match all charging_dock cells")
        return tuple(sorted(positions))

    @classmethod
    def _validate_battery_config(cls, value) -> dict[str, int]:
        from warehouse_sim.robots.base_robot import Robot
        if value is None:
            return {
                "low_battery_threshold": Robot.DEFAULT_LOW_BATTERY_THRESHOLD,
                "movement_energy_cost": Robot.DEFAULT_MOVEMENT_ENERGY_COST,
                "charging_rate": Robot.DEFAULT_CHARGING_RATE,
            }
        if not isinstance(value, dict):
            cls._error("battery_config", "must be an object")
        result = {
            "low_battery_threshold": value.get("low_battery_threshold", Robot.DEFAULT_LOW_BATTERY_THRESHOLD),
            "movement_energy_cost": value.get("movement_energy_cost", Robot.DEFAULT_MOVEMENT_ENERGY_COST),
            "charging_rate": value.get("charging_rate", Robot.DEFAULT_CHARGING_RATE),
        }
        try:
            Robot._validate_battery_configuration(**result)
        except (TypeError, ValueError) as error:
            cls._error("battery_config", str(error), error)
        return result

    @classmethod
    def _validate_robots(cls, values, cells, width, height, battery):
        if not isinstance(values, list):
            cls._error("robots", "must be a list")
        cell_types = {(x, y): cell_type for x, y, cell_type in cells}
        result = []
        identifiers: set[str] = set()
        layers: set[tuple[str, tuple[int, int]]] = set()
        for index, value in enumerate(values):
            section = f"robots[{index}]"
            if not isinstance(value, dict):
                cls._error(section, "must be an object")
            robot_id = cls._identifier(value.get("id"), f"{section}.id")
            if robot_id in identifiers:
                cls._error(section, f"duplicate robot identifier: {robot_id}")
            robot_type = value.get("type")
            if robot_type not in {"picker", "forklift", "drone", "eco"}:
                cls._error(f"{section}.type", f"unsupported robot type: {robot_type}")
            position = cls._coordinate_value(value.get("position"), f"{section}.position", width, height)
            battery_level = cls._bounded_number(value.get("battery"), f"{section}.battery", 0, 100)
            if robot_type == "drone":
                scan_range = cls._positive_int(value.get("scan_range"), f"{section}.scan_range")
            else:
                scan_range = None
                if "scan_range" in value:
                    cls._error(f"{section}.scan_range", "is only valid for drones")
            layer = "air" if robot_type == "drone" else "ground"
            if (layer, position) in layers:
                cls._error(section, f"same-layer occupancy conflict at {position}")
            if robot_type == "forklift" and cell_types[position] is CellType.BLOCKED:
                cls._error(section, "forklift cannot start on a blocked cell")
            identifiers.add(robot_id)
            layers.add((layer, position))
            robot_battery = dict(battery)
            if robot_type == "eco" and "movement_energy_cost" not in value:
                robot_battery["movement_energy_cost"] = EcoRobot.DEFAULT_MOVEMENT_ENERGY_COST
            for key in ("low_battery_threshold", "movement_energy_cost", "charging_rate"):
                if key in value:
                    robot_battery[key] = value[key]
            try:
                Robot._validate_battery_configuration(**robot_battery)
            except (TypeError, ValueError) as error:
                cls._error(f"{section}.battery_config", str(error), error)
            result.append({"id": robot_id, "type": robot_type, "position": position,
                           "battery": battery_level, "scan_range": scan_range,
                           "battery_config": robot_battery})
        return result

    @classmethod
    def _validate_orders(cls, values, width, height):
        if not isinstance(values, list):
            cls._error("orders", "must be a list")
        result = []
        identifiers: set[str] = set()
        for index, value in enumerate(values):
            section = f"orders[{index}]"
            if not isinstance(value, dict):
                cls._error(section, "must be an object")
            order_id = cls._identifier(value.get("id"), f"{section}.id")
            if order_id in identifiers:
                cls._error(section, f"duplicate order identifier: {order_id}")
            pickup = cls._coordinate_value(value.get("pickup"), f"{section}.pickup", width, height)
            delivery = cls._coordinate_value(value.get("delivery"), f"{section}.delivery", width, height)
            if pickup == delivery:
                cls._error(section, "pickup and delivery must differ")
            load_size = value.get("load_size")
            try:
                parsed_load = LoadSize(load_size)
            except (ValueError, TypeError) as error:
                cls._error(f"{section}.load_size", f"unsupported load size: {load_size}", error)
            created_tick = cls._non_negative_int(value.get("created_tick", 0), f"{section}.created_tick")
            identifiers.add(order_id)
            result.append({"id": order_id, "pickup": pickup, "delivery": delivery,
                           "load_size": parsed_load, "created_tick": created_tick})
        return result

    @classmethod
    def _validate_faults(cls, values, robots):
        if not isinstance(values, list):
            cls._error("faults", "must be a list")
        robot_ids = {robot["id"] for robot in robots}
        result = []
        for index, value in enumerate(values):
            section = f"faults[{index}]"
            if not isinstance(value, dict):
                cls._error(section, "must be an object")
            robot_id = cls._identifier(value.get("robot_id"), f"{section}.robot_id")
            if robot_id not in robot_ids:
                cls._error(f"{section}.robot_id", "must reference a declared robot")
            tick = cls._non_negative_int(value.get("tick"), f"{section}.tick")
            reason = value.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                cls._error(f"{section}.reason", "must be a non-empty string")
            result.append({"robot_id": robot_id, "tick": tick, "reason": reason.strip()})
        return result

    @classmethod
    def _validate_recoveries(cls, values, robots):
        if not isinstance(values, list):
            cls._error("recoveries", "must be a list")
        robot_ids = {robot["id"] for robot in robots}
        result = []
        seen: set[tuple[str, int]] = set()
        for index, value in enumerate(values):
            section = f"recoveries[{index}]"
            if not isinstance(value, dict):
                cls._error(section, "must be an object")
            robot_id = cls._identifier(value.get("robot_id"), f"{section}.robot_id")
            if robot_id not in robot_ids:
                cls._error(f"{section}.robot_id", "must reference a declared robot")
            tick = cls._non_negative_int(value.get("tick"), f"{section}.tick")
            if (robot_id, tick) in seen:
                cls._error(section, "duplicate recovery event")
            seen.add((robot_id, tick))
            result.append({"robot_id": robot_id, "tick": tick})
        return result

    @classmethod
    def _validate_random_faults(cls, value):
        if value is None:
            return RandomFaultConfiguration()
        if not isinstance(value, dict):
            cls._error("random_faults", "must be an object")
        probability = value.get("probability", 0.0)
        if isinstance(probability, bool) or not isinstance(probability, Real):
            cls._error("random_faults.probability", "must be numeric")
        if not math.isfinite(probability):
            cls._error("random_faults.probability", "must be finite")
        if not 0.0 <= probability <= 1.0:
            cls._error("random_faults.probability", "must be between 0.0 and 1.0")
        recovery_ticks = value.get("recovery_ticks")
        if recovery_ticks is not None:
            recovery_ticks = cls._positive_int(
                recovery_ticks, "random_faults.recovery_ticks"
            )
        return RandomFaultConfiguration(float(probability), recovery_ticks)

    @staticmethod
    def _make_robot(spec, warehouse):
        position = warehouse.get_cell(*spec["position"])
        common = dict(
            robot_id=spec["id"], position=position, battery=spec["battery"],
            low_battery_threshold=spec["battery_config"]["low_battery_threshold"],
            movement_energy_cost=spec["battery_config"]["movement_energy_cost"],
            charging_rate=spec["battery_config"]["charging_rate"],
        )
        if spec["type"] == "picker":
            return PickerRobot(**common)
        if spec["type"] == "forklift":
            return ForkliftRobot(**common)
        if spec["type"] == "eco":
            return EcoRobot(**common)
        return DroneScanner(scan_range=spec["scan_range"], **common)

    @staticmethod
    def _make_order(spec, warehouse):
        return Order(
            spec["id"], warehouse.get_cell(*spec["pickup"]),
            warehouse.get_cell(*spec["delivery"]), spec["load_size"], spec["created_tick"]
        )

    @classmethod
    def _required(cls, mapping, key, expected_type, section):
        if key not in mapping:
            cls._error(section, f"missing required field: {key}")
        value = mapping[key]
        if expected_type is int and (isinstance(value, bool) or not isinstance(value, int)):
            cls._error(f"{section}.{key}", "must be an integer")
        elif expected_type is not int and not isinstance(value, expected_type):
            cls._error(f"{section}.{key}", f"must be a {expected_type.__name__}")
        return value

    @classmethod
    def _coordinate_value(cls, value, section, width, height):
        if not isinstance(value, list) or len(value) != 2:
            cls._error(section, "must be a two-item coordinate array")
        return cls._coordinate(value[0], value[1], section, width, height)

    @classmethod
    def _coordinate(cls, x, y, section, width, height):
        if any(isinstance(value, bool) or not isinstance(value, int) for value in (x, y)):
            cls._error(section, "coordinates must be integers")
        if not (0 <= x < width and 0 <= y < height):
            cls._error(section, f"coordinate {(x, y)} is outside warehouse bounds")
        return x, y

    @classmethod
    def _identifier(cls, value, section):
        if not isinstance(value, str):
            cls._error(section, "must be a string")
        if not value.strip():
            cls._error(section, "must not be empty")
        return value.strip()

    @classmethod
    def _positive_int(cls, value, section):
        if isinstance(value, bool) or not isinstance(value, int):
            cls._error(section, "must be an integer")
        if value <= 0:
            cls._error(section, "must be positive")
        return value

    @classmethod
    def _non_negative_int(cls, value, section):
        if isinstance(value, bool) or not isinstance(value, int):
            cls._error(section, "must be an integer")
        if value < 0:
            cls._error(section, "must be non-negative")
        return value

    @classmethod
    def _bounded_int(cls, value, section, lower, upper):
        cls._non_negative_int(value, section)
        if not lower <= value <= upper:
            cls._error(section, f"must be between {lower} and {upper}")
        return value

    @classmethod
    def _bounded_number(cls, value, section, lower, upper):
        if isinstance(value, bool) or not isinstance(value, Real):
            cls._error(section, "must be numeric")
        if not math.isfinite(value):
            cls._error(section, "must be finite")
        if not lower <= value <= upper:
            cls._error(section, f"must be between {lower} and {upper}")
        return value

    @staticmethod
    def _error(section: str, message: str, cause: Exception | None = None):
        error = ScenarioValidationError(f"{section}: {message}")
        if cause is not None:
            raise error from cause
        raise error
