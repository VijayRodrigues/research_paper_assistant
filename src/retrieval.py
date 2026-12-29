from .prompts import make_prompt
from .grounding import assess_evidence,safe_answer,partial_answer,validate_grounded_answer
class RAG:
    def __init__(self,store,embedder,provider): self.store,self.embedder,self.provider=store,embedder,provider
    def retrieve(self,question,k=5,document_ids=None): return self.store.query(self.embedder.encode([question])[0],k,document_ids)
    def _prompt(self,question,hits):
        evidence=assess_evidence(question,hits); context='\n\n'.join(f"[{h['metadata']['filename']} p.{h['metadata']['page']}] {h['text']}" for h in hits)
        missing=', '.join(evidence['missing_terms']) or 'none detected'
        return make_prompt(question,context)+f"\n\nSTRICT EVIDENCE AUDIT:\nRequested terms absent from retrieved context: {missing}. Answer supported portions only. Every factual sentence must end with a citation from the context. Never use pretrained knowledge to fill gaps."
    def answer_stream(self,question,k=5,document_ids=None):
        hits=self.retrieve(question,k,document_ids)
        if not hits:return 'Insufficient evidence in the selected papers.',[],{}
        evidence=assess_evidence(question,hits)
        if not evidence['relevant']: return 'Insufficient evidence in the selected documents to answer this question.',hits,{'evidence':evidence}
        stream=self.provider.stream(self._prompt(question,hits))
        return stream,hits,{'evidence':evidence}
    def answer(self,question,k=5,document_ids=None):
        stream,hits,usage=self.answer_stream(question,k,document_ids)
        if isinstance(stream,str): return stream,hits,usage
        answer=''.join(stream); checked=validate_grounded_answer(answer,hits)
        if not checked['valid']: answer=partial_answer(answer,hits,usage.get('evidence',{}).get('missing_terms',[]),usage.get('evidence',{}).get('supported_terms',[]))
        usage['grounding_validation']=checked
        return answer,hits,usage



