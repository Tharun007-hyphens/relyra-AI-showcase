"""
Relyra AI — Claude Code Hooks
Pre-skill and post-skill hooks for token budget tracking, result caching,
and prompt caching governance.

This is an EXAMPLE/RECREATED file — not the production source.
"""

import hashlib
import json
import os
import time
from pathlib import Path

# ─────────────────────────────────────────────
# Pre-skill hook
# Called before any Claude Code skill executes
# ─────────────────────────────────────────────

def pre_skill(context: dict) -> dict:
    """
    Runs before every skill invocation.

    Checks:
    1. Token budget — warn or block if approaching session limit
    2. Cache hit — if this exact skill + inputs was run recently, return cached result
    3. Model routing — downgrade to Haiku for simple/cheap skills

    Args:
        context: {
          "skill_name": str,
          "inputs": dict,
          "session_tokens_used": int,
          "config": dict
        }

    Returns:
        Modified context dict. Set "skip_execution": True + "cached_result" to short-circuit.
    """
    skill_name = context["skill_name"]
    inputs = context["inputs"]
    tokens_used = context.get("session_tokens_used", 0)
    config = context.get("config", {})

    max_tokens = config.get("cost_governance", {}).get("max_tokens_per_session", 200000)
    warn_at = config.get("cost_governance", {}).get("warn_at_tokens", 150000)

    # ── 1. Token budget check ──
    if tokens_used >= max_tokens:
        return {
            **context,
            "skip_execution": True,
            "error": f"Session token budget exhausted ({tokens_used:,}/{max_tokens:,}). "
                     f"Start a new session or increase max_tokens_per_session in settings.json."
        }

    if tokens_used >= warn_at:
        print(f"⚠ Token budget warning: {tokens_used:,}/{max_tokens:,} tokens used this session.")

    # ── 2. Cache check ──
    cache_enabled = config.get("cost_governance", {}).get("enable_prompt_caching", True)
    cache_ttl = config.get("cost_governance", {}).get("cache_ttl_seconds", 3600)

    if cache_enabled:
        cache_key = _compute_cache_key(skill_name, inputs)
        cached = _load_cache(cache_key, ttl=cache_ttl)
        if cached:
            print(f"✓ Cache hit for /{skill_name} (key: {cache_key[:12]}…)")
            return {
                **context,
                "skip_execution": True,
                "cached_result": cached["result"],
                "cache_hit": True,
                "tokens_saved": cached.get("tokens_used", 0)
            }

    # ── 3. Model routing ──
    routing = config.get("cost_governance", {}).get("model_routing", {})
    if skill_name in routing:
        context["override_model"] = routing[skill_name]

    return context


# ─────────────────────────────────────────────
# Post-skill hook
# Called after any Claude Code skill completes
# ─────────────────────────────────────────────

def post_skill(context: dict) -> dict:
    """
    Runs after every skill invocation.

    Actions:
    1. Store result in cache (keyed on skill + input hash)
    2. Log token usage to session ledger
    3. Emit a cost summary line

    Args:
        context: {
          "skill_name": str,
          "inputs": dict,
          "result": any,
          "tokens_used_this_call": int,
          "session_tokens_used": int,
          "config": dict
        }
    """
    skill_name = context["skill_name"]
    inputs = context["inputs"]
    result = context.get("result")
    tokens_this_call = context.get("tokens_used_this_call", 0)
    tokens_total = context.get("session_tokens_used", 0)
    config = context.get("config", {})

    # ── 1. Cache result ──
    cache_enabled = config.get("cost_governance", {}).get("enable_prompt_caching", True)
    if cache_enabled and result and not context.get("error"):
        cache_key = _compute_cache_key(skill_name, inputs)
        _save_cache(cache_key, result, tokens_used=tokens_this_call)

    # ── 2. Log to session ledger ──
    _append_ledger({
        "timestamp": time.time(),
        "skill": skill_name,
        "tokens_this_call": tokens_this_call,
        "tokens_session_total": tokens_total,
        "model": context.get("model_used", "unknown"),
        "cache_hit": context.get("cache_hit", False)
    })

    # ── 3. Cost summary ──
    # Rough estimate: $3/M tokens (Sonnet), $0.25/M tokens (Haiku)
    model = context.get("model_used", "")
    rate = 0.000003 if "sonnet" in model else 0.00000025
    cost_this_call = tokens_this_call * rate
    print(f"  tokens: {tokens_this_call:,} | est. cost: ${cost_this_call:.4f} | session total: {tokens_total:,}")

    return context


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

CACHE_DIR = Path(".claude/cache")
LEDGER_PATH = Path(".claude/token_ledger.jsonl")


def _compute_cache_key(skill_name: str, inputs: dict) -> str:
    """SHA-256 of skill name + sorted JSON of inputs."""
    payload = json.dumps({"skill": skill_name, "inputs": inputs}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _load_cache(key: str, ttl: int) -> dict | None:
    path = CACHE_DIR / f"{key}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    if time.time() - data["saved_at"] > ttl:
        path.unlink()  # expired
        return None
    return data


def _save_cache(key: str, result: any, tokens_used: int = 0):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{key}.json"
    path.write_text(json.dumps({
        "saved_at": time.time(),
        "result": result,
        "tokens_used": tokens_used
    }))


def _append_ledger(entry: dict):
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER_PATH, "a") as f:
        f.write(json.dumps(entry) + "\n")
