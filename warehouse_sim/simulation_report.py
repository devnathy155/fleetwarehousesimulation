"""Stable summary reporting derived from completed SimulationEngine state."""

from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType


class SimulationReport:
    """Create and serialise reconciled simulation statistics."""

    __slots__ = ("_summary",)

    def __init__(self, summary: dict) -> None:
        self._summary = MappingProxyType(dict(summary))

    @property
    def summary(self) -> MappingProxyType:
        return self._summary

    def to_dict(self) -> dict:
        return dict(self._summary)

    def to_bytes(self) -> bytes:
        return (json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")

    def write(self, path: str | Path) -> None:
        if not isinstance(path, (str, Path)):
            raise TypeError("path must be a string or pathlib.Path")
        Path(path).write_bytes(self.to_bytes())

    @classmethod
    def from_engine(cls, engine) -> "SimulationReport":
        scenario = engine.scenario
        statistics = engine.statistics
        robot_types = {robot.robot_id: robot.get_type() for robot in scenario.robots}
        delivered_by_type: dict[str, list[int]] = {}
        for order in scenario.orders:
            if order.completed_tick is None or order.assigned_robot_id is None:
                continue
            robot_type = robot_types.get(order.assigned_robot_id)
            if robot_type is not None:
                delivered_by_type.setdefault(robot_type, []).append(
                    order.completed_tick - order.created_tick
                )
        averages = {
            robot_type: round(sum(times) / len(times), 3) if times else None
            for robot_type, times in sorted(delivered_by_type.items())
        }
        for robot_type in sorted({robot.get_type() for robot in scenario.robots}):
            averages.setdefault(robot_type, None)
        pending = [order.order_id for order in scenario.orders if order.status.value == "pending"]
        active = [
            order.order_id for order in scenario.orders
            if order.status.value in {"assigned", "in_progress"}
        ]
        return cls({
            "scenario_name": scenario.name,
            "effective_seed": engine.effective_seed,
            "total_ticks": statistics.total_ticks,
            "termination_reason": statistics.termination_reason,
            "total_orders": statistics.total_orders,
            "delivered_orders": statistics.delivered_orders,
            "undelivered_orders": statistics.undelivered_orders,
            "pending_orders": pending,
            "active_orders": active,
            "faults_processed": statistics.faults_processed,
            "faults_recovered": statistics.faults_recovered,
            "scheduled_faults": statistics.scheduled_faults,
            "random_faults": statistics.random_faults,
            "deadlocks_detected": statistics.deadlocks_detected,
            "deadlocks_resolved": statistics.deadlocks_resolved,
            "deadlocks_unresolved": statistics.deadlocks_unresolved,
            "charging_events": statistics.charging_events,
            "drone_scans": statistics.drone_scans,
            "scanned_cells": statistics.scanned_cells,
            "final_robots": [
                {
                    "robot_id": robot.robot_id,
                    "type": robot.get_type(),
                    "state": robot.state.value,
                    "position": list(robot.position.get_position()),
                    "battery": robot.battery,
                }
                for robot in scenario.robots
            ],
            "average_delivery_time_by_robot_type": averages,
        })
