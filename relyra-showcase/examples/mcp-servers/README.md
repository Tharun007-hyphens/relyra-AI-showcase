# EDA Tools MCP Server

Exposes **Yosys**, **OpenROAD**, and **iverilog** as MCP tools so Claude Code sub-agents
can run RTL synthesis, place-and-route, and simulation as structured, typed API calls
rather than generating fragile shell commands.

## Why an MCP server for EDA tools?

EDA CLI tools have complex, inconsistent invocation patterns:
- Yosys synthesis scripts require a specific command sequence
- OpenROAD PnR needs a TCL script with ordered pass calls
- Error parsing from stdout/stderr is non-trivial

Wrapping them as MCP tools gives Claude Code:
- **Typed inputs** — no prompt-engineering for CLI flags
- **Structured outputs** — JSON results instead of stdout scraping
- **Error handling** — proper error types, not raw stderr
- **Composability** — sub-agents can chain `yosys_parse → gen-assertions → iverilog_simulate`

## Tools

| Tool | Description |
|---|---|
| `yosys_parse` | Parse Verilog/SV → JSON netlist (modules, cells, ports, connections) |
| `yosys_synthesize` | Synthesize against SkyWater 130nm Liberty → gate count, area, logic levels |
| `iverilog_simulate` | Syntax check or simulate a Verilog/SV file (returns pass/fail + VCD path) |

## Usage in Claude Code settings.json

```json
"mcp_servers": {
  "eda-tools": {
    "type": "local",
    "command": "python",
    "args": ["mcp-servers/eda-tools/server.py"],
    "tools": ["yosys_parse", "yosys_synthesize", "iverilog_simulate"]
  }
}
```

## Example sub-agent call (from gen-assertions skill)

```
[sub-agent] → eda-tools MCP
  tool: yosys_parse
  input: { "file_path": "./rtl/fifo.sv", "top_module": "fifo_ctrl" }

  result: {
    "modules": {
      "fifo_ctrl": {
        "ports": { "clk": {...}, "wr_en": {...}, ... },
        "cells": { "DFF_X1": {...}, ... }
      }
    },
    "cell_count": 47,
    "warnings": []
  }
```
