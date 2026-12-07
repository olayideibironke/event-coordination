"""Assignment-specific checks. No real supplier records or people are invented."""
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
import event_planning as ep
from planning_analysis import evaluate_quotes

class FormalAssignmentTests(unittest.TestCase):
    def test_business_clock_is_not_the_actual_run_date(self):
        sample={"option_id":"q","quote_id":"vendor-1","evidence_id":"source-1",
          "base_cost_twd":1000,"additional_fees_twd":0,"capacity":20,
          "availability":"confirmed","accessibility_verified":True,
          "scope_verified":True,"valid_until":"2026-09-01"}
        self.assertEqual(evaluate_quotes([sample],10)[0]["feasibility"],"feasible")
        self.assertEqual(evaluate_quotes([sample],10,as_of="2026-12-07")[0]["feasibility"],"infeasible")

    def test_all_nine_snapshots_and_draft_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            result=ep.execute(root=root)
            self.assertEqual(result["status"],"blocked")
            paths=sorted((root/"deliverables"/"snapshots").glob("*.json"))
            self.assertEqual(len(paths),9)
            self.assertEqual(len({json.loads(p.read_text())["run_id"] for p in paths}),1)
            calendar=(root/"deliverables/event-calendar.ics").read_bytes().decode("utf-8")
            for marker in ["BEGIN:VCALENDAR","VERSION:2.0","METHOD:PUBLISH","BEGIN:VEVENT","STATUS:TENTATIVE","DTSTAMP:","DTSTART:","DTEND:","UID:"]:
                self.assertIn(marker,calendar)
            self.assertTrue(calendar.endswith("END:VCALENDAR\r\n"))
            plan=(root/"deliverables/event-plan.md").read_text(encoding="utf-8")
            for section in ["Business clock:","Planning headcount","Vendor options","Accessibility","review requests"]:
                self.assertIn(section,plan)
            self.assertIn("26T12:00:00+08:00",plan)
            comm=(root/"deliverables/draft-communications.md").read_text(encoding="utf-8")
            self.assertGreaterEqual(comm.count("UNSENT DRAFT"),2)
            final=json.loads(paths[-1].read_text())
            self.assertEqual(len(final["state"]["artifacts"]),4)
            for entry in final["state"]["artifacts"]:
                p=root/entry["path"]
                self.assertEqual(entry["sha256"],"sha256:"+ep.sha(p))
            with (root/"deliverables/vendor-comparison.csv").open(newline="",encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))),0)

    def test_missing_manifest_url_is_valid_blocked_evidence_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            entry={"id":"source-floor-plan","source_role":"floor-plan-or-image","owner":"Operations"}
            manifest=root/"sources.json"
            manifest.write_text(json.dumps([entry]),encoding="utf-8")
            r=ep.execute(config=manifest,root=root)
            self.assertEqual(r["status"],"blocked")
            source=r["sources"][0]
            self.assertEqual(source["retrieval_status"],"unavailable")
            self.assertEqual(source["locator"],"missing-source-definition")
            self.assertEqual(source["source_role"],"floor-plan-or-image")

if __name__=="__main__":
    unittest.main()
