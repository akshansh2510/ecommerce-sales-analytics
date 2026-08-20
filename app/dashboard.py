import streamlit as st
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import datetime

# --- CONFIGURATION ---
st.set_page_config(page_title="E-commerce Analytics", layout="wide", page_icon="📊")

# --- DATABASE CONNECTION ---
@st.cache_resource
def get_db_connection():
    conn = sqlite3.connect('ecommerce.db', check_same_thread=False)
    return conn

conn = get_db_connection()

# --- DATA LOADING (CACHED) ---
@st.cache_data
def load_data():
    # We load base tables, heavy joins will be done in SQL where possible
    customers = pd.read_sql_query("SELECT * FROM customers", conn)
    orders = pd.read_sql_query("SELECT * FROM orders", conn)
    order_items = pd.read_sql_query("SELECT * FROM order_items", conn)
    products = pd.read_sql_query("SELECT * FROM products", conn)
    categories = pd.read_sql_query("SELECT * FROM categories", conn)
    
    # Pre-process dates
    orders['order_date'] = pd.to_datetime(orders['order_date'])
    customers['signup_date'] = pd.to_datetime(customers['signup_date'])
    
    # Create a unified sales dataframe for easy filtering
    items_prod = pd.merge(order_items, products, on='product_id')
    items_prod_cat = pd.merge(items_prod, categories, on='category_id')
    sales_df = pd.merge(items_prod_cat, orders, on='order_id')
    sales_df = pd.merge(sales_df, customers, on='customer_id')
    
    # Calculate item revenue
    sales_df['revenue'] = sales_df['quantity'] * sales_df['unit_price_at_purchase'] * (1 - sales_df['discount_pct'] / 100)
    
    return sales_df, customers, orders

sales_df, customers_df, orders_df = load_data()

# --- SIDEBAR FILTERS ---
st.sidebar.title("📊 Filter Dashboard")

# Date Range Filter
min_date = sales_df['order_date'].min().date()
max_date = sales_df['order_date'].max().date()

start_date, end_date = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Category Filter
categories_list = ["All"] + list(sales_df['category_name'].unique())
selected_category = st.sidebar.selectbox("Select Category", categories_list)

# Region/State Filter
regions_list = ["All"] + list(sales_df['state'].unique())
selected_region = st.sidebar.selectbox("Select Region (State)", regions_list)

# --- APPLY FILTERS ---
filtered_df = sales_df[
    (sales_df['order_date'].dt.date >= start_date) &
    (sales_df['order_date'].dt.date <= end_date)
]

if selected_category != "All":
    filtered_df = filtered_df[filtered_df['category_name'] == selected_category]
    
if selected_region != "All":
    filtered_df = filtered_df[filtered_df['state'] == selected_region]

# --- MAIN DASHBOARD ---
st.title("E-commerce Sales & Customer Analytics")
st.markdown("A comprehensive view of store performance and customer behavior.")

# --- KPI CARDS ---
st.subheader("Key Performance Indicators")
col1, col2, col3, col4 = st.columns(4)

total_revenue = filtered_df['revenue'].sum()
total_orders = filtered_df['order_id'].nunique()
active_customers = filtered_df['customer_id'].nunique()
aov = total_revenue / total_orders if total_orders > 0 else 0

col1.metric("Total Revenue", f"${total_revenue:,.2f}")
col2.metric("Total Orders", f"{total_orders:,}")
col3.metric("Active Customers", f"{active_customers:,}")
col4.metric("Average Order Value", f"${aov:,.2f}")

st.divider()

# --- CHARTS ---
col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    st.subheader("Revenue Trend Over Time")
    if not filtered_df.empty:
        revenue_trend = filtered_df.set_index('order_date').resample('ME')['revenue'].sum().reset_index()
        fig, ax = plt.subplots(figsize=(8, 4))
        sns.lineplot(data=revenue_trend, x='order_date', y='revenue', marker='o', ax=ax)
        ax.set_xlabel("Date")
        ax.set_ylabel("Revenue ($)")
        plt.xticks(rotation=45)
        st.pyplot(fig)
    else:
        st.write("No data for the selected filters.")

with col_chart2:
    st.subheader("Top 10 Products by Revenue")
    if not filtered_df.empty:
        top_products = filtered_df.groupby('product_name')['revenue'].sum().sort_values(ascending=False).head(10).reset_index()
        fig, ax = plt.subplots(figsize=(8, 4))
        sns.barplot(data=top_products, y='product_name', x='revenue', palette='viridis', ax=ax)
        ax.set_xlabel("Revenue ($)")
        ax.set_ylabel("")
        st.pyplot(fig)
    else:
        st.write("No data for the selected filters.")

st.divider()

# --- ADVANCED ANALYTICS ---
st.header("Customer Analytics")
col_adv1, col_adv2 = st.columns(2)

with col_adv1:
    st.subheader("RFM Segment Distribution")
    # Execute the RFM query directly via SQL for demonstration
    rfm_query = """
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
        CASE 
            WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2 THEN 'Champions'
            WHEN r_score >= 3 AND (f_score <= 2 OR m_score <= 2) THEN 'At Risk'
            WHEN r_score = 4 AND f_score = 4 THEN 'Lost'
            ELSE 'Regular'
        END AS rfm_segment,
        COUNT(customer_id) as num_customers
    FROM rfm_calc
    GROUP BY rfm_segment;
    """
    rfm_data = pd.read_sql_query(rfm_query, conn)
    
    fig, ax = plt.subplots(figsize=(6, 4))
    plt.pie(rfm_data['num_customers'], labels=rfm_data['rfm_segment'], autopct='%1.1f%%', startangle=140, cmap='Set2')
    st.pyplot(fig)

with col_adv2:
    st.subheader("Customer Retention (Cohort)")
    # Using the python pre-processed data for cohort heatmap for simplicity in Streamlit
    full_data = sales_df.copy()
    full_data['order_month'] = full_data['order_date'].dt.to_period('M')
    full_data['cohort_month'] = full_data['signup_date'].dt.to_period('M')
    cohort_data = full_data.groupby(['cohort_month', 'order_month'])['customer_id'].nunique().reset_index()
    cohort_data['period_number'] = (cohort_data['order_month'] - cohort_data['cohort_month']).apply(lambda x: x.n)
    cohort_data = cohort_data[cohort_data['period_number'] >= 0]
    cohort_pivot = cohort_data.pivot_table(index='cohort_month', columns='period_number', values='customer_id')
    cohort_sizes = cohort_pivot.iloc[:, 0]
    retention_matrix = cohort_pivot.divide(cohort_sizes, axis=0)
    
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.heatmap(retention_matrix.iloc[-10:, :10], annot=True, fmt='.0%', cmap='YlGnBu', vmin=0.0, vmax=0.5, ax=ax)
    ax.set_ylabel("Cohort Month")
    ax.set_xlabel("Months Since Signup")
    st.pyplot(fig)

st.divider()

# --- CUSTOMER LOOKUP (Stored Procedure Equivalent) ---
st.header("🔍 Customer Lookup Profile")
st.markdown("Enter a Customer ID to fetch their full order history.")

search_col, _ = st.columns([1, 2])
with search_col:
    lookup_id = st.text_input("Customer ID (e.g., 10, 55, 102)", value="")

if lookup_id:
    try:
        cust_id = int(lookup_id)
        # Fetch customer details
        cust_info = pd.read_sql_query(f"SELECT first_name, last_name, email, city, state FROM customers WHERE customer_id = {cust_id}", conn)
        
        if not cust_info.empty:
            st.success(f"Found Customer: {cust_info.iloc[0]['first_name']} {cust_info.iloc[0]['last_name']} ({cust_info.iloc[0]['email']}) - {cust_info.iloc[0]['city']}, {cust_info.iloc[0]['state']}")
            
            # Fetch order history (Equivalent to the requested stored procedure)
            history_query = f"""
            SELECT 
                o.order_id,
                o.order_date,
                o.order_status,
                SUM(oi.quantity * oi.unit_price_at_purchase * (1 - oi.discount_pct/100)) AS total_amount
            FROM orders o
            JOIN order_items oi ON o.order_id = oi.order_id
            WHERE o.customer_id = {cust_id}
            GROUP BY o.order_id, o.order_date, o.order_status
            ORDER BY o.order_date DESC;
            """
            history_df = pd.read_sql_query(history_query, conn)
            
            if not history_df.empty:
                st.dataframe(history_df, use_container_width=True)
            else:
                st.info("This customer has no orders.")
        else:
            st.error("Customer ID not found.")
    except ValueError:
        st.warning("Please enter a valid numeric Customer ID.")
