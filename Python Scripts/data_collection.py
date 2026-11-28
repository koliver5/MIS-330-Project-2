from pathlib import Path

import requests
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "raw_data"


BASE_URL = "https://dummyjson.com"

def fetch_all_records(endpoint, data_key):
    """Fetches all records from a DummyJSON endpoint using limit=0."""
    url = f"{BASE_URL}/{endpoint}?limit=0"
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    payload = response.json()
    return payload.get(data_key, [])

def collect_data():
    RAW_DIR.mkdir(exist_ok=True)
    print("Starting data collection from DummyJSON API...")

    # 1. Collect Products
    products_raw = fetch_all_records("products", "products")
    df_products = pd.json_normalize(products_raw)
    df_products.to_csv(RAW_DIR / "raw_products.csv", index=False)
    print(f"Saved raw_products.csv ({len(df_products)} rows)")

    # 2. Collect Users
    users_raw = fetch_all_records("users", "users")
    df_users = pd.json_normalize(users_raw)
    df_users.to_csv(RAW_DIR / "raw_users.csv", index=False)
    print(f"Saved raw_users.csv ({len(df_users)} rows)")

    # 3. Collect Carts & Explode Cart Items
    carts_raw = fetch_all_records("carts", "carts")
    cart_headers = []
    cart_items = []

    for cart in carts_raw:
        cart_headers.append({
            "cart_id": cart.get("id"),
            "user_id": cart.get("userId"),
            "total": cart.get("total"),
            "discounted_total": cart.get("discountedTotal"),
            "total_products": cart.get("totalProducts"),
            "total_quantity": cart.get("totalQuantity")
        })
        for item in cart.get("products", []):
            cart_items.append({
                "cart_id": cart.get("id"),
                "product_id": item.get("id"),
                "title": item.get("title"),
                "price": item.get("price"),
                "quantity": item.get("quantity"),
                "total": item.get("total"),
                "discount_percentage": item.get("discountPercentage"),
                "discounted_total": item.get("discountedTotal")
            })

    df_carts = pd.DataFrame(cart_headers)
    df_cart_items = pd.DataFrame(cart_items)

    df_carts.to_csv(RAW_DIR / "raw_carts.csv", index=False)
    df_cart_items.to_csv(RAW_DIR / "raw_cart_items.csv", index=False)
    print(f"Saved raw_carts.csv ({len(df_carts)} rows)")
    print(f"Saved raw_cart_items.csv ({len(df_cart_items)} rows)")
    print("Data collection complete.")

if __name__ == "__main__":
    collect_data()
