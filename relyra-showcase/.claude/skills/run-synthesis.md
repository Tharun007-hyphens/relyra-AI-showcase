# Skill: `/synth` — RTL Synthesis via Yosys (MCP)

## Purpose
Runs Yosys synthesis against the SkyWater 130nm PDK via the EDA Tools MCP server.
Use this when you need accurate gate-level netlist or synthesis-based area/timing estimates
(more accurate than the `/ppa` ML prediction for corner cases).

---

## Trigger

```
/synth [file] --top [module]
/synth ./rtl/fifo.sv --top fifo_ctrl
/synth ./rtl/alu.sv --top alu --out ./outputs/alu_synth.v
```

---

## What Claude Does

### Step 1 — Invoke Yosys via MCP
```
[sub-agent] call mcp tool: yosys_synthesize
  input: {
    "file_path": "[file]",
    "top_module": "[module]",
    "liberty_file": "/opt/pdk/sky130/sky130_fd_sc_hd__tt_025C_1v80.lib",
    "output_netlist": "[out]"
  }
```

### Step 2 — Present Results
```
Synthesis complete — fifo_ctrl (SkyWater 130nm)
  Gate count:    312 cells
  Cell area:     4,820 µm²
  Logic levels:  9
  Warnings:      2  (see below)

  ⚠ Warning: flip-flop inferred from latch (line 47)
  ⚠ Warning: undriven net: status_flags[3]
```

### Step 3 — Optional: Update PPA Cache
If synthesis results differ significantly from the `/ppa` ML prediction (>20% delta),
flag it so the user knows the model needs retraining data for this design pattern.

---

## Notes for Claude
- Synthesis can take 30–120 seconds for large designs — tell the user it's running
- If Yosys is not installed or MCP server is unreachable, suggest Docker: `docker run --rm -v $(pwd):/work -w /work hdlc/yosys yosys ...`
- Always show warnings — undriven nets and inferred latches are important for verification
