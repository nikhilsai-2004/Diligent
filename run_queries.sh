#!/bin/bash
# Run all analytical queries and export to CSV files
# Usage: ./run_queries.sh

DB="ecommerce.db"

if [ ! -f "$DB" ]; then
    echo "Error: $DB not found. Please run ingest_sqlite.py first."
    exit 1
fi

echo "Running analytical queries and exporting to CSV..."

# Query 1: Monthly Sales Summary
sqlite3 -header -csv "$DB" "
SELECT 
    strftime('%Y', order_date) AS year,
    strftime('%m', order_date) AS month,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(o.total_amount), 2) AS total_revenue,
    ROUND(AVG(o.total_amount), 2) AS avg_order_value
FROM orders o
WHERE o.order_date >= date('now', '-12 months')
  AND o.order_status != 'Cancelled'
GROUP BY year, month
ORDER BY year DESC, month DESC;
" > report_monthly_sales.csv
echo "✓ report_monthly_sales.csv"

# Query 2: Top 10 Customers
sqlite3 -header -csv "$DB" "
SELECT 
    c.customer_id,
    c.full_name,
    c.country,
    ROUND(SUM(o.total_amount), 2) AS total_spent,
    COUNT(DISTINCT o.order_id) AS total_orders
FROM customers c
INNER JOIN orders o ON c.customer_id = o.customer_id
WHERE o.order_date >= date('now', '-12 months')
  AND o.order_status != 'Cancelled'
GROUP BY c.customer_id, c.full_name, c.country
ORDER BY total_spent DESC
LIMIT 10;
" > report_top_customers.csv
echo "✓ report_top_customers.csv"

# Query 3: Top 10 Products
sqlite3 -header -csv "$DB" "
SELECT 
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity) AS total_quantity_sold,
    ROUND(SUM(oi.total_price), 2) AS total_revenue
FROM products p
INNER JOIN order_items oi ON p.product_id = oi.product_id
INNER JOIN orders o ON oi.order_id = o.order_id
WHERE o.order_status != 'Cancelled'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_quantity_sold DESC
LIMIT 10;
" > report_top_products.csv
echo "✓ report_top_products.csv"

# Query 4: Inconsistent Totals
sqlite3 -header -csv "$DB" "
SELECT 
    o.order_id,
    o.total_amount AS recorded_total,
    ROUND(IFNULL(SUM(oi.total_price), 0.0), 2) AS recalculated_total
FROM orders o
LEFT JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.order_id, o.total_amount
HAVING ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) > 0.01
ORDER BY ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) DESC;
" > report_inconsistent_totals.csv
echo "✓ report_inconsistent_totals.csv"

# Query 5: Product Reviews
sqlite3 -header -csv "$DB" "
SELECT 
    p.product_id,
    p.product_name,
    COUNT(r.review_id) AS review_count,
    ROUND(AVG(r.rating), 2) AS avg_rating
FROM products p
INNER JOIN reviews r ON p.product_id = r.product_id
GROUP BY p.product_id, p.product_name
HAVING COUNT(r.review_id) >= 20
ORDER BY review_count DESC, avg_rating DESC;
" > report_product_reviews.csv
echo "✓ report_product_reviews.csv"

# Query 6: Combined Order Report
sqlite3 -header -csv "$DB" "
WITH order_item_quantities AS (
    SELECT 
        oi.order_id,
        oi.product_id,
        oi.quantity,
        p.product_name,
        ROW_NUMBER() OVER (
            PARTITION BY oi.order_id 
            ORDER BY oi.quantity DESC, oi.product_id
        ) AS rn
    FROM order_items oi
    INNER JOIN products p ON oi.product_id = p.product_id
),
top_product_per_order AS (
    SELECT 
        order_id,
        product_name AS top_1_product
    FROM order_item_quantities
    WHERE rn = 1
)
SELECT 
    o.order_id,
    o.order_date,
    o.customer_id,
    c.full_name,
    COUNT(DISTINCT oi.item_id) AS number_of_items,
    ROUND(o.total_amount, 2) AS order_total,
    tpo.top_1_product
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
LEFT JOIN order_items oi ON o.order_id = oi.order_id
LEFT JOIN top_product_per_order tpo ON o.order_id = tpo.order_id
GROUP BY o.order_id, o.order_date, o.customer_id, c.full_name, o.total_amount, tpo.top_1_product
ORDER BY o.order_date DESC, o.order_id;
" > report_combined_orders.csv
echo "✓ report_combined_orders.csv"

echo ""
echo "All reports generated successfully!"

