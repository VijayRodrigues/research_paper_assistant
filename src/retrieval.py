from .prompts import make_prompt
class RAG:
    def __init__(self,store,embedder,provider): self.store,self.embedder,self.provider=store,embedder,provider
    def answer(self,question,k=5,document_ids=None):
        hits=self.store.query(self.embedder.encode([question])[0],k,document_ids)
        if not hits:return 'Insufficient evidence in the selected papers.',[],{}
        context='\n\n'.join(f"[{h['metadata']['filename']} p.{h['metadata']['page']}] {h['text']}" for h in hits)
        answer,usage=self.provider.generate(make_prompt(question,context)); return answer,hits,usage
