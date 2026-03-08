"""Check for brand mentions on external sites (placeholder)."""


def score_third_party_mentions(brand_name):
    """Score third-party/external mentions of a brand 0-100.

    Args:
        brand_name: The brand or store name to search for.

    Returns:
        dict with score and details.
    """
    # TODO: Implement using a web search API (e.g., Google Custom Search, SerpAPI)
    # to find external mentions of the brand. Steps would be:
    # 1. Search for "{brand_name} review" / "{brand_name} mentioned" etc.
    # 2. Filter out the brand's own domain from results.
    # 3. Count mentions on authoritative sites (Reddit, blogs, news, YouTube).
    # 4. Score based on quantity and authority of mention sources.

    return {
        "score": 50,  # Placeholder neutral score
        "details": {
            "note": "Placeholder — external mention checking not yet implemented",
            "brand_name": brand_name,
        },
    }
