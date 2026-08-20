# Query Optimization Demonstration

## Scenario
We want to find all orders for a specific customer. In our original schema, we created an index on `orders(customer_id)`. To demonstrate optimization, let's look at the query plan with and without this index.

### The Query
```sql
SELECT order_id, order_date, order_status 
FROM orders 
WHERE customer_id = 1500;
```

---

## 1. Before Index (Table Scan)
If we were to run this query **without** the `idx_orders_customer_id` index, the database engine must scan every single row in the `orders` table to find matches.

### EXPLAIN QUERY PLAN Output (Simulated/Without Index)
```
QUERY PLAN
`--SCAN TABLE orders
```
**Analysis:** The `SCAN TABLE orders` indicates a full table scan. With 25,000 orders, this requires reading 25,000 rows. As the database grows to millions of rows, this query will become extremely slow, leading to high I/O and CPU usage.

---

## 2. After Index (Index Seek)
In our schema, we defined the index:
```sql
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
```

### EXPLAIN QUERY PLAN Output (With Index)
```
QUERY PLAN
`--SEARCH TABLE orders USING INDEX idx_orders_customer_id (customer_id=?)
```
**Analysis:** The `SEARCH TABLE ... USING INDEX` indicates an Index Seek. The database uses the B-tree structure of the index to jump directly to the rows for `customer_id = 1500`. It only reads the specific rows that match, reducing the operation from O(N) to O(log N) time complexity. This is highly efficient and scales well with large datasets.

### Note on PostgreSQL
In PostgreSQL, using `EXPLAIN ANALYZE` provides detailed execution times and rows processed. It would look something like this:
```
Index Scan using idx_orders_customer_id on orders  (cost=0.29..8.31 rows=12 width=32) (actual time=0.015..0.021 rows=14 loops=1)
  Index Cond: (customer_id = 1500)
Planning Time: 0.120 ms
Execution Time: 0.035 ms
```
The key metric is the difference in `Execution Time` and `rows processed`, which drops drastically when an index is properly utilized.
