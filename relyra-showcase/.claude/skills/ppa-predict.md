# Skill: `/ppa` — Power, Performance & Area Prediction

## Purpose
Predicts PPA (Power, Performance, Area) metrics for an RTL design **without running
a full synthesis flow**. Uses the multimodal ML model (GNN + MLP encoders + fusion layer)
trained on OpenROAD + SkyWater 130nm ground truth data.

Cuts design-space exploration time from hours (synthesis) to seconds (model inference).

---

## Trigger

```
/ppa [file]
/ppa ./rtl/alu.sv
/ppa ./rtl/alu.sv --target-freq 500MHz
/ppa ./rtl/alu.sv --compare ./rtl/alu_v2.sv    # compare two designs
```

---

## What Claude Does

### Step 1 — Parse RTL → Graph Features
```bash
rtlrag parse [file] --out /tmp/parsed.json
```
Then convert to a PyTorch Geometric graph:
```bash
python ppa_predictor/preprocess/rtl_to_graph.py \
  --input /tmp/parsed.json \
  --out /tmp/design_graph.pt
```

The graph encodes:
- **Nodes**: gates/cells (from Yosys netlist or Tree-sitter AST)
- **Node features**: cell type, fanin/fanout, timing path membership
- **Edges**: signal connections (combinational + sequential)

### Step 2 — Extract Tabular Features
Extract design-level parameters as a feature vector:
```
[module_count, signal_count, always_block_count, fsm_count,
 clock_domain_count, port_width_sum, instance_depth_max,
 combinational_depth_estimate, reset_type_encoded, ...]
```

### Step 3 — Run PPA Predictor Inference
```bash
python ppa_predictor/infer/predictor.py \
  --graph /tmp/design_graph.pt \
  --tabular /tmp/tabular_features.json \
  --target-freq 500 \
  --out /tmp/ppa_result.json
```

The model runs:
1. `GraphEncoder` (GAT, 3 layers, 128-dim) on the netlist graph
2. `TabularEncoder` (MLP, [64, 128] hidden dims) on design parameters
3. Multimodal fusion layer (learned attention over modality embeddings)
4. Three output heads: `PowerHead`, `FreqHead`, `AreaHead`

### Step 4 — Format & Present Results

```
PPA Prediction — alu.sv  (SkyWater 130nm, 500 MHz target)
──────────────────────────────────────────────────────────
  Dynamic Power:   12.4 mW   (±8%)
  Leakage Power:    0.3 mW   (±5%)
  Critical Path:    1.9 ns   → max freq ≈ 526 MHz  ✓ meets target
  Cell Area:      1,840 µm²

  Confidence: HIGH (design similar to 47 training examples)

  ⚠ Warning: 3 signals flagged as potential timing bottlenecks
    → adder_carry_chain (14-bit combinational path)
    → mux_sel_decode
    → pipeline_reg_stage2

  Suggestion: Register the carry chain to improve timing slack.
──────────────────────────────────────────────────────────
Model: ppa_predictor v0.3 | GCN encoder | Trained on 2,400 OpenROAD runs
```

### Step 5 — Optional Comparison Mode
If `--compare` is passed, run inference on both files and show a diff table:

```
                  alu.sv      alu_v2.sv    Delta
  Dynamic Power   12.4 mW     10.1 mW      -18.5%  ✓
  Critical Path    1.9 ns      1.6 ns      -15.8%  ✓
  Cell Area      1,840 µm²   2,100 µm²    +14.1%  ↑
```

---

## Notes for Claude
- This is a prediction, not ground truth — always remind the user to run synthesis for tapeout decisions
- If prediction confidence is LOW (<40% similar training examples), suggest running Yosys synthesis via `/synth` for a more accurate estimate
- For clock frequency targets, convert GHz → ns for the model input
- Use `claude-haiku-4-5-20251001` for the formatting/summary step (cost saving)
