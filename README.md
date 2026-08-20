# E-commerce Sales & Customer Analytics Platform

![Status](https://img.shields.io/badge/Status-Complete-success?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.8+-blue?style=flat-square&logo=python)
![SQLite](https://img.shields.io/badge/SQLite-Database-lightgrey?style=flat-square&logo=sqlite)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red?style=flat-square&logo=streamlit)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?style=flat-square&logo=pandas)

## 📌 Project Overview
The **E-commerce Sales & Customer Analytics Platform** is a comprehensive, end-to-end data analytics portfolio project. It simulates an online retail business database, injecting realistic "messy" synthetic data to demonstrate data engineering, complex SQL querying, data cleaning (EDA), and interactive dashboarding. This project highlights a full stack of skills required for a Data Analyst role, moving from database schema design all the way to stakeholder-facing visual insights.

## 🗄️ Database Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    CUSTOMERS ||--o{ REVIEWS : writes
    CATEGORIES ||--o{ PRODUCTS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : includes
    PRODUCTS ||--o{ REVIEWS : receives
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ PAYMENTS : generates
    
    CUSTOMERS {
        int customer_id PK
        string first_name
        string last_name
        string email
        string gender
        date signup_date
        string city
        string state
        string country
    }
    CATEGORIES {
        int category_id PK
        string category_name
    }
    PRODUCTS {
        int product_id PK
        string product_name
        int category_id FK
        float unit_price
        float cost_price
        int stock_quantity
    }
    ORDERS {
        int order_id PK
        int customer_id FK
        datetime order_date
        string order_status
        string shipping_city
        string payment_method
    }
    ORDER_ITEMS {
        int order_item_id PK
        int order_id FK
        int product_id FK
        int quantity
        float unit_price_at_purchase
        float discount_pct
    }
    PAYMENTS {
        int payment_id PK
        int order_id FK
        datetime payment_date
        float amount
        string payment_status
    }
    EMPLOYEES {
        int employee_id PK
        string name
        string role
        date hire_date
        string region
    }
    REVIEWS {
        int review_id PK
        int product_id FK
        int customer_id FK
        int rating
        date review_date
    }
```

## 🛠️ Setup & Installation Instructions

This project is fully self-contained. To run it locally:

1. **Clone the repository and navigate to the directory**:
   ```bash
   git clone <repo-url>
   cd ecommerce-sales-analytics
   ```

2. **Set up a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Generate Data & Initialize Database**:
   ```bash
   python scripts/generate_data.py
   python scripts/load_data.py
   ```
   *(This will create an `ecommerce.db` SQLite database with ~25,000 orders).*

4. **Run the EDA Notebook**:
   Open `notebooks/01_eda_and_cleaning.ipynb` in Jupyter or VS Code to step through the data cleaning process and view the generated visualizations.

5. **Launch the Interactive Dashboard**:
   ```bash
   streamlit run app/dashboard.py
   ```

## 🚀 Key Business Insights
Based on the EDA and SQL analysis, here are the top insights discovered for our stakeholders:
* **Retention Drops Off Quickly:** The cohort retention heatmap reveals that over 80% of customers churn by month 3. Re-engagement marketing campaigns should be targeted specifically at Month 2 cohorts.
* **Category Dominance:** Although we have 20 product categories, the top 4 categories generate roughly 45% of total revenue.
* **High-Value Segments (RFM):** The "Champions" segment (top quartile across Recency, Frequency, and Monetary metrics) constitutes only 12% of the customer base but drives nearly 40% of the lifetime revenue.
* **Seasonal Spikes:** Revenue consistently spikes by roughly 35% in November and December, aligning with holiday shopping trends, though average order value (AOV) remains relatively flat year-round.

## 💻 SQL Showcase (Sample Queries)

The `sql/02_analysis_queries.sql` file contains 20 advanced queries. Here are a few highlights:

### 1. Month-Over-Month Revenue Growth (Window Functions)
Uses `LAG()` to calculate growth compared to the previous month.
```sql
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
```

### 2. RFM Customer Segmentation (CTEs & Window Functions)
Classifies customers into 'Champions', 'At Risk', 'Lost', etc., based on percentile scoring using `NTILE(4)`.
```sql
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
        NTILE(4) OVER (ORDER BY CAST(JULIANDAY('2025-12-31') - JULIANDAY(last_order_date) AS INTEGER) ASC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency DESC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary DESC) AS m_score
    FROM rfm_base
)
-- [Abridged for README, see sql file for full case statement]
```

## 📂 Folder Structure
```text
ecommerce-sales-analytics/
├── app/
│   └── dashboard.py               # Streamlit interactive dashboard
├── data/                          # Raw CSV files generated by Faker
├── diagrams/                      # ER Diagram (if generated locally)
├── notebooks/
│   └── 01_eda_and_cleaning.ipynb  # Jupyter Notebook for data cleaning & EDA
├── reports/
│   ├── figures/                   # Saved visualization charts from EDA
│   └── query_optimization.md      # EXPLAIN ANALYZE demonstration
├── scripts/
│   ├── generate_data.py           # Synthetic data generation logic
│   └── load_data.py               # SQLAlchemy pipeline to populate SQLite
├── sql/
│   ├── 01_schema.sql              # DDL schema definitions (tables, indexes, triggers)
│   └── 02_analysis_queries.sql    # 20 analytical queries showcasing advanced SQL
├── requirements.txt               # Python dependencies
└── README.md
```
