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
Install Ollama and run `ollama pull llama3.1:8b`. For OpenAI set `LLM_PROVIDER=openai` and `OPENAI_API_KEY` in `.env`. Scanned PDF pages are OCRed locally when Tesseract is installed; otherwise a clear OCR-unavailable message is shown. External providers should be mocked in tests.

Evaluation should report Precision@K, Recall@K, MRR, and manual faithfulness/citation review. Sample papers should be obtained by the user from permissively licensed arXiv sources and placed in `data/sample_papers`.

## Streaming and Ollama
Answers stream token-by-token from Ollama or OpenAI into the chat placeholder. Streamlit status messages cover retrieval, context preparation, and generation; the submitted question is processed once per rerun and chat history is updated only after completion. Ollama uses llama3.1:8b, keep_alive=10m, and a 4096-token context option to reduce reloads and oversized prompts. If Ollama is unavailable or the model is missing, the UI reports the provider error and the next rerun can retry.

## Provider validation
Ollama is the default local provider and uses `OLLAMA_MODEL` (default `llama3.1:8b`). OpenAI is optional: set `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, and `OPENAI_MODEL`. Automated OpenAI tests use mocks only; no API calls are made.

## OCR for scanned PDFs
Text pages continue through the normal PyMuPDF path. Pages with fewer than 20 extracted characters are selectively OCRed using local Tesseract through `pytesseract` and Pillow. Install the Python packages with `pip install -r requirements.txt`, then install the Tesseract application on Windows and add it to PATH. If OCR is unavailable, the application reports a clear error for scan-only pages and continues normally for text PDFs.

## Docker
```cmd
docker build -t research-paper-assistant .
docker run --rm -p 8501:8501 -v %cd%\data:/app/data research-paper-assistant
```
The image installs Tesseract OCR. Do not copy `.env` into an image; pass secrets through the runtime environment.

## Lightweight benchmark
```cmd
python benchmark.py
```
The benchmark reports local PDF extraction seconds and pages/second. It is a diagnostic, not a production-scale performance claim.


## Combined provider/model selection
The sidebar uses one provider/model dropdown. Ollama is the default. OpenAI options use the same `OPENAI_API_KEY`; Sol is used for complex questions and comparisons, Luna for summaries and extraction tools. Auto routing is local and task-based. No OpenAI request is made unless an OpenAI option is selected.
