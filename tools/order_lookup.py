import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "opsledger.db"


def lookup_order(order_id: str) -> dict | None:

    order_id = order_id.strip().upper()

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    try:

        result = conn.execute("""
            SELECT
                orders.order_id,
                orders.product,
                orders.amount,
                orders.status,
                orders.order_date,
                orders.delivery_date,
                orders.verified_defect,
                orders.customer_notes,
                orders.return_condition,
                orders.identity_verified,
                orders.payment_verified,

                accounts.customer_id,
                accounts.name,
                accounts.tier,
                accounts.region,

                shipments.tracking_status,
                shipments.carrier

            FROM orders

            JOIN accounts
            ON orders.customer_id = accounts.customer_id

            LEFT JOIN shipments
            ON orders.order_id = shipments.order_id

            WHERE orders.order_id = ?

        """, (order_id,)).fetchone()

        if result is None:
            return None

        return dict(result)

    finally:

        conn.close()


if __name__ == "__main__":

    order_id = input("Enter Order ID: ")

    order = lookup_order(order_id)

    if order:

        for key, value in order.items():

            print(f"{key}: {value}")

    else:

        print("Order not found!")