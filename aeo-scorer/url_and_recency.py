"""Evaluate URL slug quality and content recency signals."""

import re
from urllib.parse import urlparse
from bs4 import BeautifulSoup


def score_url_slug(url):
    """Check if URL slug is descriptive and clean."""
    path = urlparse(url).path.strip("/")
    if not path:
        return {"quality": "homepage", "penalty": 0}

    slug = path.split("/")[-1]
    penalties = 0
    notes = []

    # Random-looking IDs (long hex or numeric strings)
    if re.search(r"[a-f0-9]{12,}", slug) or re.search(r"^\d{6,}$", slug):
        penalties += 25
        notes.append("slug_looks_random")

    # Too short / non-descriptive
    if len(slug) < 4 and slug not in ("faq", "blog", "help"):
        penalties += 10
        notes.append("slug_too_short")

    # Uses underscores instead of hyphens
    if "_" in slug:
        penalties += 5
        notes.append("underscores_in_slug")

    # Excessive path depth
    if path.count("/") > 4:
        penalties += 10
        notes.append("deep_url_path")

    return {"quality": "clean" if penalties == 0 else "issues", "penalty": penalties, "notes": notes}


def check_recency_signals(html):
    """Look for date/year signals in title, meta, content."""
    soup = BeautifulSoup(html, "html.parser")
    current_year = "2026"
    prev_year = "2025"

    title = soup.title.string if soup.title else ""
    meta_desc = ""
    meta_tag = soup.find("meta", attrs={"name": "description"})
    if meta_tag:
        meta_desc = meta_tag.get("content", "")

    text_to_check = f"{title} {meta_desc}"
    has_recent_year = current_year in text_to_check or prev_year in text_to_check

    # Check for date meta tags
    date_metas = soup.find_all("meta", attrs={"property": re.compile(r"date|modified|published")})
    has_date_meta = len(date_metas) > 0

    return {"has_recent_year_in_title_meta": has_recent_year, "has_date_meta": has_date_meta}


def score_url_and_recency(url, html):
    """Score URL quality + recency signals 0-100."""
    slug = score_url_slug(url)
    recency = check_recency_signals(html)

    score = 100
    score -= slug["penalty"]
    if not recency["has_recent_year_in_title_meta"]:
        score -= 15
    if not recency["has_date_meta"]:
        score -= 10

    score = max(0, min(100, score))
    return {
        "score": score,
        "details": {"url_slug": slug, "recency": recency},
    }
