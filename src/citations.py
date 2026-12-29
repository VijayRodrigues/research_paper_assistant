import re

def source_key(metadata): return f"{metadata.get('filename','')} p.{metadata.get('page')}"
def validate_citations(answer, sources):
    allowed={source_key(s['metadata']) for s in sources}; found=re.findall(r'\[([^\]]+?)\s+p\.(\d+)\]',answer or '')
    citations=[f'{name} p.{page}' for name,page in found]
    return {'valid':all(c in allowed for c in citations),'citations':citations,'invalid':[c for c in citations if c not in allowed],'allowed':sorted(allowed)}
def display_sources(sources): return [source_key(s['metadata']) for s in sources]
