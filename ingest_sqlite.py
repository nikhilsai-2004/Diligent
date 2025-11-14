#!/usr/bin/env python3
"""Load ecommerce CSVs into a SQLite database with validation and reporting."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List

import pandas as pd

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "ecommerce.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"
CSV_FILES = {
    "customers": BASE_DIR / "customers.csv",
    "products": BASE_DIR / "products.csv",
    "orders": BASE_DIR / "orders.csv",
    "order_items": BASE_DIR / "order_items.csv",
    "reviews": BASE_DIR / "reviews.csv",
}

DTYPES: Dict[str, Dict[str, str]] = {
    "customers": {
        "customer_id": "string",
        "full_name": "string",
        "email": "string",
        "phone": "string",
        "country": "string",
        "city": "string",
        "signup_date": "string",
        "loyalty_status": "string",
    },
    "products": {
        "product_id": "string",
        "product_name": "string",
        "category": "string",
        "sub_category": "string",
        "price": "float",
        "stock_quantity": "Int64",
        "rating": "float",
    },
    "orders": {
        "order_id": "string",
        "customer_id": "string",
        "order_date": "string",
        "order_status": "string",
        "payment_method": "string",
        "total_amount": "float",
    },
    "order_items": {
        "item_id": "string",
        "order_id": "string",
        "product_id": "string",
        "quantity": "Int64",
        "unit_price": "float",
        "total_price": "float",
    },
    "reviews": {
        "review_id": "string",
        "customer_id": "string",
        "product_id": "string",
        "rating": "Int64",
        "review_text": "string",
        "review_date": "string",
    },
}


def run_schema(conn: sqlite3.Connection) -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())


def load_table(conn: sqlite3.Connection, table: str) -> None:
    csv_path = CSV_FILES[table]
    dtype = DTYPES.get(table)
    df = pd.read_csv(csv_path, dtype=dtype)
    df.to_sql(table, conn, if_exists="append", index=False, method="multi", chunksize=1000)
    print(f"Loaded {len(df):>5} rows into {table}.")


def fk_violations(
    conn: sqlite3.Connection,
    child_table: str,
    child_column: str,
    parent_table: str,
    parent_column: str,
) -> List[str]:
    query = f"""
        SELECT DISTINCT c.{child_column}
        FROM {child_table} AS c
        LEFT JOIN {parent_table} AS p
          ON c.{child_column} = p.{parent_column}
        WHERE p.{parent_column} IS NULL
    """
    cur = conn.execute(query)
    return [row[0] for row in cur.fetchall()]


def validate_referential_integrity(conn: sqlite3.Connection) -> bool:
    checks = [
        ("orders", "customer_id", "customers", "customer_id"),
        ("order_items", "order_id", "orders", "order_id"),
        ("order_items", "product_id", "products", "product_id"),
        ("reviews", "customer_id", "customers", "customer_id"),
        ("reviews", "product_id", "products", "product_id"),
    ]
    has_violation = False
    for child_table, child_col, parent_table, parent_col in checks:
        missing = fk_violations(conn, child_table, child_col, parent_table, parent_col)
        if missing:
            has_violation = True
            print(
                f"Referential integrity violation: {child_table}.{child_col} has "
                f"{len(missing)} orphan value(s), e.g. {missing[:5]}"
            )
    if not has_violation:
        print("Referential integrity check passed.")
    return not has_violation


def recalc_order_totals(conn: sqlite3.Connection) -> None:
    query = """
        SELECT o.order_id,
               o.total_amount AS recorded_total,
               IFNULL(SUM(oi.total_price), 0.0) AS computed_total
        FROM orders AS o
        LEFT JOIN order_items AS oi
          ON o.order_id = oi.order_id
        GROUP BY o.order_id
    """
    corrections = []
    for order_id, recorded, computed in conn.execute(query):
        recorded = recorded or 0.0
        computed = round(computed or 0.0, 2)
        if round(float(recorded), 2) != computed:
            corrections.append((computed, order_id, recorded))
    if corrections:
        conn.executemany("UPDATE orders SET total_amount = ? WHERE order_id = ?", [(c[0], c[1]) for c in corrections])
        print(f"Adjusted totals for {len(corrections)} order(s).")
        for new_total, order_id, old_total in corrections[:10]:
            print(
                f"  - {order_id}: recorded={old_total:.2f}, recomputed={new_total:.2f}"  # type: ignore
            )
    else:
        print("No order total adjustments required.")


def create_indexes(conn: sqlite3.Connection) -> None:
    index_statements = [
        "CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);",
        "CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);",
        "CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);",
        "CREATE INDEX IF NOT EXISTS idx_reviews_customer ON reviews(customer_id);",
        "CREATE INDEX IF NOT EXISTS idx_reviews_product ON reviews(product_id);",
    ]
    for stmt in index_statements:
        conn.execute(stmt)
    print("Indexes created/ensured.")


def print_counts(conn: sqlite3.Connection) -> None:
    tables = ["customers", "products", "orders", "order_items", "reviews"]
    for table in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table:12s}: {count:>6}")


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
        print("Existing ecommerce.db removed.")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        run_schema(conn)
        print("Schema applied.")

        for table in ["customers", "products", "orders", "order_items", "reviews"]:
            load_table(conn, table)

        recalc_order_totals(conn)
        validate_referential_integrity(conn)
        create_indexes(conn)
        print("\nTable row counts:")
        print_counts(conn)
    finally:
        conn.close()
        print("Database connection closed.")


if __name__ == "__main__":
    main()
