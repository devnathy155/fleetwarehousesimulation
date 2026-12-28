"""Tests for deterministic simulation event logging."""

import tempfile
import unittest
from pathlib import Path

from warehouse_sim.simulation_logger import SimulationLogger


class SimulationLoggerTests(unittest.TestCase):
    def test_events_are_immutable_and_details_are_stable(self) -> None:
        logger = SimulationLogger()
        logger.record(2, "movement_completed", robot_id="r1", position=[1, 2])
        logger.record(0, "simulation_started", scenario="café")
        self.assertEqual(logger.events[0].details, (("position", [1, 2]), ("robot_id", "r1")))
        with self.assertRaises(AttributeError):
            logger.events.append(None)

    def test_json_lines_are_utf8_and_repeatable(self) -> None:
        first = SimulationLogger()
        second = SimulationLogger()
        for logger in (first, second):
            logger.record(0, "simulation_started", scenario="café")
            logger.record(1, "tick_started", tick_number=1)
        self.assertEqual(first.to_bytes(), second.to_bytes())
        self.assertIn("café".encode("utf-8"), first.to_bytes())
        self.assertTrue(first.to_bytes().endswith(b"\n"))

    def test_write_creates_exact_bytes(self) -> None:
        logger = SimulationLogger()
        logger.record(0, "simulation_started", scenario="test")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            logger.write(path)
            self.assertEqual(path.read_bytes(), logger.to_bytes())

    def test_invalid_event_arguments_are_rejected(self) -> None:
        logger = SimulationLogger()
        with self.assertRaises(TypeError):
            logger.record(True, "event")
        with self.assertRaises(ValueError):
            logger.record(-1, "event")
        with self.assertRaises(ValueError):
            logger.record(0, "")


if __name__ == "__main__":
    unittest.main()
