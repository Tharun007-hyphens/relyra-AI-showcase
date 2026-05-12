# Skill: `/ask` — Natural Language RTL Query

## Purpose
Answers natural language questions about RTL designs using the full RAG pipeline:
vector + graph retrieval → HybridFusion → reranker → CodeLlama.

Works across loaded RTL files, ingested spec documents (PDF/DOCX), and pattern libraries.

---

## Trigger

```
/ask "[question]" [--files file1.sv file2.sv]
/ask "What FSMs are in this design and what are their states?"
/ask "Which signals cross clock domains?" --files ./rtl/top.sv
/ask "Does this module implement AXI4-Lite?" --files ./rtl/axi_slave.sv ./specs/axi_spec.pdf
```

---

## What Claude Does

### Step 1 — Check Ingest Status
Verify referenced files are in the knowledge base. If not, run `/ingest` first.

### Step 2 — Detect Query Intent
Classify the query into one of 6 intent types:
- `ASSERTION_GENERATION` → redirect to `/assert`
- `EXPLANATION` → explain module functionality
- `ANALYSIS` → find bugs, identify corner cases
- `MODIFICATION` → modify previous output (requires conversation-id)
- `COVERAGE` → generate coverpoints
- `UNKNOWN` → general Q&A fallback

### Step 3 — Hybrid RAG Retrieval
```python
results = hybrid_retriever.retrieve(
    query=query,
    collections=["code", "document", "pattern"],
    top_k=8,
    fusion_method="rrf"    # Vector + Graph, Reciprocal Rank Fusion
)
reranked = cross_encoder_reranker.rerank(query, results, top_k=4)
```

### Step 4 — Build Prompt + Query LLM
Assemble prompt with: SemanticIR context + retrieved chunks + conversation history (if follow-up).

```bash
rtlrag ask --query "[question]" \
  --files [files] \
  --conversation-id [id_if_followup]
```

### Step 5 — Return Answer
Present the answer with source attribution (which file/module/spec page the context came from).

---

## Notes for Claude
- For follow-up questions ("make it stricter", "explain property #2"), always pass `--conversation-id`
- If the answer confidence is low (no strong RAG matches), say so and suggest ingesting more context
- Route simple factual questions to `claude-haiku-4-5-20251001` to save budget
