from datetime import date
from src.observability import filter_runs,dashboard_rows
def run(item,model='ollama',status='complete',category='factual'):
 return {'created_at':item,'results':[{'selection':model,'status':status,'task_category':category,'scores':{'overall':4},'latency_seconds':1,'citations':{'valid':True},'grounding':{'valid':True}}]}
def test_filters_combined():
 runs=[run('2026-01-01',category='factual'),run('2026-02-01',model='openai',category='summary')]
 assert len(filter_runs(runs,date(2026,1,1),date(2026,1,31),'ollama','complete','factual'))==1
def test_dashboard_rows_missing_cost():
 assert dashboard_rows([run('2026-01-01')])[0]['cost'] is None
