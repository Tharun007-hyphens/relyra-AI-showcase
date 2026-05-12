# Architecture Diagrams

## rtlrag-full-flow.png
Full system architecture showing all 7 layers: Input → Parsing → NLP → RAG Ingestion → RAG Storage → RAG Retrieval → Query Engine + LLM.

## rag-layer-phases.jpeg
The 4-phase RAG layer build-out plan:
- **Phase 1 (Foundation):** VerilogTsParser → SemanticMiner → RTLChunker → EmbeddingGenerator
- **Phase 2 (Storage):** Qdrant Vector DB + NetworkX Graph + Metadata Index
- **Phase 3 (Retrieval):** VectorRetriever + GraphRetriever → HybridFusion → Reranker
- **Phase 4 (Integration):** QueryEngine + CLI commands enhanced

## rag-retrieval-flow.png
RTL-specific RAG assertion generation flow:
1. RTL File (.sv) → Parsing Layer (extract modules/ports/signals/hierarchy)
2. Module Analyzer (identify FSMs, control logic, assertion-eligible modules)
3. RAG Agent Core (retrieve similar examples from Vector DB → LLM generates assertions)
4. Output Formatter → Formal Assertions (.sva)

## rtlrag-flow.svg
SVG version of the full architecture (vector format, best for presentations).
