import sqlite3

# Connect to our database
conn = sqlite3.connect("opsledger.db")

# Enable foreign key checking
conn.execute("PRAGMA foreign_keys = ON")

cursor = conn.cursor()

# 1. Insert customers
customers = [
    ("C101", "Rahul", "Premium", "India"),
    ("C102", "Priya", "Standard", "India"),
    ("C103", "Aman", "Enterprise", "India")
]

cursor.executemany("""
INSERT OR IGNORE INTO accounts
(customer_id, name, tier, region)
VALUES (?, ?, ?, ?)
""", customers)


# 2. Insert orders
orders = [
    ("ORD1001", "C101", "Laptop", 50000, "delivered"),
    ("ORD1002", "C102", "Phone", 25000, "shipped"),
    ("ORD1003", "C103", "Monitor", 15000, "delivered"),
    ("ORD1004", "C101", "Headphones", 5000, "cancelled"),
    ("ORD1005", "C102", "Keyboard", 3000, "delivered")
]

cursor.executemany("""
INSERT OR IGNORE INTO orders
(order_id, customer_id, product, amount, status)
VALUES (?, ?, ?, ?, ?)
""", orders)


# 3. Insert shipment information
shipments = [
    ("S101", "ORD1001", "delivered", "BlueDart"),
    ("S102", "ORD1002", "in_transit", "Delhivery"),
    ("S103", "ORD1003", "delivered", "DTDC"),
    ("S104", "ORD1005", "delivered", "BlueDart")
]

cursor.executemany("""
INSERT OR IGNORE INTO shipments
(shipment_id, order_id, tracking_status, carrier)
VALUES (?, ?, ?, ?)
""", shipments)


# Save everything
conn.commit()

# Display all orders
cursor.execute("SELECT * FROM orders")

results = cursor.fetchall()

print("ALL ORDERS:")

for row in results:
    print(row)

conn.close()