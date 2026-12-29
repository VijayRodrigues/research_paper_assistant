import sys,types
import pytest
from src.llm_providers import OllamaProvider,OpenAIProvider
class FakeOllama:
 def chat(self,**kwargs): return iter([{'message':{'content':'ok'}}])
def test_ollama_still_streams(monkeypatch):
 monkeypatch.setitem(sys.modules,'ollama',FakeOllama()); assert ''.join(OllamaProvider('m').stream('x'))=='ok'
class Completions:
 @staticmethod
 def create(**kwargs): return [types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content='ok'))])]
class Client:
 def __init__(self,**kwargs): self.chat=types.SimpleNamespace(completions=Completions)
def test_openai_stream_mock(monkeypatch):
 mod=types.ModuleType('openai'); mod.OpenAI=Client; monkeypatch.setitem(sys.modules,'openai',mod); assert ''.join(OpenAIProvider('m','secret').stream('x'))=='ok'
def test_openai_missing_key():
 with pytest.raises(ValueError): OpenAIProvider('m','')
def test_openai_auth_error(monkeypatch):
 class AuthError(Exception): pass
 class Bad:
  def __init__(self,**kwargs): self.chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=lambda **x: (_ for _ in ()).throw(AuthError('bad'))))
 mod=types.ModuleType('openai'); mod.OpenAI=Bad; monkeypatch.setitem(sys.modules,'openai',mod)
 with pytest.raises(RuntimeError,match='generation failed'): ''.join(OpenAIProvider('m','x').stream('x'))
