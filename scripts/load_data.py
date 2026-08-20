import pandas as pd
import sqlite3
from sqlalchemy import create_engine
import os

DB_PATH = 'ecommerce.db'
SCHEMA_PATH = 'sql/01_schema.sql'
DATA_DIR = 'data'

def init_db():
    print("Initializing database schema...")
    # Read schema
    with open(SCHEMA_PATH, 'r') as f:
        schema_sql = f.read()
        
    # Connect and execute schema
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # SQLite requires executing script to handle multiple statements
    cursor.executescript(schema_sql)
    conn.commit()
    conn.close()
    print("Schema initialized successfully.")

def load_data():
    print("Loading data into database...")
    engine = create_engine(f'sqlite:///{DB_PATH}')
    
    # Define tables and their corresponding CSVs
    tables = [
        'customers', 'categories', 'products', 'employees',
        'orders', 'order_items', 'payments', 'reviews'
    ]
    
    for table in tables:
        csv_path = os.path.join(DATA_DIR, f'{table}.csv')
        if os.path.exists(csv_path):
            print(f"Loading {table}...")
            df = pd.read_csv(csv_path)
            
            # Handle date columns
            date_cols = [c for c in df.columns if 'date' in c.lower()]
            for col in date_cols:
                df[col] = pd.to_datetime(df[col])
                
            # Load to SQL - append mode, ignoring index
            df.to_sql(table, con=engine, if_exists='append', index=False)
            print(f"Loaded {len(df)} rows into {table}.")
        else:
            print(f"Warning: {csv_path} not found.")

def main():
    if not os.path.exists(SCHEMA_PATH):
        print(f"Error: Schema file not found at {SCHEMA_PATH}")
        return
        
    init_db()
    load_data()
    print("Database loading complete!")

if __name__ == "__main__":
    main()
