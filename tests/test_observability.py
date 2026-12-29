from src.observability import deterministic_scores,export_csv,export_html,EvaluationStore
def test_deterministic_scores_and_exports():
 hits=[{'text':'The answer is supported.','metadata':{'filename':'paper.pdf','page':1}}]
 scores=deterministic_scores('The answer is supported. [paper.pdf p.1]',hits,'What is the answer?')
 assert scores['citation_accuracy']==5 and scores['automated']
 run={'run_id':'x','created_at':'now','question':'q','documents':[],'retrieval':{'chunks':[]},'results':[{'selection':'ollama','provider':'ollama','model':'llama3.1:8b','status':'complete','latency_seconds':1,'answer':'ok','scores':scores}]}
 assert 'selection' in export_csv(run) and '<html>' in export_html(run)
def test_sqlite_history_persists(tmp_path):
 store=EvaluationStore(str(tmp_path/'history.db')); run={'run_id':'x','created_at':'now','question':'q','documents':[],'results':[]}; store.save(run); assert store.get('x')['question']=='q'; assert len(store.list())==1; store.delete('x'); assert store.get('x') is None
