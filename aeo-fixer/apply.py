"""Apply AEO fixes. Supports both Shopify (live) and local (mock) modes."""

import sys
import os
import json
import re

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shopify-integration"))

SHOP_DIR = os.path.join(os.path.dirname(__file__), "..", "shop")


# --- Shopify mode: real API calls ---

def _shopify_inject_schema(schema_json, **kw):
    from write_store import inject_schema_into_theme
    schema_str = schema_json if isinstance(schema_json, str) else json.dumps(schema_json, indent=2)
    return inject_schema_into_theme(schema_str)


def _shopify_fix_robots(**kw):
    from write_store import ensure_robots_allow_ai_bots
    return ensure_robots_allow_ai_bots()


def _shopify_generate_llms_txt(content, **kw):
    from write_store import create_llms_txt
    return create_llms_txt(content)


def _shopify_fix_content(product_id=None, page_id=None, new_content="", **kw):
    from write_store import update_product_description, add_faq_page
    if product_id:
        from client import update_product
        update_product(product_id, {"body_html": new_content})
        return {"success": True, "detail": f"Updated product {product_id}"}
    elif page_id:
        from client import update_page
        update_page(page_id, new_content)
        return {"success": True, "detail": f"Updated page {page_id}"}
    return {"success": False, "detail": "No product_id or page_id provided"}


# --- Local mode: edit files in shop/ ---

def _local_inject_schema(schema_json, target_file="index.html", **kw):
    path = os.path.join(SHOP_DIR, target_file)
    with open(path) as f:
        html = f.read()
    schema_str = schema_json if isinstance(schema_json, str) else json.dumps(schema_json, indent=2)
    tag = f'<script type="application/ld+json">\n{schema_str}\n</script>'
    if schema_str in html:
        return {"success": False, "detail": "Schema already present"}
    html = html.replace("</head>", f"{tag}\n</head>")
    with open(path, "w") as f:
        f.write(html)
    return {"success": True, "detail": f"Injected JSON-LD into {target_file}"}


def _local_fix_robots(**kw):
    path = os.path.join(SHOP_DIR, "robots.txt")
    content = "User-agent: *\nAllow: /\n\nSitemap: /sitemap.xml\n"
    with open(path, "w") as f:
        f.write(content)
    return {"success": True, "detail": "Updated robots.txt — all bots allowed"}


def _local_generate_llms_txt(content, **kw):
    path = os.path.join(SHOP_DIR, "llms.txt")
    with open(path, "w") as f:
        f.write(content)
    return {"success": True, "detail": "Created llms.txt"}


def _local_fix_content(target_file="", new_content="", **kw):
    path = os.path.join(SHOP_DIR, target_file)
    with open(path, "w") as f:
        f.write(new_content)
    return {"success": True, "detail": f"Updated {target_file}"}


# --- Dispatch ---

SHOPIFY_HANDLERS = {
    "schema": _shopify_inject_schema,
    "robots": _shopify_fix_robots,
    "llms_txt": _shopify_generate_llms_txt,
    "content": _shopify_fix_content,
}

LOCAL_HANDLERS = {
    "schema": _local_inject_schema,
    "robots": _local_fix_robots,
    "llms_txt": _local_generate_llms_txt,
    "content": _local_fix_content,
}


def apply_fix(store_url, token, fix, mode="shopify"):
    """Dispatch a fix. mode='shopify' for live store, 'local' for shop/ files."""
    handlers = SHOPIFY_HANDLERS if mode == "shopify" else LOCAL_HANDLERS
    handler = handlers.get(fix["fix_type"])
    if not handler:
        return {"success": False, "detail": f"Unknown fix_type: {fix['fix_type']}"}
    return handler(**fix.get("params", {}))
