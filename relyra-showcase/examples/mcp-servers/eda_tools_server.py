"""
Relyra AI — EDA Tools MCP Server
Exposes Yosys, OpenROAD, and iverilog as MCP tools so Claude Code sub-agents
can invoke RTL synthesis, place-and-route, and simulation as structured API calls.

This is an EXAMPLE/RECREATED file — not the production source.
"""

import subprocess
import json
import tempfile
import os
from pathlib import Path
from typing import Any

# MCP server framework (model-context-protocol)
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

server = Server("eda-tools")


# ─────────────────────────────────────────────
# Tool: yosys_parse
# ─────────────────────────────────────────────
@server.tool()
async def yosys_parse(file_path: str, top_module: str = "") -> dict[str, Any]:
    """
    Parse a Verilog/SystemVerilog file with Yosys and return the netlist
    as a JSON object (modules, cells, connections, ports).

    Args:
        file_path:   Path to .v or .sv file
        top_module:  Top-level module name (optional — Yosys auto-detects if empty)

    Returns:
        {
          "modules": { "<module_name>": { "ports": {...}, "cells": {...}, ... } },
          "yosys_version": "...",
          "warnings": [...]
        }
    """
    if not Path(file_path).exists():
        return {"error": f"File not found: {file_path}"}

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        out_path = tmp.name

    try:
        top_cmd = f"hierarchy -top {top_module}; " if top_module else ""
        script = f"read_verilog -sv {file_path}; {top_cmd}proc; write_json {out_path}"

        result = subprocess.run(
            ["yosys", "-p", script],
            capture_output=True, text=True, timeout=60
        )

        if result.returncode != 0:
            return {"error": result.stderr, "stdout": result.stdout}

        with open(out_path) as f:
            netlist = json.load(f)

        # Extract warnings from stdout
        warnings = [
            line for line in result.stdout.splitlines()
            if "Warning:" in line or "warning:" in line
        ]

        return {
            "modules": netlist.get("modules", {}),
            "yosys_version": _get_yosys_version(),
            "warnings": warnings,
            "cell_count": sum(len(m.get("cells", {})) for m in netlist.get("modules", {}).values())
        }
    finally:
        os.unlink(out_path)


# ─────────────────────────────────────────────
# Tool: yosys_synthesize
# ─────────────────────────────────────────────
@server.tool()
async def yosys_synthesize(
    file_path: str,
    top_module: str,
    liberty_file: str = "/opt/pdk/sky130/sky130_fd_sc_hd__tt_025C_1v80.lib",
    output_netlist: str = ""
) -> dict[str, Any]:
    """
    Run Yosys synthesis against SkyWater 130nm (or a provided Liberty file).
    Returns gate count, estimated area, and critical path depth.

    Args:
        file_path:       Path to RTL source (.v / .sv)
        top_module:      Top-level module to synthesize
        liberty_file:    Path to Liberty timing library (default: SKY130 HD)
        output_netlist:  Where to write the synthesized netlist (optional)

    Returns:
        {
          "gate_count": int,
          "area_estimate_um2": float,
          "logic_levels": int,
          "warnings": [...],
          "netlist_path": str | null
        }
    """
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        stats_path = tmp.name

    netlist_path = output_netlist or tempfile.mktemp(suffix="_synth.v")

    try:
        script = (
            f"read_verilog -sv {file_path}; "
            f"hierarchy -top {top_module}; "
            f"synth -top {top_module}; "
            f"dfflibmap -liberty {liberty_file}; "
            f"abc -liberty {liberty_file}; "
            f"tee -o {stats_path} stat -liberty {liberty_file}; "
            f"write_verilog {netlist_path}"
        )

        result = subprocess.run(
            ["yosys", "-p", script],
            capture_output=True, text=True, timeout=300
        )

        if result.returncode != 0:
            return {"error": result.stderr}

        stats_raw = open(stats_path).read() if Path(stats_path).exists() else ""
        parsed = _parse_yosys_stats(stats_raw)
        warnings = [l for l in result.stdout.splitlines() if "Warning:" in l]

        return {
            **parsed,
            "warnings": warnings,
            "netlist_path": netlist_path if output_netlist else None
        }
    finally:
        os.unlink(stats_path)


# ─────────────────────────────────────────────
# Tool: iverilog_simulate
# ─────────────────────────────────────────────
@server.tool()
async def iverilog_simulate(
    file_path: str,
    testbench_path: str = "",
    mode: str = "syntax_check",
    timeout_seconds: int = 30
) -> dict[str, Any]:
    """
    Run iverilog simulation or syntax check on a Verilog/SystemVerilog file.

    Args:
        file_path:        Path to RTL or assertion file (.v / .sv / .sva)
        testbench_path:   Path to testbench (required for 'simulate' mode)
        mode:             'syntax_check' | 'simulate'
        timeout_seconds:  Simulation timeout

    Returns:
        {
          "passed": bool,
          "errors": [...],
          "warnings": [...],
          "vcd_path": str | null    # only in simulate mode
        }
    """
    files = [file_path]
    if testbench_path:
        files.append(testbench_path)

    with tempfile.NamedTemporaryFile(suffix=".out", delete=False) as tmp:
        out_binary = tmp.name

    try:
        compile_result = subprocess.run(
            ["iverilog", "-g2012", "-o", out_binary, *files],
            capture_output=True, text=True, timeout=30
        )

        errors = [l for l in compile_result.stderr.splitlines() if "error:" in l.lower()]
        warnings = [l for l in compile_result.stderr.splitlines() if "warning:" in l.lower()]

        if compile_result.returncode != 0 or mode == "syntax_check":
            return {
                "passed": compile_result.returncode == 0,
                "errors": errors,
                "warnings": warnings,
                "vcd_path": None
            }

        # Simulate
        vcd_path = tempfile.mktemp(suffix=".vcd")
        sim_result = subprocess.run(
            ["vvp", out_binary, f"+vcd={vcd_path}"],
            capture_output=True, text=True, timeout=timeout_seconds
        )

        return {
            "passed": sim_result.returncode == 0 and "$finish" in sim_result.stdout,
            "errors": errors,
            "warnings": warnings,
            "stdout": sim_result.stdout[:2000],  # cap output
            "vcd_path": vcd_path if Path(vcd_path).exists() else None
        }
    finally:
        if Path(out_binary).exists():
            os.unlink(out_binary)


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def _get_yosys_version() -> str:
    try:
        r = subprocess.run(["yosys", "--version"], capture_output=True, text=True)
        return r.stdout.strip().split("\n")[0]
    except Exception:
        return "unknown"


def _parse_yosys_stats(stats_raw: str) -> dict:
    """Parse Yosys stat output for gate count, area, logic levels."""
    result = {"gate_count": 0, "area_estimate_um2": 0.0, "logic_levels": 0}
    for line in stats_raw.splitlines():
        if "Number of cells:" in line:
            result["gate_count"] = int(line.split(":")[-1].strip())
        elif "Chip area for" in line:
            result["area_estimate_um2"] = float(line.split(":")[-1].strip())
        elif "logic levels:" in line.lower():
            result["logic_levels"] = int(line.split(":")[-1].strip())
    return result


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    import asyncio
    asyncio.run(stdio_server(server))
