"""Main loop: audit -> LLM pick fix -> apply -> re-score -> log."""

import argparse
import json
import os
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
from anthropic import Anthropic

from audit import audit, run_scores
from apply import apply_fix

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

LOGS_DIR = os.path.join(os.path.dirname(__file__), "logs")
LOGS_FILE = os.path.join(LOGS_DIR, "iterations.json")

client = Anthropic()


def ask_llm_for_fix(scores, store_data, niche_keyword, mode):
    """Ask the LLM for the single highest-impact fix."""
    mode_context = ""
    if mode == "local":
        mode_context = """
Target files are in a local shop/ directory with: index.html, products/batman-tee.html,
products/spiderman-hoodie.html, products/wonderwoman-jacket.html, about.html, faq.html,
robots.txt, style.css. Use "target_file" param to specify which file to edit."""
    else:
        mode_context = f"""
This is a live Shopify store. Products: {json.dumps([p.get('title','') for p in store_data.get('products', [])])}
Pages: {json.dumps([p.get('title','') for p in store_data.get('pages', [])])}"""

    prompt = f"""You are an AEO (Answer Engine Optimization) expert.

Niche: {niche_keyword}
Mode: {mode}
Current scores: {json.dumps(scores)}
{mode_context}

What single fix would have the highest impact? Pick the LOWEST scoring dimension first.

Respond ONLY with valid JSON (no markdown):
{{
  "fix_type": "schema" | "robots" | "llms_txt" | "content",
  "description": "short description",
  "params": {{ ... }},
  "expected_impact_dimension": "dimension name",
  "next_recommended_fix": "what to do next"
}}

For schema fixes, include the full JSON-LD in params.schema_json.
For llms_txt, include the full content in params.content.
For robots, no params needed.
For content, include target_file (local) or product_id/page_id (shopify) and new_content."""

    msg = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    # Strip markdown fences if present
    text = msg.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def compute_delta(before, after):
    return {k: round(after[k] - before[k], 1) for k in before
            if k != "details" and after.get(k, 0) != before[k]}


def load_log():
    if os.path.exists(LOGS_FILE):
        with open(LOGS_FILE) as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        # Handle dashboard sample format
        if isinstance(data, dict) and "iterations" in data:
            return data["iterations"]
    return []


def save_log(entries):
    os.makedirs(LOGS_DIR, exist_ok=True)
    with open(LOGS_FILE, "w") as f:
        json.dump(entries, f, indent=2)


def run(store_url, niche_keyword, mode="shopify", token=None, target_score=80, max_iterations=10):
    """Main iterative fix loop."""
    log = load_log()
    scores_after = None

    for i in range(1, max_iterations + 1):
        print(f"\n{'='*50}")
        print(f"Iteration {i}/{max_iterations} ({mode} mode)")
        print(f"{'='*50}")

        scores_before, store_data = audit(store_url, token=token, mode=mode)
        print(f"Current scores: overall={scores_before['overall']}")
        for k, v in scores_before.items():
            if k not in ("overall", "details"):
                print(f"  {k}: {v}")

        if scores_before["overall"] >= target_score:
            print(f"Target score {target_score} reached!")
            break

        fix = ask_llm_for_fix(scores_before, store_data, niche_keyword, mode)
        print(f"LLM recommends: {fix['description']}")

        result = apply_fix(store_url, token, fix, mode=mode)
        print(f"Applied: {result}")

        if mode == "shopify":
            print("Waiting 5s for Shopify CDN to update...")
            time.sleep(5)

        scores_after = run_scores(store_url)
        delta = compute_delta(scores_before, scores_after)
        print(f"Delta: {delta}")

        biggest_dim = max(delta, key=lambda k: abs(delta[k])) if delta else "none"
        entry = {
            "iteration": i,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "fix_applied": fix["description"],
            "fix_type": fix["fix_type"],
            "mode": mode,
            "scores_before": {k: v for k, v in scores_before.items() if k != "details"},
            "scores_after": {k: v for k, v in scores_after.items() if k != "details"},
            "delta": delta,
            "biggest_impact_dimension": biggest_dim,
            "next_recommended_fix": fix.get("next_recommended_fix", ""),
        }
        log.append(entry)
        save_log(log)

    final = scores_after or scores_before
    print(f"\nDone. Final score: {final['overall']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AEO Fixer — iterative optimization")
    parser.add_argument("store_url", help="URL to optimize (e.g. http://localhost:8000 or https://mystore.myshopify.com)")
    parser.add_argument("niche", help="Target niche keyword")
    parser.add_argument("--mode", choices=["shopify", "local"], default="local",
                        help="'shopify' for live store, 'local' for shop/ files (default: local)")
    parser.add_argument("--target-score", type=int, default=80)
    parser.add_argument("--max-iterations", type=int, default=5)
    args = parser.parse_args()

    token = os.getenv("SHOPIFY_ACCESS_TOKEN") if args.mode == "shopify" else None
    run(args.store_url, args.niche, mode=args.mode, token=token,
        target_score=args.target_score, max_iterations=args.max_iterations)
