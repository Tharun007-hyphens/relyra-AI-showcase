# Skill: `/ingest` — RTL & Document Ingestion into RAG Knowledge Base

## Purpose
Chunks, embeds, and indexes RTL source files (`.v`, `.sv`) and specification documents
(`.pdf`, `.docx`) into the Relyra RAG knowledge base (Qdrant + NetworkX graph).

Run this before `/assert` or `/ask` on any new or modified design files.

---

## Trigger

```
/ingest [path]
/ingest ./rtl/fifo.sv
/ingest ./specs/amba_axi_spec.pdf
/ingest ./rtl/        # ingest entire directory
```

---

## What Claude Does

### Step 1 — Discover Files
Scan `[path]` for:
- RTL files: `*.v`, `*.sv`, `*.vhd`
- Spec documents: `*.pdf`, `*.docx`
- Pattern libraries: `*.json` (if in `patterns/` directory)

### Step 2 — Parse RTL Files
For each RTL file, invoke the backend parser:
```bash
rtlrag parse [file] --out /tmp/parsed_[filename].json
```
This produces a `ParsedFile` JSON containing modules with full `SemanticIR`
(FSMs, clock domains, signal connectivity, protocols — extracted deterministically).

### Step 3 — Chunk Content
- **RTL files** → `CodeChunker`: splits at module/always/function boundaries
- **PDF/DOCX files** → `DocChunker`: splits on headings + paragraph boundaries
- **Pattern files** → direct pattern chunks

Each chunk retains metadata: `source_file`, `module_name`, `chunk_type`, `span`.

### Step 4 — Embed Chunks
Call the embedding endpoint:
```bash
curl -X POST http://localhost:8000/embed \
  -H "Content-Type: application/json" \
  -d '{"chunks": [...], "model": "sentence-transformers/all-MiniLM-L6-v2"}'
```

### Step 5 — Upsert to Qdrant
Insert into the appropriate Qdrant collection:
- `code` collection → RTL module chunks
- `document` collection → PDF/DOCX spec chunks
- `pattern` collection → pattern library chunks

Point ID is SHA-256 of `source_file + chunk_content` (deduplication).

### Step 6 — Build Knowledge Graph
For RTL files, update the NetworkX graph:
- **Nodes**: modules, ports, signals, instances
- **Edges**: hierarchy (parent→child), connectivity (driver→load), clock domains

### Step 7 — Report
Output a summary:
```
✓ Ingested 3 RTL files  → 47 code chunks → Qdrant [code]
✓ Ingested 1 PDF spec   → 23 doc chunks  → Qdrant [document]
✓ Knowledge graph: 12 modules, 89 signals, 34 edges
✓ Total embedding tokens: 18,420
```

---

## Error Handling
- If `rtlrag parse` fails for a file, log the error and continue with remaining files
- If Qdrant is unreachable, buffer chunks to `/tmp/ingest_buffer/` and retry
- If a file was previously ingested (same hash), skip re-embedding (idempotent)

---

## Notes for Claude
- Always confirm the file list with the user before ingesting large directories (>50 files)
- After ingestion, suggest running `/ask "summarize the modules I just ingested"` to verify
- Do not ingest files from outside the repo root without explicit user confirmation
- Token budget: ingestion can be expensive — use `claude-haiku-4-5-20251001` for the summary step
