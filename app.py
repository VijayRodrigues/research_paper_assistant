import hashlib
import streamlit as st
from config import settings
from src.embeddings import Embedder
from src.vector_store import VectorStore
from src.ingestion import ingest
from src.llm_providers import OllamaProvider,OpenAIProvider
from src.retrieval import RAG
from src.research_tools import ResearchAssistant
from src.grounding import validate_grounded_answer,partial_answer,assess_evidence
st.set_page_config(page_title='Research Paper Assistant',layout='wide'); st.title('Research Paper Assistant')
@st.cache_resource
def resources_streaming_v2(provider):
 e=Embedder(settings.embedding_model); s=VectorStore(settings.chroma_path); p=OllamaProvider(settings.ollama_model) if provider=='ollama' else OpenAIProvider(settings.openai_model,settings.openai_api_key); return e,s,RAG(s,e,p)
if 'documents' not in st.session_state: st.session_state.documents={}
if 'messages' not in st.session_state: st.session_state.messages=[]
if 'processing' not in st.session_state: st.session_state.processing=False
if 'upload_epoch' not in st.session_state: st.session_state.upload_epoch=0
if 'seen_uploads' not in st.session_state: st.session_state.seen_uploads=set()
with st.sidebar:
 provider=st.selectbox('Generation provider',['ollama','openai']); files=st.file_uploader('Upload PDFs',type='pdf',accept_multiple_files=True,key=f'pdf_uploader_{st.session_state.upload_epoch}')
 if files:
  try:
   e,s,_=resources_streaming_v2(provider)
   for f in files:
    data=f.getvalue(); h=hashlib.sha256(data).hexdigest()
    if h in st.session_state.seen_uploads or h in [d['sha256'] for d in st.session_state.documents.values()]: continue
    d=ingest(data,f.name,e,s,settings); st.session_state.documents[d['document_id']]=d; st.session_state.seen_uploads.add(h); st.success(f'Indexed {f.name}')
  except Exception as ex: st.error(str(ex))
 st.subheader(f"Documents ({len(st.session_state.documents)})")
 delete_all_clicked=st.button('Delete all documents',key='delete_all_documents',disabled=not bool(st.session_state.documents))
 if not st.session_state.documents: st.info('No registered documents. Upload a PDF to begin.')
 if delete_all_clicked:
  try:
   _,store,_=resources_streaming_v2(provider); store.delete_all(); st.session_state.documents.clear(); st.session_state.seen_uploads.clear(); st.session_state.upload_epoch+=1; st.success('All documents deleted'); st.rerun()
  except Exception as ex: st.error(f'Delete all failed: {ex}')
 for doc_id,d in list(st.session_state.documents.items()):
  st.write(f"{d['title']} — {d['filename']}"); st.caption(f"{len(d['pages'])} pages | SHA-256 {d['sha256'][:12]}…")
  if st.button('Delete',key=f'del-{doc_id}'):
   try:
    _,store,_=resources_streaming_v2(provider); store.delete(doc_id); del st.session_state.documents[doc_id]; st.session_state.upload_epoch+=1; st.success('Deleted'); st.rerun()
   except Exception as ex: st.error(f'Deletion failed: {ex}')
 ids=st.multiselect('Selected papers',list(st.session_state.documents),format_func=lambda x:st.session_state.documents[x]['title']); k=st.slider('Top-K',1,10,settings.top_k)
 st.divider(); task=st.selectbox('Research tool',['Ask question','Summarise paper','Compare papers','Extract methodology','Extract limitations','Extract key findings'])
for role,msg in st.session_state.messages: st.chat_message(role).write(msg)
q=st.chat_input('Ask a question about the selected papers',disabled=st.session_state.processing) if task=='Ask question' else None
if q and not st.session_state.processing:
 st.session_state.processing=True; st.session_state.messages.append(('user',q)); st.chat_message('user').write(q); st.button('Submit (processing...)',disabled=True,key='processing_submit')
 try:
  with st.status('Processing question...',expanded=True) as status:
   status.write('Searching relevant document chunks...'); _,_,rag=resources_streaming_v2(provider); stream,hits,usage=rag.answer_stream(q,k,ids or list(st.session_state.documents)); status.write('Preparing context...'); status.write('Generating answer...'); placeholder=st.empty(); answer=''
   if isinstance(stream,str): answer=stream; placeholder.write(answer)
   else:
    for token in stream: answer+=token; placeholder.markdown(answer+'▌')
    placeholder.markdown(answer)
   checked=validate_grounded_answer(answer,hits)
   if not checked['valid']:
    evidence=assess_evidence(q,hits); answer=partial_answer(answer,hits,evidence['missing_terms'],evidence['supported_terms'],evidence['relevant']); placeholder.markdown(answer)
   status.update(label='Completed',state='complete',expanded=False)
  st.session_state.messages.append(('assistant',answer))
  with st.expander(f'Supporting passages ({len(hits)})'):
   for h in hits: st.markdown(f"**{h['metadata']['filename']} — page {h['metadata']['page']}**\n\n{h['text']}")
 except Exception as ex: st.error(f'Unable to complete request: {ex}')
 finally: st.session_state.processing=False
if task!='Ask question' and st.button('Run research tool'):
 try:
  _,_,rag=resources_streaming_v2(provider); result=ResearchAssistant(rag).run(task,ids or list(st.session_state.documents),k); st.subheader(task); st.write(result['answer']); st.caption(str(result['citation_validation']))
  with st.expander('Supporting passages'):
   for h in result['sources']: st.markdown(f"**{h['metadata']['filename']} — page {h['metadata']['page']}**\n\n{h['text']}")
 except Exception as ex: st.error(str(ex))





