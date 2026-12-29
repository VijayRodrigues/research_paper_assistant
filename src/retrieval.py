from .prompts import make_prompt
class RAG:
    def __init__(self,store,embedder,provider): self.store,self.embedder,self.provider=store,embedder,provider
    def retrieve(self,question,k=5,document_ids=None): return self.store.query(self.embedder.encode([question])[0],k,document_ids)
    def answer_stream(self,question,k=5,document_ids=None):
        hits=self.retrieve(question,k,document_ids)
        if not hits: return 'Insufficient evidence in the selected papers.',[],{}
        context='\n\n'.join(f"[{h['metadata']['filename']} p.{h['metadata']['page']}] {h['text']}" for h in hits)
        return self.provider.stream(make_prompt(question,context)),hits,{}
    def answer(self,question,k=5,document_ids=None):
        result=self.answer_stream(question,k,document_ids)
        if isinstance(result[0],str): return result
        return ''.join(result[0]),result[1],result[2]
