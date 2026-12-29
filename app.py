import hashlib,logging
import streamlit as st
from config import settings
from src.embeddings import Embedder
from src.vector_store import VectorStore
from src.ingestion import ingest
from src.llm_providers import OllamaProvider,OpenAIProvider,MODEL_OPTIONS,resolve_selection
from src.retrieval import RAG
from src.research_tools import ResearchAssistant
from src.grounding import validate_grounded_answer,partial_answer,assess_evidence,is_context_dump,evidence_coverage
from src.evaluation_ui import evaluation_section,history_section
logger=logging.getLogger('research_paper_assistant')
st.set_page_config(page_title='Research Paper Assistant',layout='wide'); st.title('Research Paper Assistant')
@st.cache_resource
def resources_streaming_v2(selection,task):
 e=Embedder(settings.embedding_model); s=VectorStore(settings.chroma_path); provider,model=resolve_selection(selection,task); p=OllamaProvider(settings.ollama_model) if provider=='ollama' else OpenAIProvider(model,settings.openai_api_key); return e,s,RAG(s,e,p)
for key,value in [('documents',{}),('messages',[]),('processing',False),('upload_epoch',0),('seen_uploads',set())]:
 if key not in st.session_state: st.session_state[key]=value
with st.sidebar:
 st.header('Configuration'); label=st.selectbox('Provider and model',list(MODEL_OPTIONS),index=0); selection=MODEL_OPTIONS[label]
 files=st.file_uploader('Upload research PDFs',type='pdf',accept_multiple_files=True,key=f'pdf_uploader_{st.session_state.upload_epoch}')
 if files:
  try:
   e,s,_=resources_streaming_v2(selection,'Ask question')
   for f in files:
    data=f.getvalue(); h=hashlib.sha256(data).hexdigest()
    if h in st.session_state.seen_uploads or h in [d['sha256'] for d in st.session_state.documents.values()]: continue
    d=ingest(data,f.name,e,s,settings); st.session_state.documents[d['document_id']]=d; st.session_state.seen_uploads.add(h); st.success(f'Indexed {f.name}')
  except Exception as ex: st.error(str(ex))
tabs=st.tabs(['Research Assistant','Model Evaluation','History & Observability'])
with tabs[0]:
 st.header('Research Assistant'); st.caption('Manage papers and ask grounded questions in this workspace.')
 st.subheader(f'Indexed documents ({len(st.session_state.documents)})')
 if not st.session_state.documents: st.info('Upload PDFs using the sidebar to begin.')
 for doc_id,d in list(st.session_state.documents.items()):
  col1,col2=st.columns([5,1]); col1.write(f"{d['title']} — {d['filename']}"); col1.caption(f"{len(d['pages'])} pages")
  if col2.button('Delete',key=f'del_{doc_id}'): _,store,_=resources_streaming_v2(selection,'Ask question'); store.delete(doc_id); del st.session_state.documents[doc_id]; st.session_state.upload_epoch+=1; st.rerun()
 if st.session_state.documents and st.button('Delete all documents',key='delete_all_main'):
  _,store,_=resources_streaming_v2(selection,'Ask question'); store.delete_all(); st.session_state.documents.clear(); st.session_state.seen_uploads.clear(); st.session_state.upload_epoch+=1; st.rerun()
 ids=st.multiselect('Select research documents',list(st.session_state.documents),format_func=lambda x:st.session_state.documents[x]['title'],key='research_docs'); k=st.slider('Top-K',1,10,settings.top_k,key='research_topk'); task=st.selectbox('Research tool',['Ask question','Summarise paper','Compare papers','Extract methodology','Extract limitations','Extract key findings'],key='research_task')
 for role,msg in st.session_state.messages: st.chat_message(role).write(msg)
 q=st.chat_input('Ask a question about the selected papers',disabled=st.session_state.processing) if task=='Ask question' else None
 if q and not st.session_state.processing:
  st.session_state.processing=True; st.session_state.messages.append(('user',q)); st.chat_message('user').write(q)
  answer=''; hits=[]
  try:
   with st.status('Processing question...',expanded=True) as status:
    _,_,rag=resources_streaming_v2(selection,task); logger.debug('generation_start provider=%s model=%s question_chars=%d',selection,settings.ollama_model if selection=='ollama' else 'openai',len(q)); stream,hits,_=rag.answer_stream(q,k,ids or list(st.session_state.documents)); context_length=sum(len(h.get('text','')) for h in hits); logger.debug('retrieved_context_chars=%d chunks=%d',context_length,len(hits));
    if isinstance(stream,str): answer=stream
    else:
     for token in stream:
      if token: answer+=str(token)
    logger.debug('raw_llm_response_chars=%d',len(answer));
    if not answer.strip(): raise RuntimeError('The selected model returned an empty answer.')
    if is_context_dump(answer,hits):
     logger.debug('context_dump_detected raw_answer_chars=%d',len(answer)); answer,_=rag.provider.generate(rag._prompt(q,hits)+'\\n\\nRewrite as a direct natural-language answer. Do not copy the context.')
    validation=validate_grounded_answer(answer,hits); logger.debug('validation_status=%s raw_answer_chars=%d',validation.get('valid'),len(answer))
    if not validation['valid']:
     evidence=assess_evidence(q,hits); answer=partial_answer(answer,hits,evidence['missing_terms'],evidence['supported_terms'],evidence['relevant'])
    logger.debug('final_answer_chars=%d',len(answer)); status.update(label='Completed',state='complete')
   st.session_state.messages.append(('assistant',answer)); st.session_state.last_answer=answer
   st.subheader('Answer')
   st.chat_message('assistant').markdown(answer)
   coverage=evidence_coverage(answer,hits)
   st.markdown('### Evidence coverage')
   col_doc,col_aug=st.columns(2)
   col_doc.metric('Document-grounded',str(coverage['document_grounded_percent'])+'%')
   col_aug.metric('Potentially model-augmented',str(coverage['model_augmented_percent'])+'%')
   st.progress(coverage['document_grounded_percent']/100)
   st.caption('Heuristic estimate based on citations and overlap with retrieved source text; it is not proof of authorship.')
   with st.expander(f'Supporting passages ({len(hits)})'):
    for h in hits: st.markdown(f"**{h['metadata']['filename']} — page {h['metadata']['page']}**\n\n{h['text']}")
  except Exception as ex:
   logger.exception('generation_failed provider=%s',selection); st.error(f'Unable to generate an answer: {ex}')
  finally: st.session_state.processing=False
 if task!='Ask question' and st.button('Run research tool',key='research_tool_run'):
  _,_,rag=resources_streaming_v2(selection,task); result=ResearchAssistant(rag).run(task,ids or list(st.session_state.documents),k); st.subheader(task); st.write(result['answer']); st.caption(str(result['citation_validation']))
with tabs[1]: evaluation_section(resources_streaming_v2,settings,st.session_state.documents)
with tabs[2]: history_section()












