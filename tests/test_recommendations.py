from src.observability import recommendations
def test_recommendations_need_comparable_data():
 assert recommendations([{'results':[{'selection':'a','status':'complete','scores':{'overall':5}}]}])['uncategorized']['sufficient'] is False
def test_recommendations_choose_quality_and_speed():
 def item(model,score,lat):return {'selection':model,'status':'complete','task_category':'factual','scores':{'overall':score},'latency_seconds':lat,'citations':{'valid':True},'grounding':{'valid':True}}
 runs=[{'results':[item('a',5,2)]},{'results':[item('a',4,3)]},{'results':[item('b',3,1)]},{'results':[item('b',3,1)]}]
 r=recommendations(runs)['factual']; assert r['best_quality']=='a' and r['fastest']=='b'
