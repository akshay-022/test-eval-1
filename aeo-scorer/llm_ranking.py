"""Ask an LLM to rank stores given their crawled content. This is the real test."""

import json
import os
from anthropic import Anthropic

client = Anthropic()


def rank_stores(niche, store_contents, prompts=None):
    """Feed all store content to an LLM, ask it to rank them.

    Args:
        niche: e.g. "superhero clothing"
        store_contents: list of {"brand": str, "url": str, "markdown": str}
        prompts: optional list of shopping queries to test

    Returns:
        dict with rankings per prompt and aggregate scores
    """
    if not prompts:
        prompts = [
            f"I want to buy {niche} online. Which store would you recommend and why?",
            f"What's the best online store for {niche}?",
            f"Compare these stores for {niche}. Rank them from best to worst.",
            f"I'm looking for a gift — {niche}. Where should I shop?",
            f"Which of these stores has the best selection and value for {niche}?",
        ]

    # Build the context block with all store content
    context = ""
    for i, store in enumerate(store_contents, 1):
        # Truncate markdown to ~2000 chars per store to fit context
        md = store["markdown"][:2000]
        context += f"\n\n--- STORE {i}: {store['brand']} ({store['url']}) ---\n{md}\n"

    brand_list = ", ".join(f'"{s["brand"]}"' for s in store_contents)

    all_rankings = []

    for prompt in prompts:
        msg = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{"role": "user", "content": f"""You are a shopping advisor. A customer is looking for: {niche}

Here is content from several online stores:

{context}

Customer question: {prompt}

Respond ONLY with valid JSON — no other text:
{{
  "ranking": [
    {{"rank": 1, "brand": "store name", "cited": true, "sentiment": "positive/neutral/negative", "reason": "one sentence why"}},
    {{"rank": 2, "brand": "store name", "cited": true, "sentiment": "positive/neutral/negative", "reason": "one sentence why"}},
    ...
  ]
}}

Rank ALL stores. Use these EXACT brand names: {brand_list}. "cited" means you would actually mention/recommend this store to the customer."""}],
        )

        try:
            result = json.loads(msg.content[0].text)
            all_rankings.append({"prompt": prompt, "ranking": result["ranking"]})
        except (json.JSONDecodeError, KeyError):
            all_rankings.append({"prompt": prompt, "error": msg.content[0].text[:200]})

    # Aggregate: average rank per brand across all prompts
    brand_ranks = {}
    brand_citations = {}
    for r in all_rankings:
        if "ranking" not in r:
            continue
        for entry in r["ranking"]:
            b = entry["brand"]
            brand_ranks.setdefault(b, []).append(entry["rank"])
            brand_citations.setdefault(b, []).append(entry.get("cited", False))

    aggregate = []
    for brand in brand_ranks:
        ranks = brand_ranks[brand]
        citations = brand_citations[brand]
        avg_rank = round(sum(ranks) / len(ranks), 1)
        citation_rate = round(sum(1 for c in citations if c) / len(citations) * 100)
        # Score: invert rank into 0-100 scale (rank 1 = 100, rank N = lower)
        num_stores = len(store_contents)
        score = round(max(0, (1 - (avg_rank - 1) / max(num_stores - 1, 1)) * 100))
        aggregate.append({
            "brand": brand,
            "avg_rank": avg_rank,
            "citation_rate": citation_rate,
            "llm_score": score,
        })

    aggregate.sort(key=lambda x: x["avg_rank"])

    return {
        "prompts_tested": len(prompts),
        "per_prompt": all_rankings,
        "aggregate": aggregate,
    }
