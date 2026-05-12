# Skill: `/assert` — SystemVerilog Assertion Generation

## Purpose
Generates formal verification assertions (`.sva`) for a Verilog/SystemVerilog module
using the RTLrag RAG pipeline: parse → SemanticIR extraction → RAG context retrieval → CodeLlama generation.

---

## Trigger

```
/assert [file_or_module]
/assert fifo.sv
/assert ./rtl/uart_tx.sv --module uart_tx
/assert ./rtl/        # generate for all modules in directory
```

---

## What Claude Does

### Step 1 — Check Ingest Status
Verify the target file is already in the Qdrant knowledge base.
If not, automatically run the `/ingest` skill first.

```python
# Check by querying Qdrant for source_file metadata
result = qdrant_client.scroll(
    collection_name="code",
    scroll_filter=Filter(must=[FieldCondition(key="source_file", match=MatchValue(value=file_path))])
)
if not result[0]:  # Empty → not ingested
    run_skill("rtl-ingest", path=file_path)
```

### Step 2 — Parse RTL → SemanticIR
```bash
rtlrag parse [file] --out /tmp/parsed.json
```
The resulting `ParsedFile` contains `SemanticIR` for each module:
- FSMs (states, transitions, encoding)
- Clock domains and reset behavior
- Ready/valid protocol groups
- Safety boundaries and CDC paths
- Corner cases (potential overflow, underflow, X-propagation)

### Step 3 — RAG Retrieval (Context Augmentation)
For each module, retrieve similar assertion patterns from the knowledge base:

```python
query = f"SystemVerilog assertions for {module.name}: {module.semantic_ir.summary.one_line}"
results = hybrid_retriever.retrieve(
    query=query,
    collections=["code", "pattern"],
    top_k=5,
    fusion_method="rrf"   # Reciprocal Rank Fusion: vector + graph
)
```

Retrieved chunks provide few-shot examples of assertions for similar module types
(FIFOs, FSMs, AXI interfaces, etc.).

### Step 4 — Build Assertion Prompt
Construct a structured prompt using the `SemanticIR` + retrieved context:

```
System: You are a formal verification expert. Generate SystemVerilog Assertions (SVA)
        for the following RTL module. Use the SemanticIR and retrieved examples as context.

SemanticIR:
  Module: {module.name}
  FSMs: {ir.fsms}
  Clock Domains: {ir.clock_domains}
  Protocols: {ir.protocols}
  Safety Boundaries: {ir.safety_boundaries}
  Corner Cases: {ir.corner_cases}

Retrieved Assertion Patterns:
  {retrieved_chunks}

Generate:
1. Property assertions (assert property)
2. Cover points (cover property)
3. Assume constraints (assume property)
Label each with the design intent it verifies.
```

### Step 5 — Generate via CodeLlama
```bash
rtlrag assertions /tmp/parsed.json \
  --out ./outputs/[module_name]_assertions.sv \
  --temperature 0.2 \
  --4bit
```

### Step 6 — Optional: Invoke iverilog for Syntax Check
If the EDA MCP server is available:
```
[sub-agent] call mcp tool: iverilog_simulate
  input: { "file": "./outputs/[module_name]_assertions.sv", "mode": "syntax_check" }
```
Report any syntax errors back to the user with suggested fixes.

### Step 7 — Present Results
Show the generated assertions with a brief explanation of each property:
```
✓ Generated 8 assertions for module: fifo_ctrl
  - fifo_full_no_write:  FIFO does not accept writes when full
  - fifo_empty_no_read:  FIFO does not allow reads when empty
  - ptr_wraparound:      Read/write pointers wrap correctly at DEPTH-1
  - data_integrity:      Data read matches data written (no corruption)
  ...

Output: ./outputs/fifo_ctrl_assertions.sv
```

---

## Sub-agent Composition
This skill can be invoked as part of the `rtl_assert_pipeline` sub-agent:
```
rtl-ingest → gen-assertions → [iverilog syntax check]
```

---

## Notes for Claude
- Prefer `claude-sonnet-4-20250514` for assertion generation — quality matters here
- If the module has no `SemanticIR` (parser failure), fall back to raw module summary
- For large modules (>500 lines), chunk into sub-modules and generate assertions per sub-module
- Always present assertions grouped by verification intent (safety, liveness, protocol)
- If the user asks to "make property #N stricter", pass `--conversation-id` to maintain context
