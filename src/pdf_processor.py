import hashlib,re
from pathlib import Path
from datetime import datetime,timezone
import fitz
def clean_text(t): return re.sub(r'\s+',' ',t).strip()
def _ocr_page(page):
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc: raise RuntimeError('OCR is unavailable. Install pytesseract, Pillow, and the Tesseract OCR application.') from exc
    pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
    image=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
    return clean_text(pytesseract.image_to_string(image))
def extract_pdf(data,filename,ocr=True,ocr_min_chars=20):
    try: doc=fitz.open(stream=data,filetype='pdf')
    except Exception as e: raise ValueError(f'Could not open PDF: {e}')
    if doc.needs_pass: raise ValueError('Password-protected PDFs are unsupported')
    pages=[]; ocr_pages=[]
    for i,page in enumerate(doc):
        text=clean_text(page.get_text())
        if ocr and len(text)<ocr_min_chars:
            try: ocr_text=_ocr_page(page)
            except RuntimeError as exc:
                if not text: raise ValueError(str(exc))
                ocr_text=''
            if len(ocr_text)>len(text): text=ocr_text; ocr_pages.append(i+1)
        pages.append({'page':i+1,'text':text})
    if not any(p['text'] for p in pages): raise ValueError('No extractable text; OCR was unavailable or produced no text')
    m=doc.metadata or {}; h=hashlib.sha256(data).hexdigest()
    return {'document_id':h[:16],'sha256':h,'filename':filename,'title':m.get('title') or Path(filename).stem,'author':m.get('author') or '','subject':m.get('subject') or '','page_count':len(doc),'file_size':len(data),'processed_at':datetime.now(timezone.utc).isoformat(),'ocr_pages':ocr_pages,'pages':pages}
