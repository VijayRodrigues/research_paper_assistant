import json
from src.observability import judge_answer,aggregate_runs

def test_model_judge_valid_and_invalid():
 def good(prompt): return json.dumps({'faithfulness':5,'relevance':4,'completeness':3,'citation_accuracy':5,'evidence_sufficiency':4,'overall':4,'rationale':'ok'})
 assert judge_answer('q','e','a',good)['valid']
 assert not judge_answer('q','e','a',lambda p:'bad')['valid']
def test_aggregate_runs():
 run={'results':[{'selection':'ollama','status':'complete','scores':{'overall':4},'latency_seconds':1,'citations':{'valid':True},'grounding':{'valid':True}}]}
 assert aggregate_runs([run])['ollama']['quality']==4
