# Synthetic E-commerce Dataset

This repository contains realistic synthetic e-commerce data for customers, products, orders, order items, and reviews. All data is generated locally and contains no real personal information.

## Requirements
- Python 3.9+
- Optional: `faker` library for richer names (fallback generators are included if Faker is unavailable).

## Usage
1. (Optional) Install Faker:
   ```bash
   pip install faker
   ```
2. Run the generator script from the repository root:
   ```bash
   python3 generate_data.py
   ```
3. The script will overwrite/create the following CSV files:
   - `customers.csv`
   - `products.csv`
   - `orders.csv`
   - `order_items.csv`
   - `reviews.csv`

Each file includes headers, consistent referential integrity, and dates within the last three years.

## Build the SQLite Database
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the ingestion script (creates/overwrites `ecommerce.db`):
   ```bash
   python ingest_sqlite.py
   ```
3. Verify counts with sqlite3:
   ```bash
   sqlite3 ecommerce.db "SELECT COUNT(*) FROM customers;"
   ```
