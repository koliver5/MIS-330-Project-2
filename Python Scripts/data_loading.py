"""Load the cleaned DummyJSON CSVs into a relational SQLite database."""

import csv
import sqlite3
from contextlib import closing
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_DIR / "project2.sqlite3"

# Parent tables precede their dependents. Cart summaries are calculated in SQL.
TABLES = {
    "users": """
        user_id INTEGER PRIMARY KEY,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        birth_date TEXT,
        gender TEXT,
        email TEXT NOT NULL,
        phone TEXT,
        role TEXT,
        city TEXT,
        state TEXT,
        country TEXT
    """,
    "products": """
        product_id INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        price REAL NOT NULL CHECK (price >= 0),
        discount_percentage REAL,
        rating REAL,
        stock INTEGER NOT NULL,
        brand TEXT,
        sku TEXT,
        weight REAL,
        warranty_info TEXT,
        shipping_info TEXT,
        availability_status TEXT,
        return_policy TEXT,
        min_order_qty INTEGER
    """,
    "carts": """
        cart_id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(user_id)
    """,
    "cart_items": """
        cart_id INTEGER NOT NULL REFERENCES carts(cart_id),
        product_id INTEGER NOT NULL REFERENCES products(product_id),
        quantity INTEGER NOT NULL CHECK (quantity > 0),
        discount_percentage REAL,
        discounted_total REAL NOT NULL CHECK (discounted_total >= 0),
        PRIMARY KEY (cart_id, product_id)
    """,
}


def load_database():
    counts = {}
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            connection.execute("BEGIN")
            for table in reversed(TABLES):
                connection.execute(f"DROP TABLE IF EXISTS {table}")

            for table, definition in TABLES.items():
                connection.execute(f"CREATE TABLE {table} ({definition})")
                columns = [
                    row[1] for row in connection.execute(f"PRAGMA table_info({table})")
                ]
                placeholders = ", ".join("?" for _ in columns)
                csv_path = PROJECT_DIR / "clean_data" / f"cleaned_{table}.csv"
                with csv_path.open(encoding="utf-8-sig", newline="") as source:
                    reader = csv.DictReader(source)
                    records = (
                        tuple(row[column] or None for column in columns)
                        for row in reader
                    )
                    cursor = connection.executemany(
                        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})",
                        records,
                    )
                    counts[table] = cursor.rowcount

    for table, count in counts.items():
        print(f"{table}: {count} rows")
    print(f"Database saved to {DATABASE_PATH}")


if __name__ == "__main__":
    load_database()
