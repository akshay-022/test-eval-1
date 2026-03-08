"""Test Shopify API connection."""

from client import get_shop, get_products, get_active_theme, get_pages


def test():
    print("Testing Shopify API connection...\n")

    shop = get_shop()
    print(f"Store: {shop['name']}")
    print(f"Domain: {shop['domain']}")
    print(f"Plan: {shop.get('plan_name', 'unknown')}")

    products = get_products()
    print(f"\nProducts: {len(products)}")
    for p in products[:5]:
        print(f"  - {p['title']} (${p['variants'][0]['price'] if p['variants'] else '?'})")

    theme = get_active_theme()
    print(f"\nActive theme: {theme['name']} (ID: {theme['id']})")

    pages = get_pages()
    print(f"\nPages: {len(pages)}")
    for p in pages:
        print(f"  - {p['title']}")

    print("\nConnection OK!")


if __name__ == "__main__":
    test()
