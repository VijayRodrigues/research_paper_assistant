from src.llm_providers import MODEL_OPTIONS,resolve_selection
def test_all_provider_options():
 assert resolve_selection(MODEL_OPTIONS['Ollama (Llama 3.1 8B)'])==('ollama',None)
 assert resolve_selection(MODEL_OPTIONS['OpenAI (GPT-6.2 Sol)'])==('openai','gpt-6.2-sol')
 assert resolve_selection(MODEL_OPTIONS['OpenAI (GPT-6 Luna)'])==('openai','gpt-6-luna')
 assert resolve_selection(MODEL_OPTIONS['OpenAI (Auto: Sol + Luna)'],'Compare papers')==('openai','gpt-6.2-sol')
 assert resolve_selection(MODEL_OPTIONS['OpenAI (Auto: Sol + Luna)'],'Summarise paper')==('openai','gpt-6-luna')
