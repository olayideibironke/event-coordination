"""Integrity tests for the submitted snapshot chain and draft artifacts."""
import json
import tempfile
import unittest
from pathlib import Path

import event_planning as ep


class SnapshotIntegrityTests(unittest.TestCase):
    def test_stage_eight_drafts_and_stage_nine_chain_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ep.execute(root=root)
            snapshots=root/"deliverables/snapshots"
            self.assertTrue(ep.validate_snapshots(snapshots))
            stage8=json.loads((snapshots/"08-draft-propagation.json").read_text())
            self.assertEqual(len(stage8["state"]["artifact_drafts"]),4)
            stage9=json.loads((snapshots/"09-publication-validation.json").read_text())
            self.assertEqual(stage9["predecessor"]["sha256"],
                "sha256:"+ep.sha(snapshots/"08-draft-propagation.json"))

    def test_tampering_with_final_artifact_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            ep.execute(root=root)
            target=root/"deliverables/event-plan.md"
            target.write_text(target.read_text()+"\nUNAUTHORIZED CHANGE\n")
            with self.assertRaises(ValueError):
                ep.validate_snapshots(root/"deliverables/snapshots")

    def test_missing_required_floorplan_never_misreports_complete(self):
        self.assertEqual(ep.run_status([]),"blocked")
        self.assertEqual(ep.run_status([{"id":"a","source_role":"event-brief",
                          "retrieval_status":"retrieved"}]),"blocked")

if __name__=="__main__":
    unittest.main()
