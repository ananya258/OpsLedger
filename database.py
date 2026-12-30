import sqlite3

# Connect to database
conn = sqlite3.connect("opsledger.db")

# Create cursor
cursor = conn.cursor()

# Create accounts table
cursor.execute("""
CREATE TABLE IF NOT EXISTS accounts (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tier TEXT NOT NULL,
    region TEXT
)
""")

# Create orders table
cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT,
    product TEXT NOT NULL,
    amount REAL NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (customer_id)
    REFERENCES accounts(customer_id)
)
""")

# Create shipments table
cursor.execute("""
CREATE TABLE IF NOT EXISTS shipments (
    shipment_id TEXT PRIMARY KEY,
    order_id TEXT,
    tracking_status TEXT,
    carrier TEXT,
    FOREIGN KEY (order_id)
    REFERENCES orders(order_id)
)
""")

# Create refunds table
cursor.execute("""
CREATE TABLE IF NOT EXISTS refunds (
    refund_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    amount REAL NOT NULL,
    status TEXT NOT NULL,
    idempotency_key TEXT UNIQUE,
    FOREIGN KEY (order_id)
    REFERENCES orders(order_id)
)
""")

# Save changes
conn.commit()

# Close connection
conn.close()

print("OpsLedger database created successfully!")