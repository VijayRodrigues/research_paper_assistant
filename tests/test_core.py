import sys
sys.path.insert(0, r'E:\Projects\research_paper_assistant')
from src.chunking import chunk_pages
from src.evaluation import precision_at_k,recall_at_k,reciprocal_rank
def test_chunk_metadata():
    x=chunk_pages([{'page':2,'text':'one two three'}],'abc',2,0)
    assert x[0]['metadata']['document_id']=='abc' and x[0]['metadata']['page']==2
def test_metrics():
    assert precision_at_k(['a','b'],['a'],2)==0.5
    assert recall_at_k(['a','b'],['a'],2)==1
    assert reciprocal_rank(['b','a'],['a'])==0.5
