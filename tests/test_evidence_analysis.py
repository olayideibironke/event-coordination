import json
import tempfile
import unittest
from pathlib import Path

import event_planning as workflow
from planning_analysis import planning_headcount, evaluate_quotes, affected_outputs, review_actions


class EvidenceDrivenPlanningTests(unittest.TestCase):
    def test_headcount_requires_traceable_distinct_records(self):
        rows = [
            {"attendee_id": "group-1", "status": "confirmed", "count": 7, "evidence_id": "registrations-v1"},
            {"attendee_id": "group-2", "status": "pending", "count": 3, "evidence_id": "registrations-v1"},
            {"attendee_id": "group-3", "status": "declined", "count": 9, "evidence_id": "registrations-v1"},
        ]
        result = planning_headcount(rows)
        self.assertEqual(result["people"], 10)
        self.assertEqual(result["status"], "supported")
        self.assertIsNone(planning_headcount(rows + [rows[0]])["people"])
        self.assertIsNone(planning_headcount([])["people"])

    def test_quote_rejects_capacity_and_budget_breaches(self):
        options = evaluate_quotes([
            {"option_id": "budget-breach", "quote_id": "q1", "evidence_id": "quote-file",
             "base_cost_twd": 520000, "additional_fees_twd": 100,
             "capacity": 200, "availability": "confirmed",
             "accessibility_verified": True, "scope_verified": True,
             "valid_until": "2027-01-01"},
            {"option_id": "low-capacity", "quote_id": "q2", "evidence_id": "quote-file",
             "base_cost_twd": 20000, "additional_fees_twd": 0,
             "capacity": 8, "availability": "confirmed",
             "accessibility_verified": True, "scope_verified": True,
             "valid_until": "2027-01-01"},
        ], people=10, as_of="2026-12-07")
        self.assertEqual([v["feasibility"] for v in options], ["infeasible", "infeasible"])

    def test_quote_fail_closed_and_does_not_grant_approval(self):
        row = {"option_id": "unknown", "quote_id": "q3", "evidence_id": "quote-file"}
        option = evaluate_quotes([row], people=None, as_of="2026-12-07")[0]
        self.assertEqual(option["feasibility"], "conditional")
        self.assertEqual(option["approval_status"], "pending")
        self.assertTrue(option["unresolved"])
        with self.assertRaises(ValueError):
            evaluate_quotes([{"option_id": "q3"}], people=1)

    def test_change_propagation(self):
        outputs = affected_outputs(["attendee-signals", "venue-page"])
        self.assertIn("vendor-comparison.csv", outputs)
        self.assertIn("event-calendar.ics", outputs)
        with self.assertRaises(ValueError):
            affected_outputs(["made-up-source-role"])

    def test_missing_source_creates_human_queue(self):
        actions = review_actions(workflow.registry())
        self.assertGreaterEqual(len(actions), 8)
        self.assertTrue(all(a["owner"] for a in actions))

    def test_pipeline_accepts_evidence_tagged_records_without_inventing_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "planning.json"
            config.write_text(json.dumps({
                "as_of": "2026-12-07",
                "attendees": [{"attendee_id": "g1", "status": "confirmed", "count": 12, "evidence_id": "registration-source"}],
                "quotes": [{"option_id": "option-a", "quote_id": "vendor-quote-a", "evidence_id": "vendor-evidence",
                            "base_cost_twd": 400000, "additional_fees_twd": 10000, "capacity": 8,
                            "availability": "confirmed", "accessibility_verified": True,
                            "scope_verified": True, "valid_until": "2027-01-01"}],
                "changed_source_roles": ["attendee-signals"]
            }), encoding="utf-8")
            result = workflow.execute(root=root, planning_data=config)
            self.assertEqual(len(result["snapshots"]), 9)
            # No authoritative source locations supplied, so the package stays blocked.
            self.assertEqual(result["status"], "blocked")
            check = json.loads((root / "deliverables/snapshots/06-feasibility-testing.json").read_text())
            self.assertEqual(check["state"]["option_results"][0]["feasibility"], "infeasible")
            csv_text = (root / "deliverables/vendor-comparison.csv").read_text()
            self.assertIn("vendor-quote-a", csv_text)
            draft = json.loads((root / "deliverables/snapshots/08-draft-propagation.json").read_text())
            self.assertTrue(draft["state"]["affected_dependencies"])
            for stage in range(2, 10):
                prev = list(sorted((root / "deliverables/snapshots").glob("*.json")))[stage-2]
                curr = list(sorted((root / "deliverables/snapshots").glob("*.json")))[stage-1]
                self.assertEqual(json.loads(curr.read_text())["predecessor"]["sha256"], "sha256:" + workflow.sha(prev))


if __name__ == "__main__":
    unittest.main()
