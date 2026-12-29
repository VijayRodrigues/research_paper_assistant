import sys,types
from src.llm_providers import OllamaProvider
class Message:
 content='Generated object response'
class Chunk:
 message=Message()
def test_ollama_object_chunks_are_collected(monkeypatch):
 class Client:
  def chat(self,**kwargs): return iter([Chunk()])
 monkeypatch.setitem(sys.modules,'ollama',Client())
 assert ''.join(OllamaProvider('llama3.1:8b').stream('question'))=='Generated object response'
