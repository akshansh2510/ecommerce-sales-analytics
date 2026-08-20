import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta
import os

# Set seed for reproducibility
Faker.seed(42)
np.random.seed(42)
random.seed(42)

fake = Faker()

# Configuration
NUM_CUSTOMERS = 2000
NUM_CATEGORIES = 20
NUM_PRODUCTS = 300
NUM_ORDERS = 25000
NUM_EMPLOYEES = 10
NUM_REVIEWS = 5000

# Constants
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2025, 12, 31)

def generate_customers():
    print("Generating customers...")
    customers = []
    genders = ['Male', 'Female', 'Other', 'Prefer not to say']
    
    for i in range(1, NUM_CUSTOMERS + 1):
        customers.append({
            'customer_id': i,
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'email': fake.unique.email(),
            'gender': random.choice(genders),
            'signup_date': fake.date_between(start_date=START_DATE, end_date=END_DATE),
            'city': fake.city(),
            'state': fake.state(),
            'country': 'USA' # Simplifying to USA for regional analysis
        })
    
    df = pd.DataFrame(customers)
    
    # Introduce messiness: missing values
    missing_email_idx = df.sample(frac=0.03).index
    df.loc[missing_email_idx, 'email'] = np.nan
    
    missing_city_idx = df.sample(frac=0.02).index
    df.loc[missing_city_idx, 'city'] = np.nan
    
    # Introduce messiness: duplicate customer profiles (new ID, same other info)
    # This simulates a user signing up twice without violating PK/UNIQUE constraints
    # (since we make the email missing or slightly different)
    duplicates = df.sample(n=5).copy()
    duplicates['customer_id'] = range(NUM_CUSTOMERS + 1, NUM_CUSTOMERS + 6)
    duplicates['email'] = duplicates['email'].apply(lambda x: "dup_" + str(x) if pd.notnull(x) else x)
    df = pd.concat([df, duplicates], ignore_index=True)
    
    
    return df

def generate_categories():
    print("Generating categories...")
    categories = [
        "Electronics", "Clothing", "Home & Kitchen", "Sports & Outdoors", 
        "Beauty & Personal Care", "Books", "Toys & Games", "Health & Household", 
        "Automotive", "Grocery", "Pet Supplies", "Office Products", 
        "Tools & Home Improvement", "Baby", "Industrial & Scientific", 
        "Musical Instruments", "Arts, Crafts & Sewing", "Video Games", 
        "Jewelry", "Software"
    ]
    
    df = pd.DataFrame({
        'category_id': range(1, len(categories) + 1),
        'category_name': categories
    })
    
    # Introduce messiness: inconsistent casing
    inconsistent_idx = df.sample(n=2).index
    df.loc[inconsistent_idx, 'category_name'] = df.loc[inconsistent_idx, 'category_name'].str.lower()
    
    return df

def generate_products(categories_df):
    print("Generating products...")
    products = []
    for i in range(1, NUM_PRODUCTS + 1):
        cost = round(random.uniform(5.0, 500.0), 2)
        price = round(cost * random.uniform(1.2, 2.5), 2)
        
        products.append({
            'product_id': i,
            'product_name': fake.catch_phrase(),
            'category_id': random.choice(categories_df['category_id']),
            'unit_price': price,
            'cost_price': cost,
            'stock_quantity': random.randint(0, 1000)
        })
    return pd.DataFrame(products)

def generate_employees():
    print("Generating employees...")
    roles = ['Sales Rep', 'Support Agent', 'Regional Manager']
    regions = ['Northeast', 'Southeast', 'Midwest', 'Southwest', 'West']
    
    employees = []
    for i in range(1, NUM_EMPLOYEES + 1):
        employees.append({
            'employee_id': i,
            'name': fake.name(),
            'role': random.choice(roles),
            'hire_date': fake.date_between(start_date=START_DATE, end_date=END_DATE),
            'region': random.choice(regions)
        })
    return pd.DataFrame(employees)

def generate_orders_and_items(customers_df, products_df):
    print("Generating orders and items...")
    orders = []
    order_items = []
    payments = []
    
    statuses = ['Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled', 'Returned']
    # Bias towards Delivered
    status_weights = [0.05, 0.05, 0.1, 0.7, 0.05, 0.05]
    
    payment_methods = ['Credit Card', 'Debit Card', 'PayPal', 'Stripe', 'Crypto']
    
    customer_ids = customers_df['customer_id'].dropna().unique()
    product_pool = products_df.to_dict('records')
    
    item_id_counter = 1
    payment_id_counter = 1
    
    # Helper to generate dates with seasonality (more orders in Nov/Dec)
    def random_date_with_seasonality():
        while True:
            dt = fake.date_time_between(start_date=START_DATE, end_date=END_DATE)
            # 30% chance to be in Nov/Dec
            if random.random() < 0.30:
                if dt.month in [11, 12]:
                    return dt
            else:
                if dt.month not in [11, 12]:
                    return dt

    for order_id in range(1, NUM_ORDERS + 1):
        order_date = random_date_with_seasonality()
        status = random.choices(statuses, weights=status_weights)[0]
        
        order = {
            'order_id': order_id,
            'customer_id': random.choice(customer_ids),
            'order_date': order_date,
            'order_status': status,
            'shipping_city': fake.city(),
            'payment_method': random.choice(payment_methods)
        }
        orders.append(order)
        
        # Generate 1 to 4 items per order
        num_items = random.randint(1, 4)
        order_total = 0
        
        for _ in range(num_items):
            prod = random.choice(product_pool)
            qty = random.randint(1, 5)
            
            # Introduce messiness: Negative or zero quantities (~0.1% chance)
            if random.random() < 0.001:
                qty = random.choice([-1, 0])
                
            discount = random.choice([0.0, 0.0, 0.0, 5.0, 10.0, 15.0])
            price = prod['unit_price']
            
            order_items.append({
                'order_item_id': item_id_counter,
                'order_id': order_id,
                'product_id': prod['product_id'],
                'quantity': qty,
                'unit_price_at_purchase': price,
                'discount_pct': discount
            })
            
            if qty > 0:
                order_total += (price * qty) * (1 - discount/100)
            item_id_counter += 1
            
        # Generate payment
        pay_status = 'Success'
        if status == 'Cancelled':
            pay_status = random.choice(['Failed', 'Refunded'])
        elif status == 'Returned':
            pay_status = 'Refunded'
        elif status == 'Pending':
            pay_status = 'Pending'
        else:
             # Small chance of failure even if order is somehow marked processing
             if random.random() < 0.02:
                 pay_status = 'Failed'
                 
        payments.append({
            'payment_id': payment_id_counter,
            'order_id': order_id,
            'payment_date': order_date + timedelta(minutes=random.randint(1, 60)),
            'amount': round(order_total, 2),
            'payment_status': pay_status
        })
        payment_id_counter += 1

    return pd.DataFrame(orders), pd.DataFrame(order_items), pd.DataFrame(payments)

def generate_reviews(customers_df, products_df):
    print("Generating reviews...")
    reviews = []
    customer_ids = customers_df['customer_id'].dropna().unique()
    product_ids = products_df['product_id'].tolist()
    
    # Ratings skewed positive
    rating_choices = [1, 2, 3, 4, 5]
    rating_weights = [0.05, 0.05, 0.1, 0.3, 0.5]
    
    for i in range(1, NUM_REVIEWS + 1):
        reviews.append({
            'review_id': i,
            'product_id': random.choice(product_ids),
            'customer_id': random.choice(customer_ids),
            'rating': random.choices(rating_choices, weights=rating_weights)[0],
            'review_date': fake.date_between(start_date=START_DATE, end_date=END_DATE)
        })
    return pd.DataFrame(reviews)

def main():
    print("Starting data generation...")
    os.makedirs('data', exist_ok=True)
    
    customers_df = generate_customers()
    categories_df = generate_categories()
    products_df = generate_products(categories_df)
    employees_df = generate_employees()
    orders_df, order_items_df, payments_df = generate_orders_and_items(customers_df, products_df)
    reviews_df = generate_reviews(customers_df, products_df)
    
    print("Saving to CSV...")
    customers_df.to_csv('data/customers.csv', index=False)
    categories_df.to_csv('data/categories.csv', index=False)
    products_df.to_csv('data/products.csv', index=False)
    employees_df.to_csv('data/employees.csv', index=False)
    orders_df.to_csv('data/orders.csv', index=False)
    order_items_df.to_csv('data/order_items.csv', index=False)
    payments_df.to_csv('data/payments.csv', index=False)
    reviews_df.to_csv('data/reviews.csv', index=False)
    
    print("Data generation complete! Files saved to /data directory.")

if __name__ == "__main__":
    main()
