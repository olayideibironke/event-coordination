import json, tempfile, unittest, shutil
from pathlib import Path
import event_planning as ep
class PipelineTests(unittest.TestCase):
 def test_schedule_and_headcount(self):
  self.assertEqual(len(ep.schedule_demos()),12); self.assertTrue(ep.validate_schedule(ep.schedule_demos())); self.assertEqual(ep.headcount([{'count':4,'status':'confirmed','evidence_id':'e'}])['people'],4)
 def test_quotes_and_status(self):
  self.assertEqual(ep.compare_quotes([{'option_id':'x','capacity':2,'cost_twd':100,'evidence_ids':['e']}],3)[0]['feasibility'],'infeasible'); self.assertEqual(ep.run_status(ep.registry()),'blocked')
 def test_run_isolated_and_linked(self):
  root=ep.ROOT/'.test-tmp'
  if root.exists(): shutil.rmtree(root)
  try:
   root.mkdir(); (root/'deliverables').mkdir(); r=ep.execute(root=root); self.assertEqual(len(r['snapshots']),9); self.assertEqual(r['status'],'blocked'); ps=[root/x for x in r['snapshots']]
   for i,p in enumerate(ps):
    d=json.loads(p.read_text()); self.assertEqual(d['sequence'],i+1)
    if i:self.assertEqual(d['predecessor']['snapshot_id'],json.loads(ps[i-1].read_text())['snapshot_id'])
   self.assertTrue((root/'deliverables/event-calendar.ics').read_text().startswith('BEGIN:VCALENDAR')); self.assertIn('UNSENT DRAFT',(root/'deliverables/draft-communications.md').read_text())
  finally:
   if root.exists(): shutil.rmtree(root)
if __name__=='__main__': unittest.main()
