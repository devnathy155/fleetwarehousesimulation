"""Command-line contract tests for scenario execution."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from warehouse_sim.__main__ import main


class CliTests(unittest.TestCase):
    def test_cli_writes_log_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = subprocess.run(
                [sys.executable, "-m", "warehouse_sim", "--scenario",
                 "scenarios/basic_warehouse.json", "--seed", "42",
                 "--log", str(root / "events.jsonl"), "--summary", str(root / "summary.json")],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["effective_seed"], 42)
            self.assertEqual(summary["delivered_orders"], 1)
            self.assertTrue((root / "events.jsonl").read_bytes().endswith(b"\n"))
            self.assertEqual(json.loads(result.stdout)["effective_seed"], 42)

    def test_cli_reports_missing_scenario(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "warehouse_sim", "--scenario", "missing.json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("scenario error", result.stderr)

    def test_cli_rejects_negative_seed(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "warehouse_sim", "--scenario",
             "scenarios/basic_warehouse.json", "--seed", "-1"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)

    def test_main_reports_invalid_output_path(self) -> None:
        result = main([
            "--scenario", "scenarios/basic_warehouse.json",
            "--log", "missing-directory/events.jsonl",
        ])
        self.assertEqual(result, 2)

    def test_main_runs_successfully_and_writes_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = main([
                "--scenario", "scenarios/basic_warehouse.json",
                "--seed", "42",
                "--log", str(root / "events.jsonl"),
                "--summary", str(root / "summary.json"),
            ])
            self.assertEqual(result, 0)
            self.assertTrue((root / "events.jsonl").exists())
            self.assertEqual(
                json.loads((root / "summary.json").read_text(encoding="utf-8"))["effective_seed"],
                42,
            )

    def test_main_reports_missing_scenario(self) -> None:
        self.assertEqual(main(["--scenario", "missing.json"]), 2)


if __name__ == "__main__":
    unittest.main()
