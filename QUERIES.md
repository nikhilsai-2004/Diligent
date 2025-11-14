# E-commerce Database Analytical Queries

This document contains SQL queries for analyzing the `ecommerce.db` database, along with export commands and optimization suggestions.

---

## Query 1: Monthly Sales Summary (Last 12 Months)

**Description:** Aggregates sales data by month for the past 12 months, excluding cancelled orders.

**CSV Header:** `year,month,total_orders,total_revenue,avg_order_value`

**SQL:**
```sql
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
```

**Suggested Index:**
```sql
CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date);
```

**Export Command:**
```bash
sqlite3 -header -csv ecommerce.db "SELECT strftime('%Y', order_date) AS year, strftime('%m', order_date) AS month, COUNT(DISTINCT o.order_id) AS total_orders, ROUND(SUM(o.total_amount), 2) AS total_revenue, ROUND(AVG(o.total_amount), 2) AS avg_order_value FROM orders o WHERE o.order_date >= date('now', '-12 months') AND o.order_status != 'Cancelled' GROUP BY year, month ORDER BY year DESC, month DESC;" > report_monthly_sales.csv
```

---

## Query 2: Top 10 Customers by Revenue (Last 12 Months)

**Description:** Identifies the highest-spending customers in the past year, ranked by total revenue.

**CSV Header:** `customer_id,full_name,country,total_spent,total_orders`

**SQL:**
```sql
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
```

**Suggested Index:** Uses existing indexes (`idx_orders_customer`, `idx_orders_date` if created for Query 1).

**Export Command:**
```bash
sqlite3 -header -csv ecommerce.db "SELECT c.customer_id, c.full_name, c.country, ROUND(SUM(o.total_amount), 2) AS total_spent, COUNT(DISTINCT o.order_id) AS total_orders FROM customers c INNER JOIN orders o ON c.customer_id = o.customer_id WHERE o.order_date >= date('now', '-12 months') AND o.order_status != 'Cancelled' GROUP BY c.customer_id, c.full_name, c.country ORDER BY total_spent DESC LIMIT 10;" > report_top_customers.csv
```

---

## Query 3: Top 10 Products by Quantity Sold (All Time)

**Description:** Shows best-selling products ranked by total units sold across all time, excluding cancelled orders.

**CSV Header:** `product_id,product_name,category,total_quantity_sold,total_revenue`

**SQL:**
```sql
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
```

**Suggested Index:** Uses existing index (`idx_order_items_product`).

**Export Command:**
```bash
sqlite3 -header -csv ecommerce.db "SELECT p.product_id, p.product_name, p.category, SUM(oi.quantity) AS total_quantity_sold, ROUND(SUM(oi.total_price), 2) AS total_revenue FROM products p INNER JOIN order_items oi ON p.product_id = oi.product_id INNER JOIN orders o ON oi.order_id = o.order_id WHERE o.order_status != 'Cancelled' GROUP BY p.product_id, p.product_name, p.category ORDER BY total_quantity_sold DESC LIMIT 10;" > report_top_products.csv
```

---

## Query 4: Orders with Inconsistent Totals (Verification)

**Description:** Verifies order totals match the sum of order items (should return zero rows after ingestion fixes).

**CSV Header:** `order_id,recorded_total,recalculated_total`

**SQL:**
```sql
SELECT 
    o.order_id,
    o.total_amount AS recorded_total,
    ROUND(IFNULL(SUM(oi.total_price), 0.0), 2) AS recalculated_total
FROM orders o
LEFT JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.order_id, o.total_amount
HAVING ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) > 0.01
ORDER BY ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) DESC;
```

**Suggested Index:** Uses existing index (`idx_order_items_order`).

**Export Command:**
```bash
sqlite3 -header -csv ecommerce.db "SELECT o.order_id, o.total_amount AS recorded_total, ROUND(IFNULL(SUM(oi.total_price), 0.0), 2) AS recalculated_total FROM orders o LEFT JOIN order_items oi ON o.order_id = oi.order_id GROUP BY o.order_id, o.total_amount HAVING ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) > 0.01 ORDER BY ABS(o.total_amount - IFNULL(SUM(oi.total_price), 0.0)) DESC;" > report_inconsistent_totals.csv
```

---

## Query 5: Product Reviews Summary (Products with at least 20 reviews)

**Description:** Aggregates review statistics for products with significant review volume (20+ reviews).

**CSV Header:** `product_id,product_name,review_count,avg_rating`

**SQL:**
```sql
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
```

**Suggested Index:** Uses existing index (`idx_reviews_product`).

**Export Command:**
```bash
sqlite3 -header -csv ecommerce.db "SELECT p.product_id, p.product_name, COUNT(r.review_id) AS review_count, ROUND(AVG(r.rating), 2) AS avg_rating FROM products p INNER JOIN reviews r ON p.product_id = r.product_id GROUP BY p.product_id, p.product_name HAVING COUNT(r.review_id) >= 20 ORDER BY review_count DESC, avg_rating DESC;" > report_product_reviews.csv
```

---

## Query 6: Combined Order Report with Top Product

**Description:** Comprehensive order view including customer info, item count, order total, and the product with highest quantity in each order.

**CSV Header:** `order_id,order_date,customer_id,full_name,number_of_items,order_total,top_1_product`

**SQL:**
```sql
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
```

**Suggested Index:** Uses existing indexes (`idx_orders_customer`, `idx_order_items_order`, `idx_order_items_product`).

**Export Command:**
```bash
sqlite3 -header -csv ecommerce.db "WITH order_item_quantities AS (SELECT oi.order_id, oi.product_id, oi.quantity, p.product_name, ROW_NUMBER() OVER (PARTITION BY oi.order_id ORDER BY oi.quantity DESC, oi.product_id) AS rn FROM order_items oi INNER JOIN products p ON oi.product_id = p.product_id), top_product_per_order AS (SELECT order_id, product_name AS top_1_product FROM order_item_quantities WHERE rn = 1) SELECT o.order_id, o.order_date, o.customer_id, c.full_name, COUNT(DISTINCT oi.item_id) AS number_of_items, ROUND(o.total_amount, 2) AS order_total, tpo.top_1_product FROM orders o INNER JOIN customers c ON o.customer_id = c.customer_id LEFT JOIN order_items oi ON o.order_id = oi.order_id LEFT JOIN top_product_per_order tpo ON o.order_id = tpo.order_id GROUP BY o.order_id, o.order_date, o.customer_id, c.full_name, o.total_amount, tpo.top_1_product ORDER BY o.order_date DESC, o.order_id;" > report_combined_orders.csv
```

---

## Running All Queries

To run all queries from the `query.sql` file:

```bash
sqlite3 ecommerce.db < query.sql
```

To run individual queries interactively:

```bash
sqlite3 ecommerce.db
```

Then paste and execute the SQL for the desired query.

---

## Creating Additional Indexes

For optimal performance, create the date index if not already present:

```bash
sqlite3 ecommerce.db "CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date);"
```

