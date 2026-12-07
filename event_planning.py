"""Configurable evidence-first Challenge C workflow."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request,urlopen
import argparse,csv,hashlib,json,shutil
from planning_analysis import planning_headcount, evaluate_quotes, affected_outputs, review_actions
BUSINESS_CLOCK = '2026-08-26T12:00:00+08:00'  # exercise decision clock; retrieved_at uses actual UTC
ROOT=Path(__file__).resolve().parent
STAGES=['scope-and-approval-gates','source-capture','constraint-model','planning-baseline','option-generation','feasibility-testing','decision-and-approval','draft-propagation','publication-validation']
HEADERS=['option_id','quote_ids','planning_people','cost_twd','currency','feasibility','availability_status','evidence_ids','tradeoffs','unresolved','approval_status']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def utc(): return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def rec(i,s,ev=(),owner=None): return {'id':i,'summary':s,'evidence_ids':list(ev),'owner':owner,'rationale':None}
def registry():
 roles=[('event-brief','Event brief','Event owner'),('attendee-signals','Attendee and registration records','Programme leads'),('vendor-record','Vendor quotes','Category owners'),('budget','Budget allocations','Finance'),('calendar','Programme and calendar','Programme leads'),('venue-page','Venue coordination','Operations'),('floor-plan-or-image','Official venue floor plan or image','Operations'),('other','Accessibility and AV evidence','Operations')]
 return [{**rec('src-'+a,b+' source definition is missing',owner=c),'source_role':a,'locator':'missing-source-definition','retrieved_at':utc(),'retrieval_status':'unavailable','content_type':'unknown','version_metadata':None,'content_hash':None,'local_reference':None,'observations':[]} for a,b,c in roles]
def normalize_source(item):
 if not isinstance(item,dict): raise ValueError('Each source manifest entry must be an object')
 source_id=item.get('id'); role=item.get('source_role')
 allowed={'event-brief','attendee-signals','budget','vendor-record','venue-page','floor-plan-or-image','calendar','video','other'}
 if not isinstance(source_id,str) or not source_id or not all(ch.isalnum() or ch in '-_' for ch in source_id): raise ValueError('Source ID must use letters, digits, hyphens or underscores')
 if role not in allowed: raise ValueError('Unsupported source role: '+str(role))
 url=item.get('url')
 if url is not None and (not isinstance(url,str) or not url.startswith('https://')): raise ValueError('Authorized source URLs must use HTTPS')
 base=rec(source_id,item.get('summary') or 'Source '+role,owner=item.get('owner'))
 return {**base, 'source_role':role, 'url':url, 'locator':url or 'missing-source-definition',
  'retrieved_at':utc(),'retrieval_status':'unavailable','content_type':'unknown',
  'version_metadata':None,'content_hash':None,'local_reference':None,'observations':[]}

def retrieve(items,evidence,root=ROOT):
 evidence.mkdir(parents=True,exist_ok=True); out=[]
 for raw in items:
  s=normalize_source(raw)
  url=s.get('url')
  if not url: out.append({**s,'retrieval_status':'unavailable','retrieved_at':utc(),'content_type':'unknown','content_hash':None,'local_reference':None,'observations':[]}); continue
  try:
   with urlopen(Request(url,headers={'User-Agent':'event-planning-coordination-brief/1.0'}),timeout=20) as r: data=r.read(); ct=r.headers.get_content_type(); version={'etag':r.headers.get('ETag'),'last_modified':r.headers.get('Last-Modified'),'final_url':r.geturl()}
   p=evidence/(s['id']+'-'+hashlib.sha256(data).hexdigest()[:12]); p.write_bytes(data)
   out.append({**s,'locator':url,'url':url,'retrieval_status':'retrieved','retrieved_at':utc(),'content_type':ct,'version_metadata':version,'content_hash':'sha256:'+sha(p),'local_reference':str(p.relative_to(root)).replace('\\','/'),'observations':[]})
  except Exception as e: out.append({**s,'locator':url,'url':url,'retrieval_status':'unavailable','retrieved_at':utc(),'content_type':'unknown','version_metadata':None,'content_hash':None,'local_reference':None,'observations':[{'id':s['id']+'-error','summary':str(e),'locator':{'kind':'other','value':'retrieval'}}]})
 return out
def headcount(records,rule='confirmed+pending'):
 if not records:return {'people':None,'rule':rule,'evidence_ids':[],'status':'unverified'}
 return {'people':sum(int(x.get('count',0)) for x in records if x.get('status') in ('confirmed','pending')),'rule':rule,'evidence_ids':[x['evidence_id'] for x in records],'status':'supported'}
def compare_quotes(quotes,people):
 out=[]
 for q in quotes:
  cap=q.get('capacity'); cost=q.get('cost_twd'); f='unverified' if cap is None or cost is None else ('infeasible' if people is not None and cap<people else 'conditional')
  out.append({'option_id':q['option_id'],'quote_ids':q.get('quote_ids',[]),'planning_people':people,'cost_twd':cost,'currency':'TWD','feasibility':f,'availability_status':q.get('availability_status','unverified'),'evidence_ids':q.get('evidence_ids',[]),'tradeoffs':q.get('tradeoffs',[]),'unresolved':q.get('unresolved',[]),'approval_status':'pending'})
 return out
def schedule_demos(start=570): return [{'demo':i,'start_minute':start+i*13,'end_minute':start+i*13+10,'changeover_end_minute':start+i*13+13} for i in range(12)]
def validate_schedule(e): return all(e[i]['end_minute']<=e[i+1]['start_minute'] for i in range(len(e)-1))
def validate_snapshots(directory):
 """Validate the published 9-stage chain and exact draft/source hashes."""
 try:
  from jsonschema import Draft202012Validator
 except ImportError as e:
  raise RuntimeError('Install requirements.txt to validate snapshot schemas.') from e
 directory=Path(directory).resolve()
 project_root=directory.parent.parent
 schema=json.loads((ROOT/'snapshot.schema.json').read_text(encoding='utf-8'))
 validator=Draft202012Validator(schema)
 paths=sorted(directory.glob('[0-9][0-9]-*.json'))
 if len(paths)!=9: raise ValueError('Expected exactly nine stage snapshots')
 ids=set(); run_id=None; previous=None; source_ids=set()
 for i,p in enumerate(paths,1):
  d=json.loads(p.read_text(encoding='utf-8'))
  errors=sorted(validator.iter_errors(d),key=lambda error:list(map(str,error.path)))
  if errors: raise ValueError(str(p)+': '+'; '.join(str(error.message) for error in errors))
  if d['sequence']!=i or d['stage']!=STAGES[i-1]: raise ValueError('Stage mismatch '+str(p))
  if d['snapshot_id'] in ids: raise ValueError('Duplicate snapshot ID')
  ids.add(d['snapshot_id'])
  if run_id is None: run_id=d['run_id']
  if d['run_id']!=run_id: raise ValueError('Snapshot run_id mismatch')
  if previous:
   reference=d['predecessor']
   if reference['snapshot_id']!=json.loads(previous.read_text(encoding='utf-8'))['snapshot_id']:
    raise ValueError('Predecessor ID mismatch')
   if reference['path']!=str(previous.relative_to(project_root)).replace('\\','/'):
    raise ValueError('Predecessor path mismatch')
   if reference['sha256']!='sha256:'+sha(previous):
    raise ValueError('Predecessor hash mismatch')
   if reference['snapshot_id'] not in d['consumed_record_ids']:
    raise ValueError('Predecessor was not recorded as consumed')
  if i==2:
   for source in d['state']['sources']:
    if source['id'] in source_ids: raise ValueError('Duplicate source evidence ID')
    source_ids.add(source['id'])
    if source['retrieval_status']=='retrieved':
     if not source.get('content_hash') or not source.get('local_reference'):
      raise ValueError('Retrieved evidence is missing a path or content hash')
     evidence=(project_root/source['local_reference']).resolve()
     if not evidence.is_relative_to(project_root) or not evidence.is_file():
      raise ValueError('Missing or unsafe captured source path')
     if source['content_hash']!='sha256:'+sha(evidence):
      raise ValueError('Captured source hash mismatch')
  if i in (8,9):
   artifacts=d['state']['artifact_drafts'] if i==8 else d['state']['artifacts']
   if len(artifacts)!=4: raise ValueError('Expected four draft artifacts')
   for artifact in artifacts:
    target=(project_root/artifact['path']).resolve()
    if not target.is_relative_to(project_root) or not target.is_file():
     raise ValueError('Missing or unsafe draft artifact path')
    if artifact['sha256']!='sha256:'+sha(target):
     raise ValueError('Final draft artifact hash mismatch')
  previous=p
 return True
def run_status(sources):
 # The assignment requires a real official floor-plan/image: absence is a blocker.
 if not sources or not any(s.get('source_role')=='floor-plan-or-image' and s.get('retrieval_status')=='retrieved' for s in sources):
  return 'blocked'
 if any(s.get('retrieval_status','unavailable') in ('unavailable','invalid') for s in sources):
  return 'blocked'
 if any(s.get('retrieval_status') in ('unverified','stale') for s in sources):
  return 'partial'
 return 'complete'
def snap(run,n,prev,state,unresolved,status,root=ROOT):
 d={'schema_version':'event-coordination-stage-snapshot/2','snapshot_id':f'{run}-{n:02d}','run_id':run,'stage':STAGES[n-1],'sequence':n,'created_at':utc(),'status':status,'predecessor':None,'consumed_record_ids':[],'produced_record_ids':[f'stage-{n}-state'],'state':state,'unresolved':unresolved,'decisions':[]}
 if prev:
  d['predecessor']={'snapshot_id':json.loads(prev.read_text())['snapshot_id'],'path':str(prev.relative_to(root)).replace('\\','/'),'sha256':'sha256:'+sha(prev)}; d['consumed_record_ids']=[d['predecessor']['snapshot_id']]
 return d
def execute(config=None,root=ROOT,planning_data=None):
 out=root/'deliverables'; run='run-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
 if out.exists(): shutil.copytree(out,out.parent/'history'/run,dirs_exist_ok=True)
 sources=retrieve(json.loads(Path(config).read_text()) if config else registry(),out/'snapshots/evidence',root); unresolved=[x for x in sources if x['retrieval_status']!='retrieved']; status=run_status(sources); out.mkdir(exist_ok=True); (out/'snapshots').mkdir(exist_ok=True)
 # Structured planning records must be traceable to separately acquired source evidence.
 inputs=json.loads(Path(planning_data).read_text(encoding='utf-8')) if planning_data else {}
 count=planning_headcount(inputs.get('attendees',[]))
 options=evaluate_quotes(inputs.get('quotes',[]),count['people'],as_of=inputs.get('as_of','2026-08-26'))
 changes=affected_outputs(inputs.get('changed_source_roles',[]))
 actions=review_actions(unresolved)
 # A normalized row is not independently verified merely because it names an evidence ID.
 # It must resolve to a successful captured source, otherwise carry the gap forward.
 retrieved_ids={x['id'] for x in sources if x['retrieval_status']=='retrieved'}
 referenced_ids=set(count.get('evidence_ids',[]))
 for option in options: referenced_ids.update(option.get('evidence_ids',[]))
 for evidence_id in sorted(referenced_ids-retrieved_ids):
  actions.append(rec('unresolved-evidence-'+str(evidence_id),
   'Evidence ID has no successfully retrieved source: '+str(evidence_id),
   [str(evidence_id)],owner='Source owner'))
 if referenced_ids-retrieved_ids:
  status='blocked'
 approval=rec('approval-budget','Budget approval pending',owner='Category owners'); approval['status']='pending'
 states=[{'objective':'Evidence-grounded review-ready Demo Day package; exercise business clock '+BUSINESS_CLOCK,'decision_deadline':'2026-10-17T00:00:00+08:00','owners':['Operations','Programme leads','Category owners'],'approval_gates':['Category owner approval']},{'sources':sources},{'hard_constraints':[rec('hc-budget','Budget ceiling TWD 520,000',['interview-export']),rec('hc-access','Access 07:30–18:30',['interview-export']),rec('hc-programme','Programme 09:30–17:00',['interview-export']),rec('hc-demos','12 demos, 10 minutes plus 3 minute changes',['interview-export'])],'preferences':[],'assumptions':[],'unknowns':[],'conflicts':[]},{'headcount_basis':[rec('count-basis',f"Planning headcount: {count['people']}; status: {count['status']}",count['evidence_ids'])],'schedule_dependencies':[rec('schedule-demo-block','12 ten-minute demos and twelve three-minute changes require 156 minutes',['interview-export'])],'budget_baseline':[rec('budget-cap','TWD 520,000 total ceiling; allocations remain pending',['interview-export'])],'accessibility_baseline':[rec('walkthrough','Check step-free access, wheelchair seating, quiet room, AV and captions',['interview-export'])]},{'options':[rec('option-'+x['option_id'],f"Quote {','.join(x['quote_ids'])} supplied for review",x['evidence_ids']) for x in options],'rejected_early':[rec('reject-'+x['option_id'],'Failed a hard constraint',x['evidence_ids']) for x in options if x['feasibility']=='infeasible']},{'option_results':[{**rec('assessment-'+x['option_id'],'Review of quote '+','.join(x['quote_ids']),x['evidence_ids']),**x} for x in options],'unresolved_conditions':actions},{'recommendation':None,'tradeoffs':[rec('tradeoff-'+x['option_id'],'; '.join(x['tradeoffs']+x['unresolved']),x['evidence_ids']) for x in options if x['tradeoffs'] or x['unresolved']],'learner_decisions':[],'approval_requirements':[approval]},{'artifact_drafts':[],'affected_dependencies':[rec('dependent-'+str(i),name) for i,name in enumerate(changes,1)],'unresolved_items':actions},{'artifacts':[],'validation_checks':[],'publication_status':'blocked' if status=='blocked' else 'validated'}]
 paths=[]; prev=None
 for i,state in enumerate(states,1):
  p=out/'snapshots'/f'{i:02d}-{STAGES[i-1]}.json'; d=snap(run,i,prev,state,unresolved,status,root); p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8'); paths.append(p); prev=p
 with (out/'vendor-comparison.csv').open('w',newline='',encoding='utf-8') as f:
  writer=csv.DictWriter(f,fieldnames=HEADERS);writer.writeheader()
  for option in options:
   writer.writerow({key:json.dumps(value) if isinstance(value,list) else ('' if value is None else value) for key,value in option.items() if key in HEADERS})
 # Assemble draft planning outputs only from interview-supported facts and source-backed options.
 plan=[
  '# Fellowship Demo Day — REVIEW DRAFT',
  '',
  'Run ID: `'+run+'`',
  '',
  'Business clock: **'+BUSINESS_CLOCK+' (Asia/Taipei)**; source retrieval timestamps above are actual UTC.',
  '',
  'Workflow status: **'+status.upper()+'**. This is not a booking or approval.',
  '',
  '## Objective and source basis',
  'Coordinate a review-ready event plan while keeping changing attendance, quotes, venue, and programme details traceable.',
  'Original interview: interviews/project-c-event-coordination-20261125-1704.md.',
  'Retrieved source IDs: '+(', '.join(x['id'] for x in sources if x['retrieval_status']=='retrieved') or 'none'),
  '',
  '## Planning headcount and uncertainty',
  'Headcount: '+(str(count['people']) if count['people'] is not None else 'UNKNOWN')+'. Rule: confirmed plus pending attendee records; record status: '+count['status']+'.',
  'Do not treat missing or ambiguous registration, financial, venue or accessibility evidence as verified.',
  '',
  '## Interview-supported constraints and schedule',
  '- Event date discussed: 2026-10-17 (Asia/Taipei; subject to authoritative event brief).',
  '- TWD 520,000 aggregate budget ceiling; allocations, reserves and actual supplier costs are unverified.',
  '- Venue access: 07:30–18:30. Setup and checks before 09:30; programme 09:30–17:00; teardown by 18:30.',
  '- Twelve demonstrations of 10 minutes and 3-minute changeovers total 156 minutes if all twelve changeovers are counted; actual roster, start time and keynote slot must be approved.',
  '',
  '## Vendor options and comparative feasibility',
 ]
 if not options: plan.append('No authentic vendor quote rows have been supplied. **Recommendation deferred**; no side-by-side winner or cost total can be justified.')
 for x in options:
  plan.append('- '+x['option_id']+': quotes '+', '.join(x['quote_ids'])+'; cost TWD '+(str(x['cost_twd']) if x['cost_twd'] is not None else 'UNKNOWN')+'; feasibility **'+x['feasibility']+'**; approval '+x['approval_status']+'; evidence '+', '.join(x['evidence_ids'])+'.')
  if x['tradeoffs']: plan.append('  Rejected/constraint failures: '+'; '.join(x['tradeoffs']))
  if x['unresolved']: plan.append('  Unresolved conditions: '+'; '.join(x['unresolved']))
 plan += [
  '',
  '## Accessibility and safety review',
  'Confirm official venue floor plan/image and actual seating capacity. Walk through step-free access, wheelchair seating, a staffed quiet room, AV/captioning and emergency/venue restrictions. None of these are approved solely from the interview.',
  '',
  '## Decision, change impact and review requests',
  'Recommendation: DEFER until source evidence and category-owner/Operations approval are available.',
  'Changed sources: '+(', '.join(inputs.get('changed_source_roles',[])) or 'none identified')+'.',
  'Dependent outputs requiring review: '+(', '.join(changes) or 'none newly flagged')+'.',
  'Outstanding owner requests: '+('; '.join(a['summary']+' ('+str(a['owner'])+')' for a in actions) or 'none recorded')+'.',
  '',
  '## Draft-only guardrail',
  'No venue, vendor or supplier was booked, no money spent, no invitation sent, and no production calendar changed.',
 ]
 (out/'event-plan.md').write_text('\n'.join(plan)+'\n',encoding='utf-8')
 # Interview provides a tentative programme window; do not issue invitations.
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 calendar=('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Quillhaven Academy//Event Coordination//EN\r\nMETHOD:PUBLISH\r\n'
  'BEGIN:VEVENT\r\nUID:quillhaven-demo-day-programme-20261017@quillhaven.example\r\nDTSTAMP:'+stamp+'\r\n'
  'DTSTART:20261017T013000Z\r\nDTEND:20261017T090000Z\r\nSTATUS:TENTATIVE\r\n'
  'SUMMARY:Fellowship Demo Day programme - draft\r\n'
  'DESCRIPTION:Interview-supported tentative programme timing only; no venue booking, attendee invitation or human approval.\r\n'
  'END:VEVENT\r\nEND:VCALENDAR\r\n')
 (out/'event-calendar.ics').write_bytes(calendar.encode('utf-8'))
 comm=[
  '# Review communications (ALL UNSENT DRAFTS)', '',
  '## UNSENT DRAFT — request authoritative event materials',
  '**Audience:** Event owner, Operations, programme leads, Finance and category owners',
  '**Purpose:** Obtain the current event brief, attendee counts, supplier quote IDs, budget allocations, programme and official venue page/floor-plan/image.',
  '**Conditions:** Evidence is missing or unverified; retain all restrictions, quote expiries, AV/captioning and accessibility dependencies.',
  '**Approval owner:** Event owner and relevant category owner before any external action.',
  '**Message:** Please provide the authoritative source links, owners and latest versions for the planning inputs. We cannot finalize a recommendation or confirm a vendor until this information is reviewed.',
  '',
  '## UNSENT DRAFT — conditional change review',
  '**Audience:** Operations, programme leads and category owners',
  '**Purpose:** Request re-review of the dependent drafts after material source changes.',
  '**Conditions:** Changed sources: '+(', '.join(inputs.get('changed_source_roles',[])) or 'none identified')+'. Dependent outputs: '+(', '.join(changes) or 'none newly flagged')+'.',
  '**Approval owner:** Event owner and affected category owner.',
  '**Message:** Please review the affected schedule, comparisons and accessibility dependencies before approving any revised plan.',
  '',
  'No message has been transmitted. No vendor, attendee or venue has been contacted by this workflow.',
 ]
 (out/'draft-communications.md').write_text('\n'.join(comm)+'\n',encoding='utf-8')
 # Stage 08 records draft propagation only after the actual draft files exist.
 draft_files=[out/'vendor-comparison.csv',out/'event-plan.md',out/'event-calendar.ics',out/'draft-communications.md']
 stage8=json.loads(paths[7].read_text(encoding='utf-8'))
 stage8['state']['artifact_drafts']=[{'id':p.stem,'path':str(p.relative_to(root)).replace('\\','/'),
  'sha256':'sha256:'+sha(p),'validation_status':'valid'} for p in draft_files]
 paths[7].write_text(json.dumps(stage8,indent=2)+'\n',encoding='utf-8')
 # Stage 09 must hash the final stage-08 snapshot, not its pre-draft predecessor.
 stage9=json.loads(paths[8].read_text(encoding='utf-8'))
 stage9['predecessor']['sha256']='sha256:'+sha(paths[7])
 paths[8].write_text(json.dumps(stage9,indent=2)+'\n',encoding='utf-8')
 arts=[]
 for p in [out/'vendor-comparison.csv',out/'event-plan.md',out/'event-calendar.ics',out/'draft-communications.md']: arts.append({'id':p.stem,'path':str(p.relative_to(root)).replace('\\','/'),'sha256':'sha256:'+sha(p),'validation_status':'valid'})
 d=json.loads(paths[-1].read_text()); d['state']['artifacts']=arts; d['state']['validation_checks']=[rec('final-artifacts','Four draft artifacts hashed')]; paths[-1].write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
 return {'run_id':run,'status':status,'snapshots':[str(p.relative_to(root)) for p in paths],'sources':sources}
if __name__=='__main__':
 ap=argparse.ArgumentParser(); ap.add_argument('--sources'); ap.add_argument('--planning-data'); ap.add_argument('--validate',action='store_true'); a=ap.parse_args(); print(json.dumps({'valid':validate_snapshots(ROOT/'deliverables/snapshots')} if a.validate else execute(a.sources,planning_data=a.planning_data),indent=2))
