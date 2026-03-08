"""Thin Shopify Admin API client."""

import os
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

DOMAIN = os.getenv('SHOPIFY_STORE_DOMAIN')
TOKEN = os.getenv('SHOPIFY_ACCESS_TOKEN')
BASE = f"https://{DOMAIN}/admin/api/2024-01"
HEADERS = {"X-Shopify-Access-Token": TOKEN, "Content-Type": "application/json"}


def _get(path):
    resp = requests.get(f"{BASE}{path}", headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return resp.json()


def _put(path, data):
    resp = requests.put(f"{BASE}{path}", headers=HEADERS, json=data, timeout=15)
    resp.raise_for_status()
    return resp.json()


def _post(path, data):
    resp = requests.post(f"{BASE}{path}", headers=HEADERS, json=data, timeout=15)
    resp.raise_for_status()
    return resp.json()


def get_shop():
    return _get("/shop.json")["shop"]


def get_products(limit=50):
    return _get(f"/products.json?limit={limit}")["products"]


def get_themes():
    return _get("/themes.json")["themes"]


def get_active_theme():
    themes = get_themes()
    return next((t for t in themes if t["role"] == "main"), themes[0])


def get_theme_asset(theme_id, key):
    return _get(f"/themes/{theme_id}/assets.json?asset[key]={key}")["asset"]


def update_theme_asset(theme_id, key, value):
    return _put(f"/themes/{theme_id}/assets.json", {"asset": {"key": key, "value": value}})


def get_pages():
    return _get("/pages.json")["pages"]


def update_page(page_id, body_html):
    return _put(f"/pages/{page_id}.json", {"page": {"id": page_id, "body_html": body_html}})


def create_page(title, body_html):
    return _post("/pages.json", {"page": {"title": title, "body_html": body_html}})


def get_product(product_id):
    return _get(f"/products/{product_id}.json")["product"]


def update_product(product_id, data):
    return _put(f"/products/{product_id}.json", {"product": {"id": product_id, **data}})


def get_metafields(resource, resource_id):
    return _get(f"/{resource}/{resource_id}/metafields.json")["metafields"]


def set_metafield(resource, resource_id, namespace, key, value, mf_type="single_line_text_field"):
    return _post(f"/{resource}/{resource_id}/metafields.json", {
        "metafield": {"namespace": namespace, "key": key, "value": value, "type": mf_type}
    })
