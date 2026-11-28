from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "raw_data"
CLEAN_DIR = PROJECT_DIR / "clean_data"


def clean_products():
    df = pd.read_csv(RAW_DIR / "raw_products.csv")

    # Select relevant columns for analysis
    keep_cols = [
        "id", "title", "category", "price", "discountPercentage",
        "rating", "stock", "brand", "sku", "weight",
        "warrantyInformation", "shippingInformation", "availabilityStatus",
        "returnPolicy", "minimumOrderQuantity"
    ]
    df = df[keep_cols].copy()

    # Rename columns to snake_case for SQL
    df.rename(columns={
        "id": "product_id",
        "discountPercentage": "discount_percentage",
        "warrantyInformation": "warranty_info",
        "shippingInformation": "shipping_info",
        "availabilityStatus": "availability_status",
        "returnPolicy": "return_policy",
        "minimumOrderQuantity": "min_order_qty"
    }, inplace=True)

    # Handle missing values
    df["brand"] = df["brand"].fillna("Unbranded").str.strip()

    # Standardize text casing
    df["category"] = df["category"].str.strip().str.title()
    df["title"] = df["title"].str.strip()

    # Enforce numeric data types and remove invalid prices and duplicates
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["stock"] = pd.to_numeric(df["stock"], errors="coerce").fillna(0).astype(int)
    df.dropna(subset=["product_id", "title", "price"], inplace=True)
    df.drop_duplicates(subset=["product_id"], inplace=True)

    df.to_csv(CLEAN_DIR / "cleaned_products.csv", index=False)
    print(f"Cleaned products saved: {len(df)} rows")
    return df

def clean_users():
    df = pd.read_csv(RAW_DIR / "raw_users.csv")

    # Extract core demographic and geographic attributes
    keep_cols = [
        "id", "firstName", "lastName", "age", "gender",
        "email", "phone", "birthDate", "role",
        "address.city", "address.state", "address.stateCode", "address.country"
    ]
    df = df[keep_cols].copy()

    df.rename(columns={
        "id": "user_id",
        "firstName": "first_name",
        "lastName": "last_name",
        "birthDate": "birth_date",
        "address.city": "city",
        "address.state": "state",
        "address.stateCode": "state_code",
        "address.country": "country"
    }, inplace=True)

    # Standardize strings and dates
    df["gender"] = df["gender"].str.strip().str.title()
    df["role"] = df["role"].str.strip().str.lower()
    df["email"] = df["email"].str.strip().str.lower()
    df["birth_date"] = pd.to_datetime(df["birth_date"], errors="coerce").dt.strftime("%Y-%m-%d")

    # Drop duplicates and missing primary keys
    df.dropna(subset=["user_id", "email"], inplace=True)
    df.drop_duplicates(subset=["user_id"], inplace=True)

    df.to_csv(CLEAN_DIR / "cleaned_users.csv", index=False)
    print(f"Cleaned users saved: {len(df)} rows")
    return df

def clean_carts_and_items(valid_user_ids, valid_product_ids):
    df_carts = pd.read_csv(RAW_DIR / "raw_carts.csv")
    df_items = pd.read_csv(RAW_DIR / "raw_cart_items.csv")

    # Remove duplicates
    df_carts.drop_duplicates(subset=["cart_id"], inplace=True)
    df_items.drop_duplicates(subset=["cart_id", "product_id"], inplace=True)

    # Ensure foreign keys exist in parent tables
    df_carts = df_carts[df_carts["user_id"].isin(valid_user_ids)].copy()
    df_items = df_items[
        (df_items["cart_id"].isin(df_carts["cart_id"])) &
        (df_items["product_id"].isin(valid_product_ids))
    ].copy()

    # Remove redundant
    df_items = df_items[[
        "cart_id", "product_id", "quantity", "discount_percentage", "discounted_total"
    ]]

    # Round currency values to 2 decimal places
    for col in ["total", "discounted_total"]:
        df_carts[col] = df_carts[col].round(2)
    df_items["discounted_total"] = df_items["discounted_total"].round(2)

    df_carts.to_csv(CLEAN_DIR / "cleaned_carts.csv", index=False)
    df_items.to_csv(CLEAN_DIR / "cleaned_cart_items.csv", index=False)
    print(f"Cleaned carts saved: {len(df_carts)} rows")
    print(f"Cleaned cart items saved: {len(df_items)} rows")

def main():
    CLEAN_DIR.mkdir(exist_ok=True)
    print("Starting data cleansing...")
    df_prod = clean_products()
    df_user = clean_users()
    clean_carts_and_items(
        valid_user_ids=set(df_user["user_id"]),
        valid_product_ids=set(df_prod["product_id"])
    )
    print("Data cleansing complete.")

if __name__ == "__main__":
    main()
