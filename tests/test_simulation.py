"""Simulation tests. Synthetic records are never promoted into real evidence."""
import csv
import tempfile
import unittest
from pathlib import Path

import demo_scenarios
from planning_analysis import evaluate_quotes


class IsolatedScenarioTests(unittest.TestCase):
    def test_synthetic_baseline_and_attendance_growth(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            result = demo_scenarios.build_demo(output_dir=folder)
            self.assertEqual([x["planning_people"] for x in result], [80, 120])
            first = {x["option_id"]: x for x in result[0]["options"]}
            second = {x["option_id"]: x for x in result[1]["options"]}
            self.assertEqual(first["SIM-A"]["feasibility"], "feasible")
            self.assertEqual(second["SIM-A"]["feasibility"], "infeasible")
            self.assertIn("Capacity below planning headcount", second["SIM-A"]["tradeoffs"])
            self.assertEqual(first["SIM-B"]["feasibility"], "conditional")
            self.assertEqual(first["SIM-C"]["feasibility"], "infeasible")
            self.assertIn("event-plan.md", result[1]["affected_outputs"])
            self.assertTrue(all(o["approval_status"] == "pending"
                                for scenario in result for o in scenario["options"]))
            report = (folder / "SIMULATION_ONLY_report.md").read_text()
            self.assertIn("SYNTHETIC TEST DATA ONLY", report)
            self.assertIn("not be used as authoritative event evidence", report)
            with (folder / "SIMULATION_ONLY_comparisons.csv").open(newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 6)
            self.assertTrue(all(row["scenario"] in ("baseline", "increased-attendance")
                                for row in rows))

    def test_fixture_isolation_does_not_modify_real_deliverables(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            demo_scenarios.build_demo(output_dir=folder / "demo")
            self.assertFalse((folder / "deliverables").exists())
            self.assertFalse((folder / "interviews").exists())

    def test_reject_non_synthetic_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            manifest = folder / "fake.json"
            manifest.write_text('{"scenarios": [], "quotes": []}')
            with self.assertRaises(ValueError):
                demo_scenarios.build_demo(fixture=manifest, output_dir=folder / "demo")

    def test_business_date_quote_expiry(self):
        quote = {
            "option_id": "scenario", "quote_id": "SYNTHETIC-1",
            "evidence_id": "SYNTHETIC-QUOTE-1",
            "base_cost_twd": 1000, "additional_fees_twd": 0,
            "capacity": 100, "availability": "confirmed",
            "accessibility_verified": True, "scope_verified": True,
            "valid_until": "2026-08-27"
        }
        self.assertEqual(evaluate_quotes([quote], 20)[0]["feasibility"], "feasible")
        self.assertEqual(evaluate_quotes([quote], 20, as_of="2026-08-28")[0]["feasibility"], "infeasible")


if __name__ == "__main__":
    unittest.main()
