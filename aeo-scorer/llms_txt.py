"""Check for /llms.txt and evaluate its quality."""

import requests
from urllib.parse import urljoin


def fetch_llms_txt(base_url):
    """Fetch /llms.txt from a site. Returns text or None."""
    url = urljoin(base_url, "/llms.txt")
    resp = requests.get(url, timeout=10)
    if resp.status_code == 200 and len(resp.text.strip()) > 10:
        return resp.text
    return None


def evaluate_llms_txt(content):
    """Evaluate quality of llms.txt content."""
    lines = [l.strip() for l in content.strip().split("\n") if l.strip()]
    checks = {
        "has_business_description": False,
        "has_key_pages": False,
        "has_contact_info": False,
        "line_count": len(lines),
    }

    text_lower = content.lower()

    # Business description: look for "about", description-like text
    if any(kw in text_lower for kw in ["about", "we are", "our mission", "description"]):
        checks["has_business_description"] = True

    # Key pages: look for URL patterns
    if "http" in text_lower or "/" in text_lower:
        checks["has_key_pages"] = True

    # Contact info
    if any(kw in text_lower for kw in ["contact", "email", "support", "@"]):
        checks["has_contact_info"] = True

    return checks


def score_llms_txt(base_url):
    """Score llms.txt presence and quality 0-100."""
    content = fetch_llms_txt(base_url)

    if content is None:
        return {
            "score": 0,
            "details": {"exists": False, "note": "No /llms.txt found"},
        }

    quality = evaluate_llms_txt(content)

    score = 30  # Base score for having the file
    if quality["has_business_description"]:
        score += 25
    if quality["has_key_pages"]:
        score += 25
    if quality["has_contact_info"]:
        score += 10
    if quality["line_count"] >= 10:
        score += 10

    score = min(100, score)
    return {
        "score": score,
        "details": {"exists": True, **quality},
    }
