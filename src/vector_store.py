import sys
try:
    import pysqlite3
    sys.modules['sqlite3']=pysqlite3
except ImportError: pass
import chromadb
class VectorStore:
    def __init__(self,path): self.collection=chromadb.PersistentClient(path=path).get_or_create_collection('research_papers',metadata={'hnsw:space':'cosine'})
    def add(self,chunks,embeddings,doc): self.collection.add(ids=[c['id'] for c in chunks],documents=[c['text'] for c in chunks],embeddings=embeddings,metadatas=[{**c['metadata'],'title':doc['title'],'filename':doc['filename']} for c in chunks])
    def query(self,embedding,k=5,document_ids=None):
        if not document_ids: return []
        args={'query_embeddings':[embedding],'n_results':k,'where':{'document_id':{'$in':list(document_ids)}}}
        r=self.collection.query(**args); return [{'text':d,'metadata':m,'distance':x} for d,m,x in zip(r['documents'][0],r['metadatas'][0],r['distances'][0])]
    def delete(self,document_id): self.collection.delete(where={'document_id':document_id})
    def delete_all(self):
        records=self.collection.get(include=[])
        if records.get('ids'): self.collection.delete(ids=records['ids'])
