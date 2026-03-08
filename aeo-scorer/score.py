"""AEO Scorer — orchestrator. Crawls stores and scores them across 6 dimensions."""

import argparse
import asyncio
import json
import os
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from crawl4ai import AsyncWebCrawler

from crawlability import score_crawlability
from content_structure import analyze_structure
from schema_markup import score_schema_markup
from url_and_recency import score_url_and_recency
from third_party_mentions import score_third_party_mentions
from llms_txt import score_llms_txt
from llm_ranking import rank_stores

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


async def crawl_site(url):
    """Crawl a single URL with Crawl4AI. Returns (html, markdown)."""
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url=url)
        return result.html, result.markdown


async def discover_subpages(base_url, html):
    """Find internal links and crawl key subpages. Returns list of (html, markdown)."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    parsed = urlparse(base_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    seen = {base_url}
    subpages = []

    for a in soup.find_all("a", href=True):
        href = a["href"]
        # Resolve relative URLs
        if href.startswith("/"):
            href = base + href
        elif not href.startswith("http"):
            href = base + "/" + href
        # Only follow same-domain, skip anchors/external
        if urlparse(href).netloc != parsed.netloc:
            continue
        if href in seen or "#" in href:
            continue
        seen.add(href)
        subpages.append(href)
        if len(subpages) >= 10:  # cap at 10 subpages
            break

    results = []
    if subpages:
        async with AsyncWebCrawler() as crawler:
            for sub_url in subpages:
                try:
                    result = await crawler.arun(url=sub_url)
                    results.append((sub_url, result.html, result.markdown))
                except Exception:
                    pass
    return results


def score_site(url, all_pages):
    """Run all 6 scoring modules across all crawled pages, take best per dimension."""
    base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
    netloc = urlparse(url).netloc.replace("www.", "")
    # Strip port for localhost, otherwise take domain name
    brand_name = netloc.split(":")[0].split(".")[0]
    # For localhost/IP, try to extract brand from page title
    if brand_name in ("localhost", "127") and all_pages:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(all_pages[0][1], "html.parser")
        if soup.title and soup.title.string:
            # Take first part of title (e.g. "HeroThreads — ..." -> "HeroThreads")
            brand_name = soup.title.string.split("—")[0].split("-")[0].split("|")[0].strip()

    # Score each page
    page_scores = []
    for page_url, html, markdown in all_pages:
        page_scores.append({
            "crawlability": score_crawlability(page_url, html),
            "content_structure": analyze_structure(markdown),
            "schema_markup": score_schema_markup(html, page_url),
            "url_and_recency": score_url_and_recency(page_url, html),
        })

    # For each dimension, take the best score across all pages
    def best(dim):
        scores = [p[dim] for p in page_scores]
        return max(scores, key=lambda s: s["score"]) if scores else {"score": 0, "details": {}}

    # Aggregate: average content_structure, best for schema/url, first page for crawlability
    def avg(dim):
        scores = [p[dim]["score"] for p in page_scores]
        avg_score = round(sum(scores) / len(scores)) if scores else 0
        return {"score": avg_score, "details": {"avg_across_pages": len(scores)}}

    return {
        "url": url,
        "brand": brand_name,
        "pages_crawled": len(all_pages),
        "scores": {
            "crawlability": page_scores[0]["crawlability"] if page_scores else {"score": 0, "details": {}},
            "content_structure": avg("content_structure"),
            "schema_markup": best("schema_markup"),
            "url_and_recency": best("url_and_recency"),
            "third_party_mentions": score_third_party_mentions(brand_name),
            "llms_txt": score_llms_txt(base_url),
        },
    }


def compute_overall(scorecard):
    """Compute weighted overall score from individual module scores."""
    weights = {
        "crawlability": 0.20,
        "content_structure": 0.25,
        "schema_markup": 0.15,
        "url_and_recency": 0.15,
        "third_party_mentions": 0.10,
        "llms_txt": 0.15,
    }
    total = sum(
        scorecard["scores"][k]["score"] * w for k, w in weights.items()
    )
    scorecard["overall_score"] = round(total, 1)
    return scorecard


async def main():
    parser = argparse.ArgumentParser(description="AEO Scorer for Shopify stores")
    parser.add_argument("niche", help="Niche keyword (e.g., 'superhero clothing')")
    parser.add_argument("--urls", nargs="*", help="Store URLs to score")
    args = parser.parse_args()

    urls = args.urls
    if not urls:
        print("No URLs to score. Use --urls to provide store URLs.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    results = []

    for url in urls:
        print(f"\nCrawling {url}...")
        try:
            html, markdown = await crawl_site(url)
            all_pages = [(url, html, markdown)]
            # Discover and crawl subpages
            subpages = await discover_subpages(url, html)
            all_pages.extend(subpages)
            print(f"  Crawled {len(all_pages)} pages")
            scorecard = score_site(url, all_pages)
            scorecard = compute_overall(scorecard)
            # Stash combined markdown for LLM ranking
            scorecard["_markdown"] = "\n\n".join(md for _, _, md in all_pages)
            results.append(scorecard)
            print(f"  Overall: {scorecard['overall_score']}/100")
        except Exception as e:
            print(f"  Error: {e}")
            results.append({"url": url, "error": str(e)})

    # --- LLM Ranking: the real test ---
    print(f"\n{'='*60}")
    print("Running LLM ranking (asking AI to rank all stores)...")
    print(f"{'='*60}")

    store_contents = []
    for r in results:
        if "error" in r:
            continue
        store_contents.append({
            "brand": r["brand"],
            "url": r["url"],
            "markdown": r.get("_markdown", ""),
        })

    llm_results = rank_stores(args.niche, store_contents)

    # Attach LLM scores to results
    for r in results:
        if "error" in r:
            continue
        def brand_match(llm_brand, our_brand):
            a, b = llm_brand.lower(), our_brand.lower()
            return a == b or a in b or b in a
        match = next((a for a in llm_results["aggregate"] if brand_match(a["brand"], r["brand"])), None)
        if match:
            r["llm_ranking"] = match
            # LLM score IS the overall score now
            r["overall_score"] = match["llm_score"]

    # Rank by LLM score
    results.sort(key=lambda r: r.get("overall_score", 0), reverse=True)

    # Clean up internal fields
    for r in results:
        r.pop("_markdown", None)

    output = {
        "niche": args.niche,
        "results": results,
        "llm_ranking_detail": llm_results,
    }

    output_path = os.path.join(OUTPUT_DIR, "scores.json")
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nScores written to {output_path}")

    # Print ranking table
    print(f"\n{'='*60}")
    print(f"{'Rank':<6}{'Brand':<20}{'LLM Score':<12}{'Avg Rank':<12}{'Cited %':<10}")
    print(f"{'='*60}")
    for i, r in enumerate(results, 1):
        if "error" not in r and "llm_ranking" in r:
            lr = r["llm_ranking"]
            print(f"{i:<6}{r['brand']:<20}{lr['llm_score']:<12}{lr['avg_rank']:<12}{lr['citation_rate']}%")


if __name__ == "__main__":
    asyncio.run(main())
