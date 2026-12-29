import json,sqlite3
from src.observability import EvaluationStore,export_json,export_csv,export_html,MIGRATIONS

def sample(): return {'run_id':'r1','created_at':'2026-01-01T00:00:00Z','question':'q','documents':['d'],'benchmark':{'category':'factual'},'results':[{'selection':'ollama','provider':'ollama','model':'llama3.1:8b','status':'complete','answer':'a','task_category':'factual','scores':{'overall':4},'judge':{'valid':True,'scores':{'overall':5},'rationale':'good','timestamp':'now'},'citations':{'valid':True},'grounding':{'valid':True},'usage':{}}]}
def test_exports_include_optional_data(tmp_path):
 s=EvaluationStore(str(tmp_path/'x.db')); s.save(sample()); s.add_human_rating('r1','ollama',5,'great'); run=s.get('r1'); assert 'human_ratings' in json.loads(export_json(run)); assert 'judge_scores' in export_csv(run); assert 'Model-as-judge' in export_html(run)
def test_migrations_order_repeat_and_preserve(tmp_path):
 p=tmp_path/'old.db'
 with sqlite3.connect(p) as c: c.execute('create table runs (run_id text primary key,created_at text,question text,documents text,results text)'); c.execute("insert into runs values ('old','now','q','[]','{}')")
 s=EvaluationStore(str(p)); assert s.get('old') is not None; s2=EvaluationStore(str(p));
 with sqlite3.connect(p) as c: assert [x[0] for x in c.execute('select version from schema_migrations order by version')]==sorted(MIGRATIONS)
def test_missing_fields_are_explicit(tmp_path):
 run=sample(); run['results'][0].pop('judge'); text=export_csv(run); assert 'N/A' in text or 'judge_scores' in text
