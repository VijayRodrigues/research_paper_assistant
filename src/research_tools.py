from .prompts import make_prompt
from .citations import validate_citations
TASKS={
 'Summarise paper':'Summarise the objective, problem, methodology, key findings, conclusions, and stated limitations.',
 'Compare papers':'Compare objectives, methodologies, techniques, findings, limitations, similarities, and differences.',
 'Extract methodology':'Extract only author-described methodologies, models, datasets, and techniques.',
 'Extract limitations':'Extract explicitly author-stated limitations and label any inference separately.',
 'Extract key findings':'Extract the main findings and attach supporting citations.'}
class ResearchAssistant:
 def __init__(self,rag): self.rag=rag
 def run(self,task,document_ids=None,k=5):
  question=TASKS[task]; answer,hits,usage=self.rag.answer(question,k,document_ids)
  return {'answer':answer,'sources':hits,'usage':usage,'citation_validation':validate_citations(answer,hits)}
