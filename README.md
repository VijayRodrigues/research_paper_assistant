# Research Paper Assistant

A local-first, multi-document Retrieval-Augmented Generation (RAG) application for asking grounded questions about academic research papers.

The application lets users upload multiple PDFs, extract page-aware text, generate local embeddings, store chunks in ChromaDB, retrieve supporting passages, and generate cited answers using Ollama or OpenAI. It also includes research tools, document isolation, citation validation, grounding safeguards, model comparison, benchmark evaluation, human ratings, execution traces, SQLite history, report exports, and optional OCR for scanned PDFs.

## Why this project exists

A normal PDF chatbot can produce plausible answers that are not actually supported by the uploaded papers. This project focuses on the engineering controls required for trustworthy document Q&A:

- The original PDF page is preserved during extraction.
- Every chunk retains its document ID and page number.
- Embeddings are generated locally rather than through an external embedding API.
- Retrieval is restricted to currently registered and selected documents.
- The generation prompt tells the model to use only retrieved evidence.
- Generated citations are validated against retrieved sources.
- Unrelated questions return insufficient-evidence responses.
- Context dumps and unsupported answers are detected and rejected.
- Evaluation traces make the retrieval and generation process inspectable.

## Main features

### Research Assistant

- Upload multiple PDF papers.
- Detect duplicate PDFs using SHA-256 hashes.
- Extract text page by page.
- Preserve document title, author, subject, page count, file size and processing metadata.
- Select one paper, several papers, or all registered papers.
- Ask normal research questions.
- Receive progressive streamed answers.
- View supporting passages with filename and page citations.
- Summarise papers.
- Compare papers.
- Extract methodology.
- Extract limitations.
- Extract key findings.
- Delete individual documents or all documents.

### Evidence grounding

- Retrieved chunks are the factual source for answers.
- The system detects missing concepts and unsupported question parts.
- Partial answers preserve supported portions and explain missing evidence.
- Citations must refer to retrieved filenames and pages.
- Fabricated citations are rejected.
- Context-dump responses are detected using normalized word and phrase overlap.
- Empty generations and repeated context dumps produce an explicit failure instead of displaying retrieved passages as the answer.
- An evidence coverage estimate is shown beneath answers. It is a heuristic based on citation presence and overlap with retrieved source text, not proof of authorship.

### Evaluation & Observability

The evaluation area supports:

- Model comparison using identical retrieved evidence.
- Benchmark execution from `evaluation/dataset.json`.
- Optional local Ollama model-as-judge scoring.
- Deterministic citation, grounding and evidence-sufficiency checks.
- Human ratings and comments.
- Historical run persistence in SQLite.
- Trace inspection.
- Date, model, status and task-category filtering.
- JSON, CSV and HTML report downloads.
- Aggregate quality, latency, citation and grounding metrics.

## Architecture

```text
PDF upload
    |
    v
PyMuPDF page extraction
    |
    +--> optional Tesseract OCR for low-text pages
    |
    v
Text cleaning and page-aware chunking
    |
    v
Sentence Transformer embeddings
(all-MiniLM-L6-v2, local)
    |
    v
ChromaDB persistent vector collection
    |
User question
    |
    v
Local query embedding
    |
    v
Dense cosine similarity search
restricted by document IDs
    |
    v
Retrieved chunks and page-aware context
    |
    +--> grounding/evidence sufficiency assessment
    |
    v
Ollama or OpenAI generation provider
    |
    v
Streaming answer collection
    |
    v
Citation and grounding validation
    |
    v
Answer + citations + supporting passages
```

## Technology stack

| Area | Technology |
|---|---|
| Language | Python |
| UI | Streamlit |
| PDF extraction | PyMuPDF |
| Optional OCR | Tesseract OCR through pytesseract and Pillow |
| Embeddings | Sentence Transformers |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector database | ChromaDB PersistentClient |
| Local generation | Ollama |
| Cloud generation | OpenAI Python SDK |
| Configuration | python-dotenv and `.env` |
| Testing | Pytest |
| Evaluation history | SQLite |

## Embeddings

The application uses the local Sentence Transformers model:

```text
sentence-transformers/all-MiniLM-L6-v2
```

The model converts each document chunk into a numerical vector. The same model converts a user question into a query vector.

Embeddings are generated locally. The project does not use OpenAI or another cloud embedding API. This keeps embedding generation separate from answer generation and avoids sending document content to an external embedding service.

The embedding model is configured through:

```env
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

## Vector database

The project uses ChromaDB with persistent local storage.

```text
CHROMA_PATH=data/chroma_db
```

Chroma stores:

- Chunk text.
- The embedding vector.
- Stable chunk ID.
- Document ID.
- Page number.
- Ending page where applicable.
- Original filename.
- Document title.

### Why a vector database is used

Keyword search requires exact or near-exact words. Research questions often use different wording from the paper. Vector search represents semantic meaning, allowing a question such as “How does the model adapt to downstream tasks?” to retrieve passages discussing fine-tuning even when the exact phrasing differs.

### Vector database type

ChromaDB is an embedded/persistent vector database used directly from Python. It does not require a separate database server for this project.

The collection uses cosine distance:

```python
metadata={'hnsw:space': 'cosine'}
```

The database persists on disk between application restarts.

## Search strategy

The mandatory retrieval strategy is dense vector retrieval.

Process:

1. The question is embedded locally.
2. ChromaDB performs nearest-neighbor search against stored chunk vectors.
3. Top-K chunks are returned.
4. The query is filtered by selected document IDs.
5. The returned chunks are assembled into the generation context.

The project does not use:

- Keyword-only retrieval.
- BM25.
- Hybrid retrieval.
- Cross-encoder reranking.
- LangChain.
- LlamaIndex.

This keeps the implementation transparent and demonstrates the fundamental RAG pipeline directly.

### Document isolation

Retrieval never uses unrestricted ChromaDB search when a document allow-list is available. Only currently registered document IDs are passed to retrieval. Empty selections do not trigger an unrestricted search.

Deleting a document removes its associated ChromaDB records. Delete-all removes every stored vector record.

## Chunking

Text is chunked using a straightforward word-based strategy with overlap.

Default configuration:

```env
CHUNK_SIZE=500
CHUNK_OVERLAP=100
```

Chunks preserve:

- Document ID.
- Chunk ID.
- Starting page.
- Ending page where available.
- Original text.

Chunking is intentionally simple and independent of embedding generation and retrieval so the strategy can be improved later without redesigning the rest of the pipeline.

## PDF extraction and OCR

Text-based PDFs use PyMuPDF directly. Pages with very little extracted text are selectively sent to local OCR.

OCR dependencies:

- Tesseract OCR application.
- `pytesseract` Python package.
- Pillow.

On Windows, install Tesseract and add it to PATH. Verify it with:

```cmd
where tesseract
```

The project reports a clear error when OCR dependencies are unavailable. Ordinary text PDFs continue through the normal extraction path without OCR.

## Generation providers

### Ollama

Ollama is the default provider.

Default model:

```env
OLLAMA_MODEL=llama3.1:8b
```

Install and obtain the model separately:

```cmd
ollama pull llama3.1:8b
```

The Ollama integration supports streaming, uses a keep-alive value to reduce reloads, and limits the context configuration to a practical local setting.

### OpenAI

OpenAI is optional and used only when selected by the user. The API key is read from `.env`:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-6.2-sol
```

The application never displays or logs the API key. Automated tests mock OpenAI and do not consume API credits.

## Configuration

Copy the template:

```cmd
copy .env.example .env
```

Important variables:

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.1:8b
OPENAI_API_KEY=
OPENAI_MODEL=gpt-6.2-sol
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHROMA_PATH=data/chroma_db
CHUNK_SIZE=500
CHUNK_OVERLAP=100
TOP_K=5
```

`.env` is ignored by Git. Never commit real secrets.

## Windows installation

```cmd
cd /d E:\Projects\research_paper_assistant
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

## Running the application

```cmd
cd /d E:\Projects\research_paper_assistant
.venv\Scripts\activate
streamlit run app.py
```

The application opens in a browser, normally at:

```text
http://localhost:8501
```

## Using the application

### Research Assistant

1. Upload one or more PDF papers from the sidebar.
2. Select the papers in the Research Assistant tab.
3. Select the generation provider/model in the sidebar.
4. Choose Top-K.
5. Ask a question.
6. Review the generated answer, citations, evidence coverage estimate and supporting passages.

### Model Evaluation

1. Open the Model Evaluation tab.
2. Select evaluation documents.
3. Select one or more models.
4. Enter a comparison question, or choose a benchmark category.
5. Optionally enable model-as-judge.
6. Confirm OpenAI charges if OpenAI models are selected.
7. Run the comparison or benchmark.
8. Review answers, deterministic scores, judge results and failures.

### History & Observability

Historical runs are loaded from SQLite. The application does not rerun models when opening an old run.

You can inspect:

- Retrieved chunks.
- Page citations.
- Provider/model configuration.
- Generated answers.
- Grounding and citation validation.
- Deterministic scores.
- Judge scores.
- Human ratings.
- Latency and usage fields.

Reports can be downloaded as JSON, CSV or HTML.

## Grounding and citations

The system prompt requires context-only generation. Every substantive factual sentence is expected to contain a citation in this format:

```text
[filename.pdf p.13]
```

The citation validator checks that:

- The document exists among retrieved sources.
- The page exists in retrieved metadata.
- The citation is not fabricated.

The grounding layer also checks:

- Whether the question is related to retrieved evidence.
- Whether required concepts are missing.
- Whether the response is empty.
- Whether the model copied retrieved passages instead of synthesizing an answer.

## Evidence coverage estimate

The UI displays two values below each answer:

- Document-grounded percentage.
- Potentially model-augmented percentage.

These values are heuristic estimates based on sentence-level citations and overlap between answer terms and retrieved source text. They are useful observability signals, not formal authorship detection or proof of factual correctness.

## Evaluation and observability

Evaluation history is stored locally in:

```text
data/evaluation_history.db
```

The SQLite store records runs, model results, human ratings and trace information. Migrations are applied when the store initializes.

The evaluation system supports:

- Deterministic citation validation.
- Grounding checks.
- Evidence sufficiency checks.
- Optional local model-as-judge scoring.
- Human ratings and comments.
- Historical run inspection.
- Benchmark execution.
- JSON, CSV and HTML exports.

Automated evaluation scores are not ground truth. Model-as-judge scores are also automated judgments. Human evaluation remains important for assessing answer quality and usefulness.

## Testing

Run the complete suite:

```cmd
cd /d E:\Projects\research_paper_assistant
.venv\Scripts\activate
pytest -q tests
```

The tests cover:

- PDF extraction and OCR behavior.
- Chunking.
- Provider selection.
- Ollama streaming.
- OpenAI mocked integration.
- Retrieval isolation.
- Citation validation.
- Grounding.
- Context-dump detection.
- Evidence coverage.
- Evaluation persistence.
- Reports.
- SQLite migrations.
- Dashboard and recommendation helpers.

## Benchmark and evaluation files

```text
evaluation/dataset.json
```

The dataset includes examples for:

- Single-document questions.
- Multi-document questions.
- Page-specific questions.
- Insufficient evidence.
- Similar terminology.

Benchmark execution is manual and is not triggered automatically when the application loads.

## Project structure

```text
research_paper_assistant/
├── app.py
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── benchmark.py
├── evaluate.py
├── src/
│   ├── embeddings.py
│   ├── pdf_processor.py
│   ├── chunking.py
│   ├── ingestion.py
│   ├── vector_store.py
│   ├── retrieval.py
│   ├── prompts.py
│   ├── llm_providers.py
│   ├── citations.py
│   ├── grounding.py
│   ├── research_tools.py
│   ├── evaluation.py
│   ├── evaluation_runner.py
│   ├── evaluation_ui.py
│   └── observability.py
├── sample_papers/
├── evaluation/
├── tests/
└── docs/
```

## Security and Git hygiene

Ignored files include:

- `.env`
- Virtual environments.
- Python caches.
- ChromaDB persistence files.
- Evaluation result output directories.
- Temporary files.

Before committing, check:

```cmd
git status --short
git diff -- .env README.md
```

Never commit:

- API keys.
- Private PDFs.
- Local databases.
- Generated caches.
- Personal credentials.

## Limitations

- OCR quality depends on scan resolution and Tesseract language data.
- Dense retrieval can miss evidence when terminology differs significantly.
- No hybrid retrieval or reranking is implemented.
- Evidence coverage is heuristic, not semantic proof.
- Automated grounding and judge scores are not human-verified truth.
- OpenAI behavior is not tested with live API calls.
- Local Ollama speed depends on hardware, model loading and context size.
- Large-scale production performance has not been claimed or benchmarked.

## Future improvements

Potential future work includes:

- Hybrid BM25 plus dense retrieval.
- Cross-encoder reranking.
- Better semantic claim-to-passage entailment.
- More formal cost tracking.
- Richer task-specific evaluation datasets with reviewed reference answers.
- OCR language selection.
- Background indexing for very large collections.
- More detailed observability charts.

## Portfolio summary

This project demonstrates practical AI engineering across:

- PDF ingestion.
- OCR fallback.
- Text cleaning and chunking.
- Local embedding generation.
- Vector database persistence.
- Dense retrieval.
- Document isolation.
- Prompt engineering.
- Streaming LLM integration.
- Grounded generation.
- Citation validation.
- Hallucination controls.
- Evaluation metrics.
- Model comparison.
- SQLite observability.
- Streamlit application engineering.
- Automated testing.

The application is designed to make the complete RAG pipeline visible, testable and understandable rather than hiding the core behavior behind a framework.
