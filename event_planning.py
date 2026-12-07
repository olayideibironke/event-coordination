"""Configurable evidence-first Challenge C workflow."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request,urlopen
import argparse,csv,hashlib,json,shutil
from planning_analysis import planning_headcount, evaluate_quotes, affected_outputs, review_actions
ROOT=Path(__file__).resolve().parent
STAGES=['scope-and-approval-gates','source-capture','constraint-model','planning-baseline','option-generation','feasibility-testing','decision-and-approval','draft-propagation','publication-validation']
HEADERS=['option_id','quote_ids','planning_people','cost_twd','currency','feasibility','availability_status','evidence_ids','tradeoffs','unresolved','approval_status']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def utc(): return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def rec(i,s,ev=(),owner=None): return {'id':i,'summary':s,'evidence_ids':list(ev),'owner':owner,'rationale':None}
def registry():
 roles=[('event-brief','Event brief','Event owner'),('attendee-signals','Attendee and registration records','Programme leads'),('vendor-record','Vendor quotes','Category owners'),('budget','Budget allocations','Finance'),('calendar','Programme and calendar','Programme leads'),('venue-page','Venue coordination','Operations'),('floor-plan-or-image','Official venue floor plan or image','Operations'),('other','Accessibility and AV evidence','Operations')]
 return [{**rec('src-'+a,b+' source definition is missing',owner=c),'source_role':a,'locator':'missing-source-definition','retrieved_at':utc(),'retrieval_status':'unavailable','content_type':'unknown','version_metadata':None,'content_hash':None,'local_reference':None,'observations':[]} for a,b,c in roles]
def retrieve(items,evidence,root=ROOT):
 evidence.mkdir(parents=True,exist_ok=True); out=[]
 for s in items:
  url=s.get('url')
  if not url: out.append({**s,'retrieval_status':'unavailable','retrieved_at':utc(),'content_type':'unknown','content_hash':None,'local_reference':None,'observations':[]}); continue
  try:
   with urlopen(Request(url,headers={'User-Agent':'event-planning-coordination-brief/1.0'}),timeout=20) as r: data=r.read(); ct=r.headers.get_content_type()
   p=evidence/(s['id']+'-'+hashlib.sha256(data).hexdigest()[:12]); p.write_bytes(data)
   out.append({**s,'retrieval_status':'retrieved','retrieved_at':utc(),'content_type':ct,'content_hash':'sha256:'+sha(p),'local_reference':str(p.relative_to(root)).replace('\\','/'),'observations':[]})
  except Exception as e: out.append({**s,'retrieval_status':'unavailable','retrieved_at':utc(),'content_type':'unknown','content_hash':None,'local_reference':None,'observations':[{'id':s['id']+'-error','summary':str(e),'locator':{'kind':'other','value':'retrieval'}}]})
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
 try:
  from jsonschema import Draft202012Validator
 except ImportError as e:
  raise RuntimeError('jsonschema is required. Install requirements.txt in the Challenge C .venv.') from e
 schema=json.loads((ROOT/'snapshot.schema.json').read_text(encoding='utf-8')); validator=Draft202012Validator(schema)
 paths=sorted(Path(directory).glob('*.json')); assert len(paths)==9; ids=set(); previous=None
 for i,p in enumerate(paths,1):
  d=json.loads(p.read_text()); errors=sorted(validator.iter_errors(d),key=lambda e:list(e.path)); assert not errors, '; '.join(f"{list(e.path)}: {e.message}" for e in errors); assert d['sequence']==i and d['stage']==STAGES[i-1]; assert d['snapshot_id'] not in ids; ids.add(d['snapshot_id'])
  for k in ('schema_version','snapshot_id','run_id','stage','sequence','created_at','status','predecessor','consumed_record_ids','produced_record_ids','state','unresolved','decisions'): assert k in d
  if previous:
   assert d['predecessor']['path']==str(previous.relative_to(ROOT)).replace('\\','/'); assert d['predecessor']['sha256']=='sha256:'+sha(previous)
  previous=p
 return True
def run_status(sources): return 'blocked' if any(x.get('retrieval_status','unavailable') in ('unavailable','invalid') for x in sources) else ('partial' if any(x.get('retrieval_status') in ('unverified','stale') for x in sources) else 'complete')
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
 options=evaluate_quotes(inputs.get('quotes',[]),count['people'],as_of=inputs.get('as_of'))
 changes=affected_outputs(inputs.get('changed_source_roles',[]))
 actions=review_actions(unresolved)
 approval=rec('approval-budget','Budget approval pending',owner='Category owners'); approval['status']='pending'
 states=[{'objective':'Evidence-grounded review-ready Demo Day package','decision_deadline':'2026-10-17T00:00:00Z','owners':['Operations','Programme leads','Category owners'],'approval_gates':['Category owner approval']},{'sources':sources},{'hard_constraints':[rec('hc-budget','Budget ceiling TWD 520,000',['interview-export']),rec('hc-access','Access 07:30–18:30',['interview-export']),rec('hc-programme','Programme 09:30–17:00',['interview-export']),rec('hc-demos','12 demos, 10 minutes plus 3 minute changes',['interview-export'])],'preferences':[],'assumptions':[],'unknowns':[],'conflicts':[]},{'headcount_basis':[rec('count-basis',f"Planning headcount: {count['people']}; status: {count['status']}",count['evidence_ids'])],'schedule_dependencies':[rec('schedule-demo-block','12 ten-minute demos and twelve three-minute changes require 156 minutes',['interview-export'])],'budget_baseline':[rec('budget-cap','TWD 520,000 total ceiling; allocations remain pending',['interview-export'])],'accessibility_baseline':[rec('walkthrough','Check step-free access, wheelchair seating, quiet room, AV and captions',['interview-export'])]},{'options':[rec('option-'+x['option_id'],f"Quote {','.join(x['quote_ids'])} supplied for review",x['evidence_ids']) for x in options],'rejected_early':[rec('reject-'+x['option_id'],'Failed a hard constraint',x['evidence_ids']) for x in options if x['feasibility']=='infeasible']},{'option_results':options,'unresolved_conditions':actions},{'recommendation':None,'tradeoffs':[rec('tradeoff-'+x['option_id'],'; '.join(x['tradeoffs']+x['unresolved']),x['evidence_ids']) for x in options if x['tradeoffs'] or x['unresolved']],'learner_decisions':[],'approval_requirements':[approval]},{'artifact_drafts':[],'affected_dependencies':[rec('dependent-'+str(i),name) for i,name in enumerate(changes,1)],'unresolved_items':actions},{'artifacts':[],'validation_checks':[],'publication_status':'blocked'}]
 paths=[]; prev=None
 for i,state in enumerate(states,1):
  p=out/'snapshots'/f'{i:02d}-{STAGES[i-1]}.json'; d=snap(run,i,prev,state,unresolved,status,root); p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8'); paths.append(p); prev=p
 with (out/'vendor-comparison.csv').open('w',newline='',encoding='utf-8') as f:
  writer=csv.DictWriter(f,fieldnames=HEADERS);writer.writeheader()
  for option in options:
   writer.writerow({key:json.dumps(value) if isinstance(value,list) else value for key,value in option.items() if key in HEADERS})
 (out/'event-plan.md').write_text(f'# Fellowship Demo Day event plan\n\nRun ID: `{run}`\n\nStatus: **{status.upper()}**\n\nNo official venue floor plan or image source was disclosed. The interview supports 2026-10-17, TWD 520,000, access 07:30–18:30, programme 09:30–17:00, and twelve 10-minute demos with three-minute changeovers. Source-dependent planning remains unresolved.\n\nThis is a draft. No booking, payment, invitation, calendar write, vendor commitment, or approval occurred.\n',encoding='utf-8')
 (out/'event-calendar.ics').write_text('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Quillhaven Academy//Event Coordination//EN\r\nMETHOD:PUBLISH\r\nEND:VCALENDAR\r\n',encoding='utf-8')
 (out/'draft-communications.md').write_text('# Draft communications\n\n## UNSENT DRAFT\n\n**Audience:** Event owner, Operations, Programme leads, category owners\n\n**Purpose:** Request authoritative source definitions and evidence.\n\n**Conditions:** Missing event brief, attendee records, quotes, budget, calendar, venue, official floor plan/image, accessibility and AV evidence.\n\n**Approval owner:** Event owner and relevant category owner.\n\nNo message was sent.\n',encoding='utf-8')
 arts=[]
 for p in [out/'vendor-comparison.csv',out/'event-plan.md',out/'event-calendar.ics',out/'draft-communications.md']: arts.append({'id':p.stem,'path':str(p.relative_to(root)).replace('\\','/'),'sha256':'sha256:'+sha(p),'validation_status':'valid'})
 d=json.loads(paths[-1].read_text()); d['state']['artifacts']=arts; d['state']['validation_checks']=[rec('final-artifacts','Four draft artifacts hashed')]; paths[-1].write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
 return {'run_id':run,'status':status,'snapshots':[str(p.relative_to(root)) for p in paths],'sources':sources}
if __name__=='__main__':
 ap=argparse.ArgumentParser(); ap.add_argument('--sources'); ap.add_argument('--planning-data'); ap.add_argument('--validate',action='store_true'); a=ap.parse_args(); print(json.dumps({'valid':validate_snapshots(ROOT/'deliverables/snapshots')} if a.validate else execute(a.sources,planning_data=a.planning_data),indent=2))
