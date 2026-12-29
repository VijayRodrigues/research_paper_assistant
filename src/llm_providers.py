class OllamaProvider:
    def __init__(self, model, keep_alive='10m', num_ctx=4096):
        self.model=model; self.keep_alive=keep_alive; self.num_ctx=num_ctx
    def stream(self, prompt):
        import ollama
        try:
            response=ollama.chat(model=self.model, messages=[{'role':'user','content':prompt}], stream=True, keep_alive=self.keep_alive, options={'num_ctx':self.num_ctx})
            for chunk in response:
                text=chunk.get('message',{}).get('content','')
                if text: yield text
        except Exception as exc:
            raise RuntimeError(f'Ollama generation failed: {exc}') from exc
    def generate(self,prompt): return ''.join(self.stream(prompt)),{}
class OpenAIProvider:
    def __init__(self,model,key):
        from openai import OpenAI
        self.client=OpenAI(api_key=key,timeout=60); self.model=model
    def stream(self,prompt):
        try:
            response=self.client.chat.completions.create(model=self.model,messages=[{'role':'user','content':prompt}],stream=True)
            for chunk in response:
                text=chunk.choices[0].delta.content or ''
                if text: yield text
        except Exception as exc:
            raise RuntimeError(f'OpenAI generation failed: {exc}') from exc
    def generate(self,prompt): return ''.join(self.stream(prompt)),{}
