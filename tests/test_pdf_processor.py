import pytest
fitz=pytest.importorskip('fitz')
import pytest
from src.pdf_processor import extract_pdf

def pdf_bytes(texts):
 d=fitz.open()
 for text in texts:
  page=d.new_page(); page.insert_text((72,72),text)
 return d.tobytes()
def test_text_pdf_extraction():
 doc=extract_pdf(pdf_bytes(['normal paper text']),'text.pdf',ocr=False); assert doc['pages'][0]['text']=='normal paper text'
def test_mixed_pdf_uses_ocr_selectively(monkeypatch):
 monkeypatch.setattr('src.pdf_processor._ocr_page',lambda page:'scanned page text')
 doc=extract_pdf(pdf_bytes(['This is a sufficiently long text page for normal extraction.','']), 'mixed.pdf'); assert doc['pages'][0]['text']=='This is a sufficiently long text page for normal extraction.'; assert doc['pages'][1]['text']=='scanned page text'; assert doc['ocr_pages']==[2]
def test_missing_ocr_dependency(monkeypatch):
 monkeypatch.setattr('src.pdf_processor._ocr_page',lambda page: (_ for _ in ()).throw(RuntimeError('OCR is unavailable')))
 with pytest.raises(ValueError,match='OCR is unavailable'): extract_pdf(pdf_bytes(['']), 'scan.pdf')


