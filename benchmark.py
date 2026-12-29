import time
from src.pdf_processor import extract_pdf

def benchmark_pdf(data, filename='benchmark.pdf'):
 start=time.perf_counter(); doc=extract_pdf(data,filename,ocr=False); elapsed=time.perf_counter()-start
 return {'seconds':elapsed,'pages':doc['page_count'],'pages_per_second':doc['page_count']/elapsed if elapsed else 0}
