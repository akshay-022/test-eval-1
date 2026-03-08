"""Pull current state of the Shopify store."""

import json
import re
from client import (
    get_shop, get_products, get_active_theme,
    get_theme_asset, get_pages
)


def read_full_state():
    """Dump the full store state for auditing."""
    shop = get_shop()
    products = get_products()
    theme = get_active_theme()
    theme_id = theme["id"]

    # Read key theme assets
    assets = {}
    for key in ["layout/theme.liquid", "templates/product.liquid", "config/settings_data.json"]:
        try:
            assets[key] = get_theme_asset(theme_id, key)["value"]
        except Exception as e:
            assets[key] = f"Error: {e}"

    # Check for robots.txt.liquid
    try:
        assets["robots.txt.liquid"] = get_theme_asset(theme_id, "templates/robots.txt.liquid")["value"]
    except Exception:
        assets["robots.txt.liquid"] = None

    # Check for llms.txt
    try:
        assets["llms.txt"] = get_theme_asset(theme_id, "assets/llms.txt")["value"]
    except Exception:
        assets["llms.txt"] = None

    # Extract existing JSON-LD from theme.liquid
    theme_liquid = assets.get("layout/theme.liquid", "")
    schema_blocks = re.findall(
        r'<script\s+type="application/ld\+json">(.*?)</script>',
        theme_liquid, re.DOTALL
    )

    pages = get_pages()

    return {
        "shop_name": shop.get("name"),
        "shop_domain": shop.get("domain"),
        "product_count": len(products),
        "products": [{"id": p["id"], "title": p["title"], "handle": p["handle"],
                       "body_html": p.get("body_html", "")[:200]} for p in products],
        "active_theme": {"id": theme_id, "name": theme["name"]},
        "existing_schema": schema_blocks,
        "has_robots_txt": assets["robots.txt.liquid"] is not None,
        "has_llms_txt": assets["llms.txt"] is not None,
        "pages": [{"id": p["id"], "title": p["title"]} for p in pages],
        "raw_assets": assets,
    }


if __name__ == "__main__":
    state = read_full_state()
    print(json.dumps({k: v for k, v in state.items() if k != "raw_assets"}, indent=2, default=str))
