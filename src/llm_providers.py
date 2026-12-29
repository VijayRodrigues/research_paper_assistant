MODEL_OPTIONS={'Ollama (Llama 3.1 8B)':'ollama','OpenAI (GPT-6.2 Sol)':'openai-sol','OpenAI (GPT-6 Luna)':'openai-luna','OpenAI (Auto: Sol + Luna)':'auto'}
def resolve_selection(selection,task='Ask question'):
    if selection=='ollama': return 'ollama', None
    if selection=='openai-sol': return 'openai','gpt-6.2-sol'
    if selection=='openai-luna': return 'openai','gpt-6-luna'
    if selection=='auto': return 'openai','gpt-6.2-sol' if task in {'Ask question','Compare papers'} else 'gpt-6-luna'
    raise ValueError('Unknown provider selection')
class OllamaProvider:
    def __init__(self,model,keep_alive='10m',num_ctx=4096): self.model,self.keep_alive,self.num_ctx=model,keep_alive,num_ctx
    def stream(self,prompt):
        import ollama
        try:
            response=ollama.chat(model=self.model,messages=[{'role':'user','content':prompt}],stream=True,keep_alive=self.keep_alive,options={'num_ctx':self.num_ctx})
            for chunk in response:
                if isinstance(chunk,dict):
                    text=chunk.get('message',{}).get('content','')
                else:
                    message=getattr(chunk,'message',None); text=getattr(message,'content','') if message else ''
                if text: yield text
        except Exception as exc: raise RuntimeError(f'Ollama generation failed: {exc}') from exc
    def generate(self,prompt): return ''.join(self.stream(prompt)),{}
class OpenAIProvider:
    def __init__(self,model,key,timeout=60):
        if not key: raise ValueError('OPENAI_API_KEY is required for the OpenAI provider')
        try:
            from openai import OpenAI
            self.client=OpenAI(api_key=key,timeout=timeout)
        except Exception as exc: raise RuntimeError(f'OpenAI client configuration failed: {exc}') from exc
        self.model=model
    def stream(self,prompt):
        try:
            response=self.client.chat.completions.create(model=self.model,messages=[{'role':'user','content':prompt}],stream=True)
            for chunk in response:
                text=getattr(getattr(chunk.choices[0],'delta',None),'content',None) if getattr(chunk,'choices',None) else None
                if text: yield text
        except Exception as exc:
            name=exc.__class__.__name__
            if 'RateLimit' in name: raise RuntimeError('OpenAI rate limit reached. Try again later.') from exc
            if 'Authentication' in name: raise RuntimeError('OpenAI authentication failed. Check OPENAI_API_KEY.') from exc
            if 'APIConnection' in name or 'Timeout' in name: raise RuntimeError('OpenAI connection or timeout error.') from exc
            raise RuntimeError(f'OpenAI generation failed: {exc}') from exc
    def generate(self,prompt): return ''.join(self.stream(prompt)),{}



