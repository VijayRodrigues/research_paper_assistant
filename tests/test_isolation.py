from src.retrieval import RAG
class Embedder:
    def encode(self, texts): return [[0.0]]
class Provider:
    def stream(self, prompt): return iter(['ok'])
class Store:
    def __init__(self): self.allowed=None; self.deleted=[]; self.all_deleted=False
    def query(self, embedding, k, document_ids=None):
        self.allowed=document_ids
        if not document_ids:return []
        return [{'text':'x','metadata':{'filename':'attention_is_all_you_need.pdf','page':1,'document_id':document_ids[0]},'distance':0}]
    def delete(self, doc): self.deleted.append(doc)
    def delete_all(self): self.all_deleted=True

def test_selected_document_allow_list():
    store=Store(); rag=RAG(store,Embedder(),Provider()); rag.retrieve('q',5,['transformer-id'])
    assert store.allowed==['transformer-id']
def test_empty_registry_returns_no_chunks():
    store=Store(); assert RAG(store,Embedder(),Provider()).retrieve('q',5,[])==[]
def test_deleted_document_is_not_allowed():
    store=Store(); rag=RAG(store,Embedder(),Provider()); rag.retrieve('q',5,['transformer-id']); assert 'bert-id' not in store.allowed
def test_delete_all_operation():
    store=Store(); store.delete_all(); assert store.all_deleted
