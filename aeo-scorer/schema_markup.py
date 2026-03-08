"""Extract and evaluate structured data / schema markup from HTML."""

import extruct

VALUABLE_SCHEMAS = [
    "Product", "FAQPage", "Organization", "HowTo",
    "BreadcrumbList", "Review", "Article", "WebSite",
]


def extract_schemas(html, url=""):
    """Extract all structured data from HTML using extruct."""
    data = extruct.extract(html, base_url=url, uniform=True,
                           syntaxes=["json-ld", "microdata", "rdfa"])
    return data


def find_schema_types(extracted):
    """Flatten all extracted schema items and return their @type values."""
    found_types = set()
    for syntax in ["json-ld", "microdata", "rdfa"]:
        for item in extracted.get(syntax, []):
            schema_type = item.get("@type", "")
            if isinstance(schema_type, list):
                found_types.update(schema_type)
            else:
                found_types.add(schema_type)
    return found_types


def score_schema_markup(html, url=""):
    """Score schema markup 0-100 for given HTML."""
    extracted = extract_schemas(html, url)
    found_types = find_schema_types(extracted)

    # Which valuable schemas are present?
    matched = [s for s in VALUABLE_SCHEMAS if s in found_types]
    total_items = sum(len(extracted.get(s, [])) for s in ["json-ld", "microdata", "rdfa"])

    # Scoring: each valuable schema type = +12 points, cap at 100
    score = min(100, len(matched) * 12 + min(total_items * 2, 16))

    return {
        "score": score,
        "details": {
            "schemas_found": list(found_types),
            "valuable_schemas_matched": matched,
            "total_structured_items": total_items,
        },
    }
