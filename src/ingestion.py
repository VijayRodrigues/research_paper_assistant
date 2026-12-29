from .pdf_processor import extract_pdf
from .chunking import chunk_pages
def ingest(data, filename, embedder, store, settings):
    doc=extract_pdf(data, filename)
    chunks=chunk_pages(doc['pages'], doc['document_id'], settings.chunk_size, settings.chunk_overlap)
    store.add(chunks, embedder.encode([c['text'] for c in chunks]), doc)
    return doc
