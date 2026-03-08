"""Apply AEO fixes to the Shopify store."""

import re
from client import (
    get_active_theme, get_theme_asset, update_theme_asset,
    update_product, create_page
)


def _get_theme_liquid():
    theme = get_active_theme()
    theme_id = theme["id"]
    content = get_theme_asset(theme_id, "layout/theme.liquid")["value"]
    return theme_id, content


def inject_schema_into_theme(schema_json_str):
    """Append a JSON-LD script block into theme.liquid before </head>."""
    theme_id, content = _get_theme_liquid()
    tag = f'<script type="application/ld+json">\n{schema_json_str}\n</script>'

    if schema_json_str in content:
        return {"success": False, "detail": "Schema already present in theme"}

    content = content.replace("</head>", f"{tag}\n</head>")
    update_theme_asset(theme_id, "layout/theme.liquid", content)
    return {"success": True, "detail": "Injected JSON-LD into theme.liquid"}


def update_robots_txt(new_content):
    """Update robots.txt.liquid to allow all AI bots."""
    theme_id = get_active_theme()["id"]
    update_theme_asset(theme_id, "templates/robots.txt.liquid", new_content)
    return {"success": True, "detail": "Updated robots.txt.liquid"}


def create_llms_txt(content):
    """Add llms.txt as a theme asset."""
    theme_id = get_active_theme()["id"]
    update_theme_asset(theme_id, "assets/llms.txt", content)
    return {"success": True, "detail": "Created llms.txt asset"}


def update_product_description(product_id, new_html):
    """Update a product's body_html."""
    update_product(product_id, {"body_html": new_html})
    return {"success": True, "detail": f"Updated product {product_id}"}


def add_faq_page(title, body_html):
    """Create a new FAQ page."""
    result = create_page(title, body_html)
    return {"success": True, "detail": f"Created page: {title}", "page": result}


def ensure_robots_allow_ai_bots():
    """Set robots.txt to allow all major AI bots."""
    content = """User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /

Sitemap: {{ shop.url }}/sitemap.xml
"""
    return update_robots_txt(content)
