"""Audit a store: pull data + run all 6 AEO scorers."""

import sys
import os
import asyncio
import requests

# Allow importing from sibling packages
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "aeo-scorer"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shopify-integration"))

from crawlability import score_crawlability
from content_structure import analyze_structure
from schema_markup import score_schema_markup
from url_and_recency import score_url_and_recency
from third_party_mentions import score_third_party_mentions
from llms_txt import score_llms_txt
from crawl4ai import AsyncWebCrawler


def fetch_store_data_shopify(token):
    """Pull store data via shopify-integration."""
    from read_store import read_full_state
    return read_full_state()


def fetch_store_data_local(store_url):
    """Minimal store data for local mock mode."""
    return {"products": [], "themes": [], "metafields": [], "mode": "local"}


async def _crawl(url):
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url=url)
        return result.html, result.markdown


def run_scores(store_url):
    """Run all 6 AEO scorer dimensions on a URL."""
    html, markdown = asyncio.run(_crawl(store_url))

    scores = {
        "crawlability": score_crawlability(store_url, html),
        "content_structure": analyze_structure(markdown),
        "schema_markup": score_schema_markup(html, store_url),
        "url_and_recency": score_url_and_recency(store_url, html),
        "third_party_mentions": score_third_party_mentions(
            store_url.split("//")[-1].split(".")[0]
        ),
        "llms_txt": score_llms_txt(store_url),
    }

    weights = {
        "crawlability": 0.20,
        "content_structure": 0.25,
        "schema_markup": 0.15,
        "url_and_recency": 0.15,
        "third_party_mentions": 0.10,
        "llms_txt": 0.15,
    }
    overall = sum(scores[k]["score"] * weights[k] for k in weights)

    return {
        "overall": round(overall, 1),
        **{k: v["score"] for k, v in scores.items()},
        "details": {k: v.get("details", {}) for k, v in scores.items()},
    }


def audit(store_url, token=None, mode="shopify"):
    """Full audit. Returns (scores, store_data).

    mode: "shopify" uses real Shopify API, "local" skips API calls.
    """
    if mode == "shopify" and token:
        store_data = fetch_store_data_shopify(token)
    else:
        store_data = fetch_store_data_local(store_url)

    scores = run_scores(store_url)
    return scores, store_data


if __name__ == "__main__":
    import json
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    mode = sys.argv[2] if len(sys.argv) > 2 else "local"
    scores, _ = audit(url, mode=mode)
    print(json.dumps(scores, indent=2))
