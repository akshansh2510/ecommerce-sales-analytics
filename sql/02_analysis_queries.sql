-- sql/02_analysis_queries.sql
-- E-commerce Analysis Queries

-- ==========================================
-- 1. BASIC JOINS & AGGREGATION
-- ==========================================

-- Q1: Total revenue, total orders, and average order value overall
SELECT 
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS total_revenue,
    SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) / COUNT(DISTINCT o.order_id) AS average_order_value
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id;

-- Q2: Revenue and order count per category
SELECT 
    c.category_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)), 2) AS total_revenue
FROM categories c
JOIN products p ON c.category_id = p.category_id
JOIN order_items oi ON p.product_id = oi.product_id
JOIN orders o ON oi.order_id = o.order_id
GROUP BY c.category_name
ORDER BY total_revenue DESC;

-- Q3: Top 10 customers by lifetime spend
SELECT 
    cu.customer_id,
    cu.first_name || ' ' || cu.last_name AS full_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)), 2) AS lifetime_spend
FROM customers cu
JOIN orders o ON cu.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY cu.customer_id, full_name
ORDER BY lifetime_spend DESC
LIMIT 10;

-- ==========================================
-- 2. WINDOW FUNCTIONS
-- ==========================================

-- Q4: Running total of monthly revenue
WITH monthly_revenue AS (
    SELECT 
        STRFTIME('%Y-%m', o.order_date) AS order_month, -- Postgres: TO_CHAR(order_date, 'YYYY-MM')
        SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    GROUP BY order_month
)
SELECT 
    order_month,
    ROUND(revenue, 2) AS monthly_revenue,
    ROUND(SUM(revenue) OVER (ORDER BY order_month ASC), 2) AS running_total
FROM monthly_revenue;

-- Q5: Rank products within each category by revenue
WITH product_revenue AS (
    SELECT 
        c.category_name,
        p.product_name,
        SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS revenue
    FROM categories c
    JOIN products p ON c.category_id = p.category_id
    JOIN order_items oi ON p.product_id = oi.product_id
    GROUP BY c.category_name, p.product_name
)
SELECT 
    category_name,
    product_name,
    ROUND(revenue, 2) AS revenue,
    RANK() OVER (PARTITION BY category_name ORDER BY revenue DESC) AS rank_in_category
FROM product_revenue;

-- Q6: Month-over-month revenue growth %
WITH monthly_revenue AS (
    SELECT 
        STRFTIME('%Y-%m', o.order_date) AS order_month,
        SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    GROUP BY order_month
)
SELECT 
    order_month,
    ROUND(revenue, 2) AS revenue,
    ROUND(LAG(revenue) OVER (ORDER BY order_month ASC), 2) AS prev_month_revenue,
    ROUND(((revenue - LAG(revenue) OVER (ORDER BY order_month ASC)) / LAG(revenue) OVER (ORDER BY order_month ASC)) * 100, 2) AS mom_growth_pct
FROM monthly_revenue;

-- Q7: Each customer's order number in sequence and days since previous order
WITH customer_orders AS (
    SELECT 
        customer_id,
        order_id,
        order_date,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date ASC) AS order_sequence_num,
        LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date ASC) AS prev_order_date
    FROM orders
)
SELECT 
    customer_id,
    order_id,
    order_date,
    order_sequence_num,
    prev_order_date,
    CAST(JULIANDAY(order_date) - JULIANDAY(prev_order_date) AS INTEGER) AS days_since_prev_order -- Postgres: EXTRACT(DAY FROM order_date - prev_order_date)
FROM customer_orders
WHERE order_sequence_num <= 5; -- Limiting output for readability

-- ==========================================
-- 3. CTEs & SUBQUERIES
-- ==========================================

-- Q8: RFM segmentation (Recency, Frequency, Monetary)
WITH rfm_base AS (
    SELECT 
        cu.customer_id,
        MAX(o.order_date) AS last_order_date,
        COUNT(DISTINCT o.order_id) AS frequency,
        SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS monetary
    FROM customers cu
    JOIN orders o ON cu.customer_id = o.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    GROUP BY cu.customer_id
),
rfm_calc AS (
    SELECT 
        customer_id,
        CAST(JULIANDAY('2025-12-31') - JULIANDAY(last_order_date) AS INTEGER) AS recency_days,
        frequency,
        monetary,
        NTILE(4) OVER (ORDER BY CAST(JULIANDAY('2025-12-31') - JULIANDAY(last_order_date) AS INTEGER) ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency DESC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary DESC) AS m_score
    FROM rfm_base
)
SELECT 
    customer_id,
    recency_days,
    frequency,
    ROUND(monetary, 2) AS monetary,
    r_score, f_score, m_score,
    CASE 
        WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2 THEN 'Champions'
        WHEN r_score >= 3 AND (f_score <= 2 OR m_score <= 2) THEN 'At Risk'
        WHEN r_score = 4 AND f_score = 4 THEN 'Lost'
        ELSE 'Regular'
    END AS rfm_segment
FROM rfm_calc;

-- Q9: Customers whose total spend is above the average customer spend
SELECT 
    customer_id,
    SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS total_spend
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY customer_id
HAVING total_spend > (
    SELECT SUM(quantity * unit_price_at_purchase * (1 - discount_pct/100)) / COUNT(DISTINCT customer_id)
    FROM orders o2 JOIN order_items oi2 ON o2.order_id = oi2.order_id
)
ORDER BY total_spend DESC;

-- Q10: Products that have never been ordered
SELECT 
    p.product_id,
    p.product_name,
    c.category_name
FROM products p
LEFT JOIN order_items oi ON p.product_id = oi.product_id
JOIN categories c ON p.category_id = c.category_id
WHERE oi.order_item_id IS NULL;

-- ==========================================
-- 4. COHORT & RETENTION ANALYSIS
-- ==========================================

-- Q11: Monthly cohort table (Retention)
WITH cohort_items AS (
    SELECT 
        customer_id,
        MIN(STRFTIME('%Y-%m', order_date)) AS cohort_month
    FROM orders
    GROUP BY customer_id
),
user_activities AS (
    SELECT 
        o.customer_id,
        STRFTIME('%Y-%m', o.order_date) AS activity_month,
        c.cohort_month,
        (CAST(SUBSTR(STRFTIME('%Y-%m', o.order_date), 1, 4) AS INTEGER) - CAST(SUBSTR(c.cohort_month, 1, 4) AS INTEGER)) * 12 +
        (CAST(SUBSTR(STRFTIME('%Y-%m', o.order_date), 6, 2) AS INTEGER) - CAST(SUBSTR(c.cohort_month, 6, 2) AS INTEGER)) AS month_number
    FROM orders o
    JOIN cohort_items c ON o.customer_id = c.customer_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(DISTINCT customer_id) AS num_users
    FROM cohort_items
    GROUP BY cohort_month
),
retention AS (
    SELECT 
        cohort_month,
        month_number,
        COUNT(DISTINCT customer_id) AS num_users
    FROM user_activities
    GROUP BY cohort_month, month_number
)
SELECT 
    r.cohort_month,
    s.num_users AS total_cohort_size,
    r.month_number,
    r.num_users AS active_users,
    ROUND(CAST(r.num_users AS FLOAT) / s.num_users * 100, 2) AS retention_pct
FROM retention r
JOIN cohort_size s ON r.cohort_month = s.cohort_month
WHERE r.month_number <= 12
ORDER BY r.cohort_month, r.month_number;

-- ==========================================
-- 5. BUSINESS-SPECIFIC
-- ==========================================

-- Q12: Best-selling product per region per quarter
WITH quarterly_sales AS (
    SELECT 
        e.region,
        STRFTIME('%Y-Q', o.order_date) || ((CAST(STRFTIME('%m', o.order_date) AS INTEGER) + 2) / 3) AS quarter, -- SQLite workaround for Quarter
        p.product_name,
        SUM(oi.quantity) AS total_sold,
        RANK() OVER (PARTITION BY e.region, STRFTIME('%Y-Q', o.order_date) || ((CAST(STRFTIME('%m', o.order_date) AS INTEGER) + 2) / 3) ORDER BY SUM(oi.quantity) DESC) AS rnk
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    JOIN products p ON oi.product_id = p.product_id
    JOIN customers cu ON o.customer_id = cu.customer_id
    JOIN employees e ON cu.state = e.region -- Assuming region maps roughly, but generating logic was simple. For demo, we just join.
    GROUP BY e.region, quarter, p.product_name
)
SELECT region, quarter, product_name, total_sold
FROM quarterly_sales
WHERE rnk = 1;

-- Q13: Customer churn flag (no orders in last 90 days vs active)
WITH latest_orders AS (
    SELECT 
        customer_id,
        MAX(order_date) AS last_order_date
    FROM orders
    GROUP BY customer_id
)
SELECT 
    customer_id,
    last_order_date,
    CASE 
        WHEN CAST(JULIANDAY('2025-12-31') - JULIANDAY(last_order_date) AS INTEGER) > 90 THEN 'Churned'
        ELSE 'Active'
    END AS churn_status
FROM latest_orders;

-- Q14: Average delivery/payment success rate by payment method
SELECT 
    payment_method,
    COUNT(order_id) AS total_orders,
    SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END) AS successful_payments,
    ROUND(CAST(SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END) AS FLOAT) / COUNT(order_id) * 100, 2) AS payment_success_rate_pct
FROM payments p
JOIN orders o USING (order_id)
GROUP BY payment_method;

-- Q15: Year-over-year revenue growth by category
WITH yearly_revenue AS (
    SELECT 
        c.category_name,
        STRFTIME('%Y', o.order_date) AS sales_year,
        SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS revenue
    FROM categories c
    JOIN products p ON c.category_id = p.category_id
    JOIN order_items oi ON p.product_id = oi.product_id
    JOIN orders o ON oi.order_id = o.order_id
    GROUP BY c.category_name, sales_year
)
SELECT 
    category_name,
    sales_year,
    ROUND(revenue, 2) AS revenue,
    ROUND(LAG(revenue) OVER (PARTITION BY category_name ORDER BY sales_year ASC), 2) AS prev_year_revenue,
    ROUND(((revenue - LAG(revenue) OVER (PARTITION BY category_name ORDER BY sales_year ASC)) / LAG(revenue) OVER (PARTITION BY category_name ORDER BY sales_year ASC)) * 100, 2) AS yoy_growth_pct
FROM yearly_revenue;

-- Q16: Employees ranked by revenue generated (Assuming employees are linked to customers via region)
SELECT 
    e.employee_id,
    e.name AS employee_name,
    e.role,
    e.region,
    ROUND(SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)), 2) AS revenue_generated,
    RANK() OVER (ORDER BY SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) DESC) AS revenue_rank
FROM employees e
JOIN customers cu ON e.region = cu.state -- Simplified mapping for demo
JOIN orders o ON cu.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY e.employee_id, e.name, e.role, e.region;


-- ==========================================
-- 6. DATABASE OBJECTS
-- ==========================================

-- Q17: VIEW for Customer Lifetime Value
CREATE VIEW IF NOT EXISTS vw_customer_lifetime_value AS
SELECT 
    cu.customer_id,
    cu.first_name,
    cu.last_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)), 2) AS lifetime_spend
FROM customers cu
JOIN orders o ON cu.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY cu.customer_id, cu.first_name, cu.last_name;

-- Q18: STORED PROCEDURE for full order history
/*
NOTE: SQLite does not support stored procedures.
Below is the PostgreSQL syntax for this requirement.

CREATE OR REPLACE FUNCTION get_customer_order_history(p_customer_id INT)
RETURNS TABLE (
    order_id INT,
    order_date TIMESTAMP,
    order_status VARCHAR,
    total_amount DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        o.order_id,
        o.order_date,
        o.order_status,
        SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS total_amount
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.customer_id = p_customer_id
    GROUP BY o.order_id, o.order_date, o.order_status
    ORDER BY o.order_date DESC;
END;
$$ LANGUAGE plpgsql;

-- Usage in PostgreSQL:
-- SELECT * FROM get_customer_order_history(123);
*/

-- Q19: TRIGGER to update products.stock_quantity
CREATE TRIGGER IF NOT EXISTS trg_update_stock
AFTER INSERT ON order_items
BEGIN
    UPDATE products
    SET stock_quantity = stock_quantity - NEW.quantity
    WHERE product_id = NEW.product_id;
END;
