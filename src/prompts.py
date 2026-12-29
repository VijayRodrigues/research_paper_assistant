SYSTEM_PROMPT='Answer only from supplied research-paper context. Do not invent facts or page numbers. Say when evidence is insufficient. Cite as [filename p.N].'
def make_prompt(question,context): return f'{SYSTEM_PROMPT}\n\nCONTEXT:\n{context}\n\nQUESTION: {question}'
