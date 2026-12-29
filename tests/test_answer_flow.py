import sys
sys.path.insert(0, r'E:\Projects\research_paper_assistant')
from src.retrieval import RAG
class Embedder:
 def encode(self,x): return [[0.0]]
class Store:
 def query(self,*args,**kwargs): return [{'text':'Transformer evidence text','metadata':{'filename':'paper.pdf','page':1},'distance':0.1}]
class Provider:
 def stream(self,prompt): return iter(['Generated ','answer'])
def test_answer_stream_produces_generated_text():
 stream,hits,_=RAG(Store(),Embedder(),Provider()).answer_stream('What does Transformer do?',1,['doc'])
 assert ''.join(stream)=='Generated answer' and len(hits)==1
def test_provider_failure_propagates():
 class Bad(Provider):
  def stream(self,prompt): raise RuntimeError('provider failed')
 import pytest
 with pytest.raises(RuntimeError): list(RAG(Store(),Embedder(),Bad()).answer_stream('What does Transformer do?',1,['doc'])[0])


