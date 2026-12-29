import csv,json,sqlite3,time,uuid,html
from datetime import datetime,timezone
from io import StringIO
from pathlib import Path
from .citations import validate_citations
from .grounding import assess_evidence,validate_grounded_answer
from .llm_providers import OllamaProvider,OpenAIProvider,resolve_selection
from .prompts import make_prompt
class EvaluationStore:
 def __init__(self,path='data/evaluation_history.db'):
  self.path=path; Path(path).parent.mkdir(parents=True,exist_ok=True); self._init()
 def _init(self):
  with sqlite3.connect(self.path) as c:
   c.execute('create table if not exists schema_version (version integer not null)')
   if c.execute('select count(*) from schema_version').fetchone()[0]==0:c.execute('insert into schema_version values (1)')
   c.execute('create table if not exists runs (run_id text primary key,created_at text,question text,documents text,results text)')
   c.execute('create table if not exists human_ratings (run_id text,selection text,rating integer,comment text,updated_at text,primary key(run_id,selection))')
 def save(self,run):
  with sqlite3.connect(self.path) as c:c.execute('insert or replace into runs values (?,?,?,?,?)',(run['run_id'],run['created_at'],run['question'],json.dumps(run['documents']),json.dumps(run)))
 def list(self):
  with sqlite3.connect(self.path) as c:return [json.loads(x[0]) for x in c.execute('select results from runs order by created_at desc')]
 def get(self,run_id):
  with sqlite3.connect(self.path) as c:
   x=c.execute('select results from runs where run_id=?',(run_id,)).fetchone(); return json.loads(x[0]) if x else None
 def delete(self,run_id):
  with sqlite3.connect(self.path) as c:c.execute('delete from runs where run_id=?',(run_id,)); c.execute('delete from human_ratings where run_id=?',(run_id,))
 def clear(self):
  with sqlite3.connect(self.path) as c:c.execute('delete from runs'); c.execute('delete from human_ratings')
 def add_human_rating(self,run_id,selection,rating,comment):
  with sqlite3.connect(self.path) as c:c.execute('insert or replace into human_ratings values (?,?,?,?,?)',(run_id,selection,int(rating),comment,datetime.now(timezone.utc).isoformat()))
def deterministic_scores(answer,hits,question):
 citation=validate_citations(answer,hits); grounding=validate_grounded_answer(answer,hits); evidence=assess_evidence(question,hits); insufficient=answer.lower().startswith('insufficient evidence') or 'do not contain supporting evidence' in answer.lower(); return {'faithfulness':5 if grounding['valid'] else 2,'relevance':5 if evidence['relevant'] and answer.strip() else 1,'completeness':3 if evidence['missing_terms'] else 5,'citation_accuracy':5 if citation['valid'] else 1,'evidence_sufficiency':5 if (not evidence['missing_terms'] or insufficient) else 2,'overall':0,'automated':True}
def compare_models(question,hits,selections,api_key,ollama_model='llama3.1:8b',evaluator_enabled=False,judge=None):
 context='\n\n'.join(f"[{h['metadata']['filename']} p.{h['metadata']['page']}] {h['text']}" for h in hits); results=[]
 for selection in selections:
  started=time.perf_counter(); item={'selection':selection,'status':'error','answer':'','error':None,'latency_seconds':None,'usage':{},'model':None}
  try:
   provider,model=resolve_selection(selection,'Compare papers'); item['provider']=provider; item['model']=model or ollama_model; p=OllamaProvider(ollama_model) if provider=='ollama' else OpenAIProvider(model,api_key); answer,usage=p.generate(make_prompt(question,context)); item.update({'answer':answer,'usage':usage,'status':'complete','citations':validate_citations(answer,hits),'grounding':validate_grounded_answer(answer,hits),'scores':deterministic_scores(answer,hits,question)})
   vals=[v for k,v in item['scores'].items() if k not in {'overall','automated'}]; item['scores']['overall']=round(sum(vals)/len(vals),2)
   if evaluator_enabled and judge: item['judge']=judge_answer(question,context,answer,judge)
  except Exception as exc:item['error']=str(exc)
  item['latency_seconds']=round(time.perf_counter()-started,4); results.append(item)
 return results
def make_run(question,documents,hits,results): return {'run_id':uuid.uuid4().hex,'created_at':datetime.now(timezone.utc).isoformat(),'question':question,'documents':documents,'retrieval':{'count':len(hits),'chunks':[{'text':h['text'],'metadata':h['metadata'],'distance':h.get('distance')} for h in hits]},'results':results}
def export_json(run): return json.dumps(run,indent=2)
def export_csv(run):
 out=StringIO(); fields=['selection','provider','model','status','latency_seconds','answer','error','overall','faithfulness','relevance','completeness','citation_accuracy','evidence_sufficiency']; w=csv.DictWriter(out,fieldnames=fields); w.writeheader()
 for r in run['results']:
  row={k:v for k,v in r.items() if k not in {'scores','citations','grounding','usage','automated'}}; row.update({k:v for k,v in r.get('scores',{}).items() if k!='automated'}); w.writerow(row)
 return out.getvalue()
def export_html(run):
 rows=''.join(f"<h2>{html.escape(r['selection'])}</h2><p>Status: {r['status']} | Latency: {r['latency_seconds']}s</p><pre>{html.escape(r.get('answer',''))}</pre><p>Scores: {html.escape(json.dumps(r.get('scores',{})))}</p>" for r in run['results']); return f'<html><body><h1>RAG Evaluation Report</h1><p>{html.escape(run["created_at"])} — {html.escape(run["question"])}</p>{rows}</body></html>'
def judge_answer(question,context,answer,evaluator):
 try:
  data=json.loads(evaluator('Use only supplied question, evidence and answer. Return JSON integer 0-5 scores: faithfulness,relevance,completeness,citation_accuracy,evidence_sufficiency,overall and rationale.')); fields=['faithfulness','relevance','completeness','citation_accuracy','evidence_sufficiency','overall'];
  if any(not isinstance(data.get(f),int) or not 0<=data[f]<=5 for f in fields):raise ValueError('invalid judge schema')
  return {'valid':True,'scores':{f:data[f] for f in fields},'rationale':str(data.get('rationale','')),'timestamp':datetime.now(timezone.utc).isoformat()}
 except Exception as exc:return {'valid':False,'error':str(exc),'timestamp':datetime.now(timezone.utc).isoformat()}
def aggregate_runs(runs):
 result={}
 for run in runs:
  for item in run.get('results',[]):
   if item.get('status')!='complete':continue
   x=result.setdefault(item['selection'],{'executions':0,'quality':[],'latency':[],'citation_success':[],'grounding_success':[]}); x['executions']+=1; x['quality'].append(item.get('scores',{}).get('overall')); x['latency'].append(item.get('latency_seconds')); x['citation_success'].append(int(item.get('citations',{}).get('valid',False))); x['grounding_success'].append(int(item.get('grounding',{}).get('valid',False)))
 for x in result.values():
  for k in ('quality','latency','citation_success','grounding_success'):x[k]=round(sum(v for v in x[k] if v is not None)/len([v for v in x[k] if v is not None]),3) if any(v is not None for v in x[k]) else None
 return result


def filter_runs(runs,start=None,end=None,model='All',status='All',category='All'):
 out=[]
 for run in runs:
  date=run.get('created_at','')[:10]; results=run.get('results',[])
  if (start and date<str(start)) or (end and date>str(end)): continue
  if model!='All' and not any(x.get('selection')==model for x in results): continue
  if status!='All' and not any(x.get('status')==status for x in results): continue
  if category!='All' and not any(x.get('task_category')==category for x in results): continue
  out.append(run)
 return out
def dashboard_rows(runs):
 rows=[]
 for run in runs:
  for item in run.get('results',[]):
   if item.get('status')=='complete': rows.append({'date':run.get('created_at','')[:10],'model':item.get('selection'),'category':item.get('task_category','uncategorized'),'quality':item.get('scores',{}).get('overall'),'latency':item.get('latency_seconds'),'cost':item.get('estimated_cost'),'citation':int(item.get('citations',{}).get('valid',False)),'grounding':int(item.get('grounding',{}).get('valid',False))})
 return rows

def recommendations(runs,min_samples=2):
 grouped={}
 for run in runs:
  for item in run.get('results',[]):
   if item.get('status')!='complete':continue
   cat=item.get('task_category','uncategorized'); grouped.setdefault(cat,{}).setdefault(item['selection'],[]).append(item)
 out={}
 for cat,models in grouped.items():
  comparable={m:xs for m,xs in models.items() if len(xs)>=min_samples}
  if len(comparable)<2: out[cat]={'sufficient':False,'reason':f'Need at least {min_samples} results for at least two models.'}; continue
  def avg(xs,key):
   vals=[key(x) for x in xs]; vals=[v for v in vals if v is not None]; return sum(vals)/len(vals) if vals else None
  quality={m:avg(xs,lambda x:x.get('scores',{}).get('overall')) for m,xs in comparable.items()}; grounded={m:avg(xs,lambda x:5 if x.get('grounding',{}).get('valid') else 0) for m,xs in comparable.items()}; citation={m:avg(xs,lambda x:5 if x.get('citations',{}).get('valid') else 0) for m,xs in comparable.items()}; latency={m:avg(xs,lambda x:x.get('latency_seconds')) for m,xs in comparable.items()}
  out[cat]={'sufficient':True,'sample_sizes':{m:len(xs) for m,xs in comparable.items()},'best_quality':max(quality,key=lambda m:quality[m] or -1),'best_groundedness':max(grounded,key=lambda m:grounded[m] or -1),'best_citation_accuracy':max(citation,key=lambda m:citation[m] or -1),'fastest':min((m for m,v in latency.items() if v is not None),key=lambda m:latency[m],default=None),'metrics':{'quality':quality,'groundedness':grounded,'citation_accuracy':citation,'latency':latency}}
 return out

# Versioned migration registry and expanded persisted-report support.
MIGRATIONS={
 1:('runs',"create table if not exists runs (run_id text primary key,created_at text,question text,documents text,results text)"),
 2:('human_ratings',"create table if not exists human_ratings (run_id text,selection text,rating integer,comment text,updated_at text,primary key(run_id,selection))"),
 3:('report_metadata',"create table if not exists report_metadata (report_id text primary key,run_id text,format text,created_at text,filename text)")}
class MigratedEvaluationStore(EvaluationStore):
 def _init(self):
  with sqlite3.connect(self.path) as c:
   c.execute('create table if not exists schema_migrations (version integer primary key,applied_at text not null)')
   for version in sorted(MIGRATIONS):
    if c.execute('select 1 from schema_migrations where version=?',(version,)).fetchone(): continue
    c.execute(MIGRATIONS[version][1]); c.execute('insert into schema_migrations values (?,?)',(version,datetime.now(timezone.utc).isoformat()))
 def _ratings(self,run_id):
  with sqlite3.connect(self.path) as c:
   rows=c.execute('select selection,rating,comment,updated_at from human_ratings where run_id=?',(run_id,)).fetchall()
  return [{'selection':a,'rating':b,'comment':d,'updated_at':e} for a,b,d,e in rows]
 def get(self,run_id):
  run=super().get(run_id)
  if run is not None: run['human_ratings']=self._ratings(run_id)
  return run
 def list(self): return [self.get(r['run_id']) for r in super().list()]
EvaluationStore=MigratedEvaluationStore

def export_json(run): return json.dumps(run,indent=2,sort_keys=True)
def _report_rows(run):
 ratings={x['selection']:x for x in run.get('human_ratings',[])}; rows=[]
 for r in run.get('results',[]):
  rows.append({'run_id':run.get('run_id'),'created_at':run.get('created_at'),'question':run.get('question'),'task_category':r.get('task_category',run.get('benchmark',{}).get('category')),'selection':r.get('selection'),'provider':r.get('provider'),'model':r.get('model'),'status':r.get('status'),'answer':r.get('answer'),'latency_seconds':r.get('latency_seconds'),'usage':r.get('usage',{}),'error':r.get('error'),'deterministic_scores':r.get('scores',{}),'judge_scores':r.get('judge',{}),'citation_validation':r.get('citations',{}),'grounding_validation':r.get('grounding',{}),'human_rating':ratings.get(r.get('selection'),{})})
 return rows
def export_csv(run):
 fields=['run_id','created_at','question','task_category','selection','provider','model','status','answer','latency_seconds','usage','error','deterministic_scores','judge_scores','citation_validation','grounding_validation','human_rating']; out=StringIO(); w=csv.DictWriter(out,fieldnames=fields); w.writeheader()
 for row in _report_rows(run): w.writerow({k:(json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else ('N/A' if v is None else v)) for k,v in row.items()})
 return out.getvalue()
def export_html(run):
 rows=_report_rows(run); results=''.join(f"<article><h2>{html.escape(str(r['selection']))} — {html.escape(str(r['status']))}</h2><p><b>Provider/model:</b> {html.escape(str(r['provider']))} / {html.escape(str(r['model']))}<br><b>Task category:</b> {html.escape(str(r['task_category'] or 'N/A'))}<br><b>Latency:</b> {html.escape(str(r['latency_seconds'] or 'N/A'))}</p><h3>Answer</h3><pre>{html.escape(str(r['answer'] or r['error'] or 'N/A'))}</pre><h3>Deterministic evaluation</h3><pre>{html.escape(json.dumps(r['deterministic_scores'],indent=2))}</pre><h3>Model-as-judge</h3><pre>{html.escape(json.dumps(r['judge_scores'],indent=2))}</pre><h3>Human feedback</h3><pre>{html.escape(json.dumps(r['human_rating'],indent=2))}</pre><h3>Validation and usage</h3><pre>{html.escape(json.dumps({'citation':r['citation_validation'],'grounding':r['grounding_validation'],'usage':r['usage'],'error':r['error']},indent=2))}</pre></article>" for r in rows)
 return f"<html><body><h1>RAG Evaluation Report</h1><p>Run: {html.escape(str(run.get('run_id')))}<br>Created: {html.escape(str(run.get('created_at')))}<br>Question: {html.escape(str(run.get('question')))}</p><h2>Evaluation results</h2>{results}<h2>Methodology</h2><p>Deterministic checks use citation and grounding validation against retrieved evidence. Model-as-judge scores are automated judgments and not ground truth. Human feedback is manually entered.</p><h2>Limitations</h2><p>Unavailable metrics are represented as N/A. No live provider call is made during report generation.</p></body></html>"
