from src.llm_providers import OllamaProvider,OpenAIProvider
from src.citations import validate_citations
import sys,types
class FakeOllama:
    def chat(self,**kwargs):
        assert kwargs['stream'] is True and kwargs['keep_alive']=='10m'
        return iter([{'message':{'content':'Hello '}},{'message':{'content':'world'}}])
class FakeOpenAI:
    def __init__(self,**kwargs): self.chat=types.SimpleNamespace(completions=Completions)
    def completions(self): pass
class Completions:
    @staticmethod
    def create(**kwargs):
        return [type('C',(),{'choices':[type('X',(),{'delta':type('D',(),{'content':x})()})()]})() for x in ['A','B']]
def test_ollama_stream(monkeypatch):
    monkeypatch.setitem(sys.modules,'ollama',FakeOllama())
    assert ''.join(OllamaProvider('llama3.1:8b').stream('x'))=='Hello world'
def test_openai_stream(monkeypatch):
    fake=types.ModuleType('openai'); fake.OpenAI=FakeOpenAI; monkeypatch.setitem(sys.modules,'openai',fake)
    FakeOpenAI.chat=types.SimpleNamespace(completions=Completions)
    assert ''.join(OpenAIProvider('m','k').stream('x'))=='AB'
def test_invalid_citation():
    source=[{'metadata':{'filename':'paper.pdf','page':2}}]
    assert validate_citations('[paper.pdf p.2] ok',source)['valid']
    assert not validate_citations('[other.pdf p.9] bad',source)['valid']
