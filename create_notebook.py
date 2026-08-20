import nbformat as nbf

nb = nbf.v4.new_notebook()

text_intro = """\
# E-commerce Sales & Customer Analytics Platform: EDA & Data Cleaning
This notebook connects to the SQLite database, pulls raw data, performs data cleaning, and generates key visualizations for Exploratory Data Analysis (EDA).
"""

code_imports = """\
import pandas as pd
import numpy as np
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Create figures directory if it doesn't exist
os.makedirs('../reports/figures', exist_ok=True)

# Set plotting style
sns.set_theme(style="whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)
"""

text_connect = "## 1. Database Connection & Data Extraction"

code_connect = """\
# Connect to SQLite database
conn = sqlite3.connect('../ecommerce.db')

# Load tables into DataFrames
customers = pd.read_sql_query("SELECT * FROM customers", conn)
orders = pd.read_sql_query("SELECT * FROM orders", conn)
order_items = pd.read_sql_query("SELECT * FROM order_items", conn)
products = pd.read_sql_query("SELECT * FROM products", conn)
categories = pd.read_sql_query("SELECT * FROM categories", conn)
reviews = pd.read_sql_query("SELECT * FROM reviews", conn)

# Close connection for now
conn.close()

print(f"Loaded {len(customers)} customers, {len(orders)} orders, {len(order_items)} order items.")
"""

text_clean = "## 2. Data Cleaning"

code_clean = """\
# 2.1 Handling Missing Values in Customers
print("Missing values before cleaning:\\n", customers.isnull().sum())

# Fill missing cities with 'Unknown'
customers['city'].fillna('Unknown', inplace=True)
# Fill missing emails with a placeholder (though normally we might drop them if email is critical)
customers['email'].fillna('no-email@example.com', inplace=True)

print("\\nMissing values after cleaning:\\n", customers.isnull().sum())

# 2.2 Handling Duplicates
# We deliberately injected duplicate customer profiles (same name, same location)
# Let's identify and drop them, keeping the first occurrence.
subset_cols = ['first_name', 'last_name', 'city', 'state']
duplicates = customers.duplicated(subset=subset_cols, keep=False)
print(f"\\nFound {duplicates.sum()} duplicate customer records.")

# Drop duplicates keeping the first entry
customers_cleaned = customers.drop_duplicates(subset=subset_cols, keep='first')
print(f"Customers after dropping duplicates: {len(customers_cleaned)}")

# 2.3 Handling Invalid Rows in Order Items
# We injected some negative/zero quantities
invalid_items = order_items[order_items['quantity'] <= 0]
print(f"\\nFound {len(invalid_items)} order items with invalid quantities.")

# Filter out invalid quantities
order_items_cleaned = order_items[order_items['quantity'] > 0]
print(f"Order items after removing invalid quantities: {len(order_items_cleaned)}")

# 2.4 Fixing Inconsistent Casing in Categories
print("\\nCategories before cleaning:")
print(categories['category_name'].values)

# Standardize category names to Title Case
categories['category_name'] = categories['category_name'].str.title()

print("\\nCategories after cleaning:")
print(categories['category_name'].values)
"""

text_eda = "## 3. Exploratory Data Analysis (EDA)"

code_eda1 = """\
# Merge data for EDA
orders['order_date'] = pd.to_datetime(orders['order_date'])
# Calculate total order item value
order_items_cleaned['item_total'] = order_items_cleaned['quantity'] * order_items_cleaned['unit_price_at_purchase'] * (1 - order_items_cleaned['discount_pct'] / 100)

# Merge items with products and categories
items_merged = order_items_cleaned.merge(products, on='product_id').merge(categories, on='category_id')
# Merge with orders to get dates
sales_data = items_merged.merge(orders, on='order_id')
# Merge with customers for regional data
full_data = sales_data.merge(customers_cleaned, on='customer_id')
"""

code_eda2 = """\
# 1. Monthly Revenue Trend
monthly_revenue = sales_data.set_index('order_date').resample('ME')['item_total'].sum().reset_index()

plt.figure(figsize=(12, 6))
sns.lineplot(data=monthly_revenue, x='order_date', y='item_total', marker='o')
plt.title('Monthly Revenue Trend')
plt.xlabel('Date')
plt.ylabel('Revenue ($)')
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('../reports/figures/1_monthly_revenue_trend.png')
plt.show()
"""

code_eda3 = """\
# 2. Top 10 Products by Revenue
top_products = sales_data.groupby('product_name')['item_total'].sum().sort_values(ascending=False).head(10).reset_index()

plt.figure(figsize=(12, 6))
sns.barplot(data=top_products, x='item_total', y='product_name', hue='product_name', legend=False, palette='viridis')
plt.title('Top 10 Products by Revenue')
plt.xlabel('Revenue ($)')
plt.ylabel('Product Name')
plt.tight_layout()
plt.savefig('../reports/figures/2_top_10_products.png')
plt.show()
"""

code_eda4 = """\
# 3. Category-wise Sales Share
category_sales = sales_data.groupby('category_name')['item_total'].sum().sort_values(ascending=False).reset_index()

plt.figure(figsize=(10, 8))
plt.pie(category_sales['item_total'], labels=category_sales['category_name'], autopct='%1.1f%%', startangle=140, colors=plt.cm.tab20.colors)
plt.title('Revenue Share by Category')
plt.axis('equal')
plt.tight_layout()
plt.savefig('../reports/figures/3_category_sales_share.png')
plt.show()
"""

code_eda5 = """\
# 4. Customer Signup Trend
customers_cleaned['signup_date'] = pd.to_datetime(customers_cleaned['signup_date'])
signups_monthly = customers_cleaned.set_index('signup_date').resample('ME').size().reset_index(name='signups')

plt.figure(figsize=(12, 6))
sns.lineplot(data=signups_monthly, x='signup_date', y='signups', color='green', marker='s')
plt.title('Customer Signup Trend (Monthly)')
plt.xlabel('Date')
plt.ylabel('Number of Signups')
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('../reports/figures/4_customer_signup_trend.png')
plt.show()
"""

code_eda6 = """\
# 5. Average Order Value (AOV) Over Time
aov_monthly = sales_data.groupby([pd.Grouper(key='order_date', freq='ME'), 'order_id'])['item_total'].sum().reset_index()
aov_trend = aov_monthly.groupby('order_date')['item_total'].mean().reset_index()

plt.figure(figsize=(12, 6))
sns.lineplot(data=aov_trend, x='order_date', y='item_total', color='purple', marker='^')
plt.title('Average Order Value (AOV) Over Time')
plt.xlabel('Date')
plt.ylabel('AOV ($)')
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('../reports/figures/5_aov_trend.png')
plt.show()
"""

code_eda7 = """\
# 6. Rating Distribution
plt.figure(figsize=(8, 5))
sns.countplot(data=reviews, x='rating', palette='coolwarm')
plt.title('Product Rating Distribution')
plt.xlabel('Rating (1-5 Stars)')
plt.ylabel('Count')
plt.tight_layout()
plt.savefig('../reports/figures/6_rating_distribution.png')
plt.show()
"""

code_eda8 = """\
# 7. Regional Sales Heatmap (State-level)
state_sales = full_data.groupby('state')['item_total'].sum().reset_index()
top_states = state_sales.sort_values('item_total', ascending=False).head(15)

plt.figure(figsize=(12, 6))
sns.barplot(data=top_states, x='state', y='item_total', hue='state', legend=False, palette='magma')
plt.title('Top 15 States by Total Revenue')
plt.xlabel('State')
plt.ylabel('Revenue ($)')
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('../reports/figures/7_regional_sales.png')
plt.show()
"""

code_eda9 = """\
# 8. Cohort Retention Heatmap
# Define cohort as signup month
full_data['order_date'] = pd.to_datetime(full_data['order_date'])
full_data['signup_date'] = pd.to_datetime(full_data['signup_date'])
full_data['order_month'] = full_data['order_date'].dt.to_period('M')
full_data['cohort_month'] = full_data['signup_date'].dt.to_period('M')

# Group by cohort and order month
cohort_data = full_data.groupby(['cohort_month', 'order_month'])['customer_id'].nunique().reset_index()

# Calculate distance between cohort month and order month
cohort_data['period_number'] = (cohort_data['order_month'] - cohort_data['cohort_month']).apply(lambda x: x.n)

# Filter out negative periods (orders before signup - shouldn't happen but just in case due to random data)
cohort_data = cohort_data[cohort_data['period_number'] >= 0]

# Pivot table
cohort_pivot = cohort_data.pivot_table(index='cohort_month', columns='period_number', values='customer_id')

# Convert to percentages
cohort_sizes = cohort_pivot.iloc[:, 0]
retention_matrix = cohort_pivot.divide(cohort_sizes, axis=0)

plt.figure(figsize=(16, 10))
sns.heatmap(retention_matrix.iloc[:15, :15], annot=True, fmt='.0%', cmap='YlGnBu', vmin=0.0, vmax=0.5)
plt.title('Customer Retention Cohort Heatmap (First 15 Cohorts)')
plt.ylabel('Cohort Month')
plt.xlabel('Months Since Signup')
plt.tight_layout()
plt.savefig('../reports/figures/8_cohort_retention.png')
plt.show()
"""

nb['cells'] = [
    nbf.v4.new_markdown_cell(text_intro),
    nbf.v4.new_code_cell(code_imports),
    nbf.v4.new_markdown_cell(text_connect),
    nbf.v4.new_code_cell(code_connect),
    nbf.v4.new_markdown_cell(text_clean),
    nbf.v4.new_code_cell(code_clean),
    nbf.v4.new_markdown_cell(text_eda),
    nbf.v4.new_code_cell(code_eda1),
    nbf.v4.new_code_cell(code_eda2),
    nbf.v4.new_code_cell(code_eda3),
    nbf.v4.new_code_cell(code_eda4),
    nbf.v4.new_code_cell(code_eda5),
    nbf.v4.new_code_cell(code_eda6),
    nbf.v4.new_code_cell(code_eda7),
    nbf.v4.new_code_cell(code_eda8),
    nbf.v4.new_code_cell(code_eda9)
]

with open('notebooks/01_eda_and_cleaning.ipynb', 'w') as f:
    nbf.write(nb, f)
print("Notebook created successfully.")
