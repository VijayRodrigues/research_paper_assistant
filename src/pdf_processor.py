import hashlib,re
from pathlib import Path
from datetime import datetime,timezone
import fitz
def clean_text(t): return re.sub(r'\s+',' ',t).strip()
def extract_pdf(data,filename):
    try: doc=fitz.open(stream=data,filetype='pdf')
    except Exception as e: raise ValueError(f'Could not open PDF: {e}')
    if doc.needs_pass: raise ValueError('Password-protected PDFs are unsupported')
    pages=[{'page':i+1,'text':clean_text(p.get_text())} for i,p in enumerate(doc)]
    if not any(p['text'] for p in pages): raise ValueError('No extractable text; OCR may be required')
    m=doc.metadata or {}; h=hashlib.sha256(data).hexdigest()
    return {'document_id':h[:16],'sha256':h,'filename':filename,'title':m.get('title') or Path(filename).stem,'author':m.get('author') or '','subject':m.get('subject') or '','page_count':len(doc),'file_size':len(data),'processed_at':datetime.now(timezone.utc).isoformat(),'pages':pages}
