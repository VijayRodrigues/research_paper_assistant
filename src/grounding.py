import re
from .citations import validate_citations,source_key
STOPWORDS={'the','a','an','and','or','with','from','for','of','to','in','on','by','does','do','is','are','what','how','why','which','who','where','when','have','has','had','about','explain','compare','describe','discuss','summarize','summarise','give','detail','details','detailed','explanation','provide','provides'}
INSTRUCTION_WORDS=STOPWORDS|{'original','architecture','differences','difference'}
def requested_terms(question): return sorted({term for term in re.findall(r'\b[A-Z][A-Za-z0-9-]{2,}\b',question) if term.lower() not in INSTRUCTION_WORDS})
def assess_evidence(question,hits):
 context=' '.join(h['text'] for h in hits).lower(); requested=requested_terms(question); supported=[term for term in requested if re.search(r'\b'+re.escape(term.lower())+r'\b',context)]; missing=[term for term in requested if term not in supported]
 question_words={w.lower() for w in re.findall(r'[A-Za-z][A-Za-z-]{2,}',question) if w.lower() not in STOPWORDS}; context_words=set(re.findall(r'[a-z][a-z-]{2,}',context)); overlap=sorted(question_words & context_words); relevance=len(overlap)/len(question_words) if question_words else 0.0; relevant=bool(hits) and bool(overlap) and (relevance>=0.15 or bool(supported))
 return {'sufficient':relevant and not missing,'missing_terms':missing,'supported_terms':supported,'has_context':bool(hits),'overlap_terms':overlap,'relevance':relevance,'relevant':relevant}
def is_context_dump(answer, hits):
    if not answer or not hits: return False
    context=' '.join(h.get('text','').lower() for h in hits); words=re.findall(r'[a-z0-9]{3,}',answer.lower());
    if len(words)<20: return False
    overlap=sum(1 for w in words if w in context)/len(words)
    return overlap>=0.78
def validate_grounded_answer(answer,sources):
 citation_result=validate_citations(answer,sources); sentences=re.split(r'(?<=[.!?])\s+',answer.strip()) if answer else []; substantive=[s for s in sentences if s and not s.lower().startswith(('insufficient','the selected documents','unsupported','missing','i can only'))]; uncited=[s for s in substantive if '[' not in s or 'p.' not in s]
 return {'valid':citation_result['valid'] and not uncited,'citation_validation':citation_result,'uncited_claims':uncited}
def evidence_answer(hits,missing_terms,supported_terms):
 terms={x.lower() for x in supported_terms}; architecture={'encoder','decoder','self-attention','attention','feed-forward','feedforward','layer','masked','residual','normalization','multi-head','identical'}; noise={'abstract','university','department','author','authors','email','acknowledgement','acknowledgment','copyright','experiment','results show','we propose'}; candidates=[]
 for h in hits:
  page=int(h['metadata'].get('page',999))
  for sentence in re.split(r'(?<=[.!?])\s+',h['text']):
   sentence=sentence.strip(); lower=sentence.lower()
   if not sentence: continue
   score=sum(3 for term in architecture if re.search(r'\b'+re.escape(term)+r'\b',lower))+sum(2 for term in terms if re.search(r'\b'+re.escape(term)+r'\b',lower))+(8 if page==2 else 2 if page==1 else 0)-sum(8 for word in noise if word in lower)
   if score>0: candidates.append((score,page,sentence,f'[{source_key(h["metadata"])}]'))
 candidates.sort(key=lambda x:(-x[0],x[1])); lines=[]; seen=set()
 for _,_,sentence,citation in candidates:
  if sentence not in seen: lines.append(f'{sentence} {citation}'); seen.add(sentence)
  if len(lines)>=6: break
 if not lines:return safe_answer(hits,missing_terms,supported_terms)
 result=' '.join(lines)
 if missing_terms: result+=f" The selected documents do not contain supporting evidence about {', '.join(missing_terms)}, so that portion cannot be explained or compared. A document containing {', '.join(missing_terms)} is required for a supported answer."
 return result
def partial_answer(answer,hits,missing_terms,supported_terms,relevant=True):
 if not relevant:return 'Insufficient evidence in the selected documents to answer this question.'
 allowed=set(validate_citations(answer,hits)['allowed']); kept=[]
 for sentence in re.split(r'(?<=[.!?])\s+',answer.strip()):
  cited=re.findall(r'\[([^\]]+?)\s+p\.(\d+)\]',sentence)
  if cited and all(f'{name} p.{page}' in allowed for name,page in cited):kept.append(sentence)
 if kept:
  result=' '.join(kept)
  if missing_terms:result+=f" The selected documents do not contain supporting evidence about {', '.join(missing_terms)}, so that portion cannot be explained or compared. A document containing {', '.join(missing_terms)} is required for a supported answer."
  return result
 return evidence_answer(hits,missing_terms,supported_terms)
def safe_answer(hits,missing_terms,supported_terms=None):
 refs=', '.join(f'[{source_key(h["metadata"])}]' for h in hits[:3]); supported=(', '.join(supported_terms) if supported_terms else 'the retrieved passages'); missing=f" The selected documents do not provide evidence about: {', '.join(missing_terms)}." if missing_terms else ''
 return f'I can answer only the supported portion about {supported} from the retrieved passages ({refs}).{missing} I cannot provide the unsupported portion without a document containing that information.'



def evidence_coverage(answer,sources):
    sentences=[x.strip() for x in re.split(r'(?<=[.!?])\s+',answer or '') if x.strip()]
    substantive=[x for x in sentences if not x.lower().startswith(('insufficient','the selected documents','i cannot','missing evidence'))]
    if not substantive:return {'document_grounded_percent':0,'model_augmented_percent':100,'method':'citation and source-text overlap heuristic'}
    source_text=' '.join(h.get('text','').lower() for h in sources); supported=0
    for sentence in substantive:
        cited=bool(re.search(r'\[[^\]]+\s+p\.\d+\]',sentence)); words=[w for w in re.findall(r'[a-z]{4,}',sentence.lower()) if w not in STOPWORDS]; overlap=sum(1 for w in words if w in source_text)/len(words) if words else 0
        if cited and overlap>=0.35:supported+=1
    pct=round(100*supported/len(substantive)); return {'document_grounded_percent':pct,'model_augmented_percent':100-pct,'method':'citation and source-text overlap heuristic'}

