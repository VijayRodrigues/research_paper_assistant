# Research Paper Assistant

A local-first multi-document research RAG application using Streamlit, PyMuPDF, Sentence Transformers (`all-MiniLM-L6-v2`), ChromaDB, Ollama, and OpenAI. It preserves page metadata, detects duplicates with SHA-256, supports document filtering, and keeps provider logic separate from retrieval.

## Windows setup
```cmd
cd E:\Projects\research_paper_assistant
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```
Install Ollama and run `ollama pull llama3.2:3b`. For OpenAI set `LLM_PROVIDER=openai` and `OPENAI_API_KEY` in `.env`. Scanned PDFs are reported as requiring OCR. External providers should be mocked in tests.

Evaluation should report Precision@K, Recall@K, MRR, and manual faithfulness/citation review. Sample papers should be obtained by the user from permissively licensed arXiv sources and placed in `data/sample_papers`.
