class OllamaProvider:
    def __init__(self,model): self.model=model
    def generate(self,prompt):
        import ollama
        r=ollama.chat(model=self.model,messages=[{'role':'user','content':prompt}]); return r['message']['content'],{}
class OpenAIProvider:
    def __init__(self,model,key):
        from openai import OpenAI
        self.client=OpenAI(api_key=key,timeout=60); self.model=model
    def generate(self,prompt):
        r=self.client.chat.completions.create(model=self.model,messages=[{'role':'user','content':prompt}]); return r.choices[0].message.content,{'input_tokens':r.usage.prompt_tokens,'output_tokens':r.usage.completion_tokens}
