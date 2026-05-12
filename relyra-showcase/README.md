# Relyra AI — Claude Code Architecture Showcase

> **Note:** This repository is a portfolio showcase of my contributions to [Relyra AI](https://github.com/SwanTech-Inc/Relyra_AI) (private repo, SwanTech Inc.). All files here are original recreations — no proprietary source code is included. The original codebase remains private.

---

## What Is Relyra AI?

Relyra AI is a production AI IDE for hardware engineers — specifically, an **RTL-aware coding assistant** built on top of a custom RAG engine called **RTLrag**. Engineers load Verilog/SystemVerilog source files into the desktop IDE, and the system:

1. **Parses RTL** using Tree-sitter + Yosys into a structured `SemanticIR` (deterministic, not LLM-inferred)
2. **Ingests** RTL code, datasheets (PDF/DOCX), and pattern libraries into a **Qdrant vector store + NetworkX knowledge graph**
3. **Answers natural language queries** about RTL designs and **auto-generates SystemVerilog Assertions (SVA)**
4. **Predicts PPA metrics** (Power, Performance, Area) using a multimodal ML model (GNN + MLP + XGBoost) — no synthesis run needed

The desktop IDE is a VS Code extension (Windows + macOS) that talks to a **FastAPI + CodeLlama GPU backend** over Tailscale or HTTPS (Cloud Run / Hetzner).

---

## My Contributions

I was a **core backend engineer** on RTLrag and the PPA Predictor module. My specific work:

| Area | What I Built |
|---|---|
| **RAG Pipeline** | Designed and implemented the full ingestion + retrieval pipeline: `CodeChunker`, `DocChunker`, `KnowledgeIngester`, `RAGIndexer` orchestrator, `QdrantVectorStore`, `GraphBuilder` (NetworkX), `HybridFusion` retriever |
| **Claude Code Skills** | Authored the team's Claude Code Skills library — slash-command workflows for RTL ingestion, assertion generation, PPA prediction, and EDA tool invocation |
| **MCP Server (EDA Tools)** | Built an MCP server exposing Yosys, OpenROAD, and iverilog as callable tools — enabling Claude Code sub-agents to run RTL→GDS-II synthesis and simulation steps autonomously |
| **Sub-agents & Hooks** | Wired up a multi-step sub-agent that runs: parse → ingest → RAG query → assertion generate → formal verify, with pre/post hooks for cost governance and result caching |
| **PPA Predictor** | Implemented the `GraphEncoder` (GCN/GAT/GraphSAGE), `TabularEncoder` (MLP), and multimodal fusion layer; integrated the RTL-to-GDSII data generation pipeline (OpenROAD + SkyWater 130nm PDK) |
| **Deployment** | Designed the cloud deployment architecture: GitHub Actions CI/CD → GHCR container registry → Docker on GPU server; Firebase Hosting + Storage for desktop installer distribution |

---

## Claude Code Architecture

This is the part that directly maps to how I use Claude as an engineering force-multiplier, not just a chat tool.

```
.claude/
├── settings.json          # Model routing, cost caps, permissions
└── skills/
    ├── rtl-ingest.md      # /ingest — chunk + embed RTL files into Qdrant
    ├── gen-assertions.md  # /assert — parse RTL → SemanticIR → SVA via LLM
    ├── ppa-predict.md     # /ppa — invoke PPA predictor on a design
    ├── run-synthesis.md   # /synth — call Yosys MCP tool for synthesis
    └── rtl-query.md       # /ask — RAG query over the knowledge graph
```

### How the Skills Compose

```
Engineer types: /assert fifo.sv

  Claude Code
    ├─ [pre-hook] check token budget & cache
    ├─ skill: rtl-ingest  →  chunk fifo.sv → embed → upsert Qdrant
    ├─ skill: gen-assertions
    │     └─ sub-agent: call MCP tool `yosys_parse` → SemanticIR
    │     └─ RAG retrieve similar assertion patterns from vector store
    │     └─ prompt CodeLlama with SemanticIR + retrieved context
    │     └─ return assertions.sv
    └─ [post-hook] log tokens used, cache result keyed on file hash
```

See [`examples/skills/`](./examples/skills/) for annotated Skill files.  
See [`examples/mcp-servers/`](./examples/mcp-servers/) for the EDA MCP server.  
See [`examples/hooks/`](./examples/hooks/) for the pre/post hook implementations.

---

## Repository Structure (Redacted Tree)

This mirrors the actual private repo layout, with source files replaced by `[source]` placeholders.

```
Relyra_AI/
├── .claude/
│   ├── settings.json
│   └── skills/
│       ├── rtl-ingest.md
│       ├── gen-assertions.md
│       ├── ppa-predict.md
│       ├── run-synthesis.md
│       └── rtl-query.md
│
├── rtlrag/                          # Core backend (FastAPI + Python)
│   ├── src/rtlrag/
│   │   ├── cli.py                   [source] — Click CLI: parse|assertions|ask|health|ingest|query
│   │   ├── parser/
│   │   │   └── treesitter_verilog.py [source] — Tree-sitter Verilog/SV parser → ParsedFile
│   │   ├── semantic_engine/
│   │   │   ├── semantic_miner.py    [source] — 8 deterministic miners → SemanticIR
│   │   │   └── semantic_ir.py       [source] — SemanticIR dataclass definition
│   │   ├── rag/
│   │   │   ├── chunkers/
│   │   │   │   ├── code_chunker.py  [source] — Module/Always/Function-level chunking
│   │   │   │   └── doc_chunker.py   [source] — PDF/DOCX document chunking
│   │   │   ├── ingester/
│   │   │   │   ├── knowledge_ingester.py [source] — Chunking + embedding orchestrator
│   │   │   │   └── rag_indexer.py        [source] — RAGIndexer: ingest → Qdrant + Graph
│   │   │   ├── storage/
│   │   │   │   ├── qdrant_store.py  [source] — QdrantVectorStore: 3 collections (code/doc/pattern)
│   │   │   │   └── graph_store.py   [source] — NetworkX knowledge graph: modules/signals/ports
│   │   │   └── retrieval/
│   │   │       ├── vector_retriever.py  [source] — Semantic vector search
│   │   │       ├── graph_retriever.py   [source] — Graph traversal retriever
│   │   │       ├── hybrid_fusion.py     [source] — Reciprocal Rank Fusion (RRF)
│   │   │       └── reranker.py          [source] — Cross-encoder reranker
│   │   ├── nlp/
│   │   │   └── nlp_processor.py     [source] — sentence-transformers + spaCy: entity/intent
│   │   ├── llm/
│   │   │   ├── code_llama.py        [source] — CodeLlamaClient (HuggingFace, 4-bit quantized)
│   │   │   └── assertion_generator.py [source] — AssertionGenerator → assertions.sv
│   │   ├── query_engine/
│   │   │   ├── query_engine.py      [source] — QueryEngine: orchestrates full ask pipeline
│   │   │   ├── query_intent.py      [source] — 6 intent types with NLP classification
│   │   │   └── context_manager.py   [source] — Conversation history + module caching
│   │   ├── document_extraction/
│   │   │   └── unified_extractor.py [source] — PDF/DOCX: unstructured.io + PaddleOCR + Vision-LLM
│   │   └── api/
│   │       └── server.py            [source] — FastAPI: /chat (SSE stream), /ppa, /health
│   ├── Dockerfile                   [source] — GPU backend image (CUDA + Yosys bundled)
│   └── docker-compose.yml           [source]
│
├── ppa_predictor/                   # Multimodal PPA ML model
│   ├── models/
│   │   ├── encoders/
│   │   │   ├── graph_encoder.py     [source] — GCN/GAT/GraphSAGE (PyTorch Geometric)
│   │   │   ├── tabular_encoder.py   [source] — MLP: design parameter features
│   │   │   └── image_encoder.py     [source] — CNN: congestion maps (placeholder)
│   │   ├── fusion.py                [source] — Multimodal fusion layer
│   │   └── ppa_model.py             [source] — End-to-end model assembly
│   ├── preprocess/
│   │   └── rtl_to_graph.py         [source] — RTL netlist → PyTorch Geometric graph
│   └── data_gen/
│       ├── rtl_to_gdsii_flow.py    [source] — OpenROAD + SkyWater 130nm synthesis pipeline
│       └── batch_ppa_generator.py  [source] — Ground truth PPA batch generation
│
├── mcp-servers/
│   └── eda-tools/
│       ├── server.py               [source] — MCP server: Yosys, OpenROAD, iverilog tools
│       └── tools/
│           ├── yosys_tool.py       [source] — Yosys synthesis + netlist extraction
│           ├── openroad_tool.py    [source] — OpenROAD PnR flow
│           └── iverilog_tool.py    [source] — iverilog simulation runner
│
├── vscode/                         # Desktop IDE extension
│   └── rtlrag-chat/                [source] — VS Code extension (TypeScript + React)
│
└── .github/workflows/
    ├── rtlrag-backend-image.yml    [source] — Build + push GHCR Docker image
    └── relyra-desktop-release.yml  [source] — Build Windows/macOS installers → Firebase Storage
```

---

## Architecture Diagram

![Relyra AI Full Architecture](./architecture/rtlrag-full-flow.png)

The system has 7 distinct layers:

1. **Input Layer** — Verilog/SV files, PDFs, DOCX specs, inline code, pattern libraries
2. **Parsing Layer** — Yosys + Tree-sitter AST → `ParsedFile` with `SemanticIR`
3. **NLP Layer** — sentence-transformers + spaCy for query entity/intent extraction
4. **RAG Ingestion Layer** — CodeChunker, DocChunker, GraphBuilder → KnowledgeIngester → RAGIndexer
5. **RAG Storage** — Qdrant (3 collections: code/document/pattern) + NetworkX graph
6. **RAG Retrieval Layer** — Vector + Graph hybrid retrieval → HybridFusion (RRF) → Cross-encoder reranker
7. **Query Engine + LLM Layer** — Intent detection → prompt assembly → CodeLlama → SSE stream

---

## Tech Stack

| Layer | Technologies |
|---|---|
| LLM Backend | CodeLlama-7b-Instruct (HuggingFace, 4-bit quantized), FastAPI, SSE streaming |
| RAG | Qdrant vector DB, NetworkX knowledge graph, sentence-transformers, Reciprocal Rank Fusion |
| RTL Parsing | Tree-sitter (Verilog grammar), Yosys, 8-miner SemanticIR extraction pipeline |
| ML / PPA | PyTorch 2.0, PyTorch Geometric, GCN/GAT/GraphSAGE, XGBoost, OpenROAD, SkyWater 130nm PDK |
| Claude Tooling | Claude Code, Custom Skills, Sub-agents, Hooks, MCP server (EDA tools) |
| Document Extraction | unstructured.io, PaddleOCR, Vision-LLM |
| IDE | VS Code extension (TypeScript + React), Electron desktop build |
| Infra | Docker, GHCR, GitHub Actions CI/CD, Firebase Hosting + Storage, Tailscale, Cloud Run |

---

## Key Engineering Decisions

**Why deterministic SemanticIR instead of feeding raw RTL to the LLM?**
RTL files are large and structurally noisy. Feeding raw Verilog to an LLM wastes tokens and yields inconsistent results. The `SemanticMiner` pipeline extracts a structured intermediate representation (FSMs, clock domains, signal connectivity, protocols) deterministically — the LLM then reasons over clean, dense context rather than raw syntax.

**Why Qdrant + NetworkX instead of a single vector DB?**
Vector similarity alone misses structural relationships (e.g., "which modules share a clock domain?", "what drives this signal?"). The knowledge graph answers traversal queries that vectors can't, and the `HybridFusion` (Reciprocal Rank Fusion) layer combines both retrieval modes before reranking.

**Why an MCP server for EDA tools?**
Yosys and OpenROAD are CLI tools with complex invocation patterns. Wrapping them as MCP tools lets Claude Code sub-agents call synthesis, simulation, and PnR flows as structured API calls — with typed inputs, error handling, and result parsing — rather than generating fragile shell commands.
