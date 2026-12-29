# Technical design

The existing direct-Python pipeline is retained: ingestion extracts pages, chunking preserves page metadata, the local embedder creates vectors, ChromaDB persists chunks, retrieval assembles context, and provider adapters generate answers. Research tools reuse RAG with task prompts. Citation validation compares answer references against retrieved source metadata. Evaluation separates automated retrieval metrics from manual answer-quality judgments.
