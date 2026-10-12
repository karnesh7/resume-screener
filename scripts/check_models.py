#!/usr/bin/env python3
"""
scripts/check_models.py — Gemini Model Discovery & Health Check Tool

Queries the live Google Gemini API for available models, tests their latency
and real-time availability, and optionally updates fallback chains in `src/llm_scorer.py`.

Usage:
  python scripts/check_models.py               # Inspect all models & test health
  python scripts/check_models.py --apply       # Update fallback chains in src/llm_scorer.py
  python scripts/check_models.py --help        # Show help options
"""

import os
import sys
import time
import re
import argparse
from typing import List, Dict, Tuple
from dotenv import load_dotenv

# Fix Windows console UTF-8 encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

load_dotenv(os.path.join(REPO_ROOT, ".env"))

EXCLUDE_KEYWORDS = [
    "embedding",
    "image",
    "tts",
    "audio",
    "transcribe",
    "computer-use",
    "live",
    "robotics",
    "banana",
    "lyria",
]


def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] GEMINI_API_KEY not found in environment or .env file!")
        sys.exit(1)
    from google import genai
    return genai.Client(api_key=api_key)


def discover_candidate_models(client) -> List[str]:
    """Query Google API for all Gemini text generation models."""
    candidates = []
    try:
        models = list(client.models.list())
        for m in models:
            name = m.name.replace("models/", "")
            actions = getattr(m, "supported_actions", []) or []
            if "generateContent" not in actions:
                continue
            if not name.startswith("gemini"):
                continue
            if any(kw in name for kw in EXCLUDE_KEYWORDS):
                continue
            candidates.append(name)
    except Exception as e:
        print(f"[ERROR] Failed to list models from Gemini API: {e}")
        sys.exit(1)

    return sorted(list(set(candidates)))


def ping_model(client, model_name: str) -> Tuple[bool, float, str]:
    """Send a minimal test prompt to measure latency and verify availability."""
    t0 = time.perf_counter()
    try:
        res = client.models.generate_content(
            model=model_name,
            contents="ping",
        )
        latency_ms = (time.perf_counter() - t0) * 1000
        text = getattr(res, "text", "") or ""
        return True, latency_ms, "ONLINE"
    except Exception as e:
        latency_ms = (time.perf_counter() - t0) * 1000
        err_str = str(e)
        if "503" in err_str or "UNAVAILABLE" in err_str:
            return False, latency_ms, "503 High Demand"
        elif "404" in err_str or "NOT_FOUND" in err_str:
            return False, latency_ms, "404 Unavailable"
        elif "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
            return False, latency_ms, "429 Rate Limit"
        else:
            return False, latency_ms, f"ERR: {err_str[:25]}"


def categorize_models(tested_results: List[Dict]) -> Tuple[List[str], List[str]]:
    """Group verified healthy models into Stage 1 (Extraction) and Stage 2 (Reasoning)."""
    healthy = [r for r in tested_results if r["status"] == "ONLINE"]

    # Sort by latency
    healthy_by_speed = sorted(healthy, key=lambda x: x["latency_ms"])

    # Stage 1 prefers lightweight, fast models (lite or sub-1500ms flash)
    stage1 = []
    for r in healthy_by_speed:
        name = r["name"]
        if "lite" in name:
            stage1.append(name)
    # Add other fast flashes
    for r in healthy_by_speed:
        name = r["name"]
        if name not in stage1 and "flash" in name and "pro" not in name:
            stage1.append(name)

    # Stage 2 prefers high reasoning (pro and flash)
    stage2 = []
    # Prioritize 3.x / 2.5 flash and pro models
    priority_order = [
        "gemini-3.6-flash",
        "gemini-2.5-flash",
        "gemini-3.1-pro-preview",
        "gemini-3.5-flash",
        "gemini-3.7-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
    ]
    for p in priority_order:
        match = next((r["name"] for r in healthy if r["name"] == p), None)
        if match and match not in stage2:
            stage2.append(match)

    for r in healthy:
        if r["name"] not in stage2:
            stage2.append(r["name"])

    return stage1, stage2


def update_scorer_file(stage1_fallbacks: List[str], stage2_fallbacks: List[str]):
    """Update fallback chains in src/llm_scorer.py."""
    scorer_path = os.path.join(REPO_ROOT, "src", "llm_scorer.py")
    if not os.path.exists(scorer_path):
        print(f"[ERROR] Could not find {scorer_path}")
        return False

    with open(scorer_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Format new fallback lists
    s1_str = "EXTRACTION_FALLBACKS = [\n" + "".join(f'    "{m}",\n' for m in stage1_fallbacks) + "]"
    s2_str = "EVALUATION_FALLBACKS = [\n" + "".join(f'    "{m}",\n' for m in stage2_fallbacks) + "]"

    # Replace EXTRACTION_FALLBACKS
    new_content = re.sub(
        r"EXTRACTION_FALLBACKS = \[[^\]]*\]",
        s1_str,
        content
    )
    # Replace EVALUATION_FALLBACKS
    new_content = re.sub(
        r"EVALUATION_FALLBACKS = \[[^\]]*\]",
        s2_str,
        new_content
    )

    with open(scorer_path, "w", encoding="utf-8") as f:
        f.write(new_content)

    print(f"[SUCCESS] Updated fallback chains in {scorer_path}!")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Check available Gemini models, test health/latency, and update fallbacks."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Update fallback chains in src/llm_scorer.py with healthy models.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Ping all discovered models including previews and experimental versions.",
    )
    args = parser.parse_args()

    print("=" * 72)
    print("🔍 GEMINI LIVE MODEL DISCOVERY & HEALTH CHECK")
    print("=" * 72)

    client = get_gemini_client()
    print("Querying Google GenAI API for available models...")
    candidates = discover_candidate_models(client)

    if not candidates:
        print("[WARNING] No eligible text generation models found.")
        return

    print(f"Found {len(candidates)} candidate text/reasoning models. Pinging live status...\n")

    results = []
    print(f"{'Model Name':<34} | {'Status':<18} | {'Latency':<10}")
    print("-" * 72)

    for model in candidates:
        ok, latency, status_msg = ping_model(client, model)
        results.append({
            "name": model,
            "ok": ok,
            "latency_ms": latency,
            "status": status_msg
        })
        status_display = f"✅ {status_msg}" if ok else f"⚠️  {status_msg}"
        lat_display = f"{latency:6.1f} ms" if ok else f"{latency:6.1f} ms"
        print(f"{model:<34} | {status_display:<18} | {lat_display:<10}")

    print("-" * 72)

    online_models = [r for r in results if r["ok"]]
    offline_models = [r for r in results if not r["ok"]]

    print(f"\n📊 Summary: {len(online_models)} Online, {len(offline_models)} Unavailable/Limited")

    stage1_recs, stage2_recs = categorize_models(results)

    print("\n🎯 Recommended Configuration:")
    print(f"  • Stage 1 (Extraction Fallbacks): {', '.join(stage1_recs[:5])}")
    print(f"  • Stage 2 (Evaluation Fallbacks): {', '.join(stage2_recs[:5])}")

    if args.apply:
        print("\nApplying updates to src/llm_scorer.py...")
        update_scorer_file(stage1_recs[:5], stage2_recs[:5])
    else:
        print("\n💡 Run with '--apply' to update fallback chains in 'src/llm_scorer.py':")
        print("   python scripts/check_models.py --apply")


if __name__ == "__main__":
    main()
