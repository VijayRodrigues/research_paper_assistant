# Troubleshooting

- If model loading fails, install dependencies and check network access for the Sentence Transformers model.
- If Ollama fails, start Ollama and run `ollama pull llama3.2:3b`.
- For OpenAI, set `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, and `OPENAI_MODEL` in `.env`.
- Scanned PDFs are reported as needing OCR.
- ChromaDB data is stored under `data/chroma_db`.
- Run tests from the project root with `pytest -q tests`.
