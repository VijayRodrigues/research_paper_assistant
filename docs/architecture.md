# Architecture

PDF uploads -> PyMuPDF page extraction -> cleaning/chunking -> local Sentence Transformer embeddings -> persistent ChromaDB -> query embedding and filtered top-K retrieval -> grounded Ollama/OpenAI generation -> validated source passages and page citations.
