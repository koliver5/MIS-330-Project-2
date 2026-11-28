"""Answer five business questions about the cleaned DummyJSON carts."""

import csv
import sqlite3
import sys
from contextlib import closing

from data_loading import DATABASE_PATH

QUERIES = {
    "Which ten product categories have the most units in carts?": """
        SELECT p.category, SUM(i.quantity) AS units_in_carts
        FROM cart_items AS i
        JOIN products AS p USING (product_id)
        GROUP BY p.category
        ORDER BY units_in_carts DESC, p.category
        LIMIT 10
    """,
    "Which ten categories account for the most discounted cart value?": """
        SELECT p.category,
               ROUND(SUM(i.discounted_total), 2) AS discounted_cart_value
        FROM cart_items AS i
        JOIN products AS p USING (product_id)
        GROUP BY p.category
        ORDER BY discounted_cart_value DESC, p.category
        LIMIT 10
    """,
    "Which ten products appear in the most distinct carts?": """
        SELECT p.product_id, p.title, COUNT(DISTINCT i.cart_id) AS carts
        FROM cart_items AS i
        JOIN products AS p USING (product_id)
        GROUP BY p.product_id, p.title
        ORDER BY carts DESC, p.product_id
        LIMIT 10
    """,
    "What is the average discounted cart value by user gender?": """
        WITH cart_values AS (
            SELECT c.cart_id, c.user_id,
                   COALESCE(SUM(i.discounted_total), 0) AS discounted_value
            FROM carts AS c
            LEFT JOIN cart_items AS i USING (cart_id)
            GROUP BY c.cart_id, c.user_id
        )
        SELECT COALESCE(u.gender, 'Unspecified') AS gender,
               COUNT(*) AS carts,
               ROUND(AVG(cv.discounted_value), 2) AS average_discounted_cart_value
        FROM cart_values AS cv
        JOIN users AS u USING (user_id)
        GROUP BY COALESCE(u.gender, 'Unspecified')
        ORDER BY carts DESC, gender
    """,
    "Which ten products have the most units in carts per unit of listed stock?": """
        SELECT p.product_id, p.title, p.stock, SUM(i.quantity) AS units_in_carts,
               ROUND(1.0 * SUM(i.quantity) / p.stock, 2) AS cart_units_per_stock_unit
        FROM products AS p
        JOIN cart_items AS i USING (product_id)
        WHERE p.stock > 0
        GROUP BY p.product_id, p.title, p.stock
        ORDER BY 1.0 * SUM(i.quantity) / p.stock DESC, p.product_id
        LIMIT 10
    """,
}


def main():
    if not DATABASE_PATH.is_file():
        raise SystemExit("Database missing. Run data_loading.py first.")

    writer = csv.writer(sys.stdout, lineterminator="\n")
    with closing(sqlite3.connect(f"{DATABASE_PATH.as_uri()}?mode=ro", uri=True)) as connection:
        for number, (question, sql) in enumerate(QUERIES.items(), start=1):
            print(f"\n{number}. {question}")
            result = connection.execute(sql)
            writer.writerow(column[0] for column in result.description)
            writer.writerows(result)


if __name__ == "__main__":
    main()
