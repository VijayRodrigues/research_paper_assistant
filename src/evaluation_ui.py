import json
from pathlib import Path
import streamlit as st
from .observability import EvaluationStore,compare_models,make_run,export_json,export_csv,export_html,aggregate_runs,filter_runs,dashboard_rows,recommendations
from .llm_providers import MODEL_OPTIONS,OllamaProvider

def evaluation_section(resources,settings,documents):
 store=EvaluationStore(); st.header('Model Evaluation'); st.caption('Compare models with identical retrieved evidence, or run the saved benchmark dataset.')
 docs=st.multiselect('Evaluation documents',list(documents),format_func=lambda x:documents[x]['title'],key='eval_docs'); options=list(MODEL_OPTIONS)
 st.subheader('Model Comparison'); models=st.multiselect('Models',options,default=[options[0]],key='eval_models'); question=st.text_area('Comparison question',key='eval_question'); judge=st.checkbox('Enable model-as-judge',key='eval_judge'); confirm=st.checkbox('Confirm OpenAI charges',disabled=not any(x.startswith('OpenAI') for x in models),key='eval_confirm')
 if st.button('Run comparison',key='eval_run'):
  if not question.strip() or not models: st.warning('Enter a question and select models.')
  elif any(x.startswith('OpenAI') for x in models) and (not confirm or not settings.openai_api_key): st.error('Confirm charges and configure OPENAI_API_KEY.')
  else:
   _,_,rag=resources('ollama','Ask question'); allowed=docs or list(documents); hits=rag.retrieve(question,settings.top_k,allowed); judge_fn=(lambda prompt:OllamaProvider(settings.ollama_model).generate(prompt)[0]) if judge else None; results=compare_models(question,hits,[MODEL_OPTIONS[x] for x in models],settings.openai_api_key,settings.ollama_model,judge,judge_fn); store.save(make_run(question,allowed,hits,results)); st.success('Comparison saved')
 st.subheader('Benchmark Evaluation'); dataset=json.loads(Path('evaluation/dataset.json').read_text(encoding='utf-8')); cats=['All']+sorted({x.get('type','uncategorized') for x in dataset}); category=st.selectbox('Benchmark category',cats,key='benchmark_category'); bmodels=st.multiselect('Benchmark models',options,default=[options[0]],key='benchmark_models'); bjudge=st.checkbox('Enable benchmark model-as-judge',key='benchmark_judge'); bconfirm=st.checkbox('Confirm OpenAI benchmark charges',disabled=not any(x.startswith('OpenAI') for x in bmodels),key='benchmark_confirm')
 if st.button('Run benchmark',key='benchmark_run'):
  if any(x.startswith('OpenAI') for x in bmodels) and (not bconfirm or not settings.openai_api_key): st.error('Confirm charges and configure OPENAI_API_KEY.')
  else:
   items=[x for x in dataset if category=='All' or x.get('type')==category]; all_results=[]; _,_,rag=resources('ollama','Ask question'); progress=st.progress(0)
   for i,item in enumerate(items):
    hits=rag.retrieve(item['question'],item.get('k',settings.top_k),docs or list(documents)); fn=(lambda prompt:OllamaProvider(settings.ollama_model).generate(prompt)[0]) if bjudge else None; rs=compare_models(item['question'],hits,[MODEL_OPTIONS[x] for x in bmodels],settings.openai_api_key,settings.ollama_model,bjudge,fn)
    for result in rs: result.update({'task_category':item.get('type','uncategorized'),'question_id':item.get('id')})
    all_results.extend(rs); progress.progress((i+1)/len(items))
   run=make_run(f'Benchmark: {category}',docs or list(documents),[],all_results); run['benchmark']={'category':category,'question_count':len(items)}; store.save(run); st.success('Benchmark saved')

def history_section():
 store=EvaluationStore(); history=store.list(); st.header('History & Observability'); st.caption('Historical data is loaded from SQLite; opening a run never reruns models.')
 if not history: st.info('No saved evaluation runs.'); return
 models=['All']+sorted({x.get('selection') for r in history for x in r.get('results',[])}); cats=['All']+sorted({x.get('task_category','uncategorized') for r in history for x in r.get('results',[])}); mf=st.selectbox('Model filter',models); sf=st.selectbox('Status filter',['All','complete','error']); cf=st.selectbox('Category filter',cats); start=st.date_input('Start date',value=None); end=st.date_input('End date',value=None); filtered=filter_runs(history,start,end,mf,sf,cf)
 if not filtered: st.info('No runs match the filters.'); return
 selected=st.selectbox('Run', [r['run_id'] for r in filtered],format_func=lambda x:next(r['created_at']+' — '+r['question'] for r in filtered if r['run_id']==x)); run=store.get(selected)
 with st.expander('Question, documents and retrieved evidence',True): st.write(run['question']); st.json(run.get('retrieval',{}))
 for result in run.get('results',[]):
  with st.expander(f"{result['selection']} — {result['status']}"):
   st.write(result.get('answer') or result.get('error')); st.json({'deterministic':result.get('scores'),'judge':result.get('judge'),'citations':result.get('citations'),'grounding':result.get('grounding'),'usage':result.get('usage'),'latency':result.get('latency_seconds')}); rating=st.slider('Human rating',1,5,3,key=f'rating_{selected}_{result.get("question_id","single")}_{result["selection"]}_{id(result)}'); comment=st.text_area('Human comment',key=f'comment_{selected}_{result.get("question_id","single")}_{result["selection"]}_{id(result)}');
   if st.button('Save rating',key=f'save_{selected}_{result.get("question_id","single")}_{result["selection"]}_{id(result)}'): store.add_human_rating(selected,result['selection'],rating,comment); st.success('Saved')
 st.download_button('JSON',export_json(run),f'{selected}.json'); st.download_button('CSV',export_csv(run),f'{selected}.csv'); st.download_button('HTML',export_html(run),f'{selected}.html')
 if st.button('Delete selected run',key='delete_history_run'): store.delete(selected); st.rerun()
 if st.checkbox('Confirm clearing all evaluation history',key='confirm_clear_history') and st.button('Clear all history',key='clear_history'): store.clear(); st.rerun()
 st.subheader('Analytics'); st.json(aggregate_runs(filtered)); st.bar_chart({x['selection']:{'quality':x.get('scores',{}).get('overall',0),'latency':x.get('latency_seconds',0)} for r in filtered for x in r.get('results',[]) if x.get('status')=='complete'}); st.subheader('Recommendations'); st.json(recommendations(filtered))
