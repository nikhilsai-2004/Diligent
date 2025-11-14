-- ============================================================================
-- E-commerce Database Analytical Queries
-- ============================================================================
-- Run this file with: sqlite3 ecommerce.db < query.sql
-- Or execute individual queries as shown below
-- ============================================================================

-- ============================================================================
-- Query 1: Monthly Sales Summary (Last 12 Months)
-- ============================================================================
-- Description: Aggregates sales data by month for the past 12 months
-- Suggested Index: CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date);
-- Export: sqlite3 -header -csv ecommerce.db "SELECT ..." > report_monthly_sales.csv
-- ============================================================================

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

-- ============================================================================
-- Query 2: Top 10 Customers by Revenue (Last 12 Months)
-- ============================================================================
-- Description: Identifies the highest-spending customers in the past year
-- Suggested Index: Already exists (idx_orders_customer, idx_orders_date)
-- Export: sqlite3 -header -csv ecommerce.db "SELECT ..." > report_top_customers.csv
-- ============================================================================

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

-- ============================================================================
-- Query 3: Top 10 Products by Quantity Sold (All Time)
-- ============================================================================
-- Description: Shows best-selling products ranked by total units sold
-- Suggested Index: Already exists (idx_order_items_product)
-- Export: sqlite3 -header -csv ecommerce.db "SELECT ..." > report_top_products.csv
-- ============================================================================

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

-- ============================================================================
-- Query 4: Orders with Inconsistent Totals (Verification)
-- ============================================================================
-- Description: Verifies order totals match sum of order items (should be zero)
-- Suggested Index: Already exists (idx_order_items_order)
-- Export: sqlite3 -header -csv ecommerce.db "SELECT ..." > report_inconsistent_totals.csv
-- ============================================================================

SELECT 
    o.order_id,
    o.total_amount AS recorded_total,
    ROUND(IFNULL(SUM(oi.total_price), 0.0), 2) AS recalculated_total
FROM orders o
LEFT JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.order_id, o.total_amount
HAVING ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) > 0.01
ORDER BY ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) DESC;

-- ============================================================================
-- Query 5: Product Reviews Summary (Products with at least 20 reviews)
-- ============================================================================
-- Description: Aggregates review statistics for products with significant review volume
-- Suggested Index: Already exists (idx_reviews_product)
-- Export: sqlite3 -header -csv ecommerce.db "SELECT ..." > report_product_reviews.csv
-- ============================================================================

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

-- ============================================================================
-- Query 6: Combined Order Report with Top Product
-- ============================================================================
-- Description: Comprehensive order view including customer info and top product per order
-- Suggested Index: Already exists (idx_orders_customer, idx_order_items_order, idx_order_items_product)
-- Export: sqlite3 -header -csv ecommerce.db "SELECT ..." > report_combined_orders.csv
-- ============================================================================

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

