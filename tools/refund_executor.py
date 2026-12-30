import sqlite3
import math

from pathlib import Path
from tools.eligibility import check_eligibility


DB_PATH = Path(__file__).resolve().parent.parent / "opsledger.db"


def execute_refund(
    order_id: str,
    approved: bool,
    approved_amount: float,
    idempotency_key: str
) -> dict:

    order_id = order_id.strip().upper()

    if approved is not True:

        return {
            "success": False,
            "message": "Human approval is required."
        }

    if not idempotency_key or not idempotency_key.strip():

        return {
            "success": False,
            "message": "Idempotency key is required."
        }

    if (
        not isinstance(approved_amount, (int, float))
        or isinstance(approved_amount, bool)
        or not math.isfinite(approved_amount)
        or approved_amount <= 0
    ):

        return {
            "success": False,
            "message": "Invalid approved amount."
        }

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    try:

        conn.execute("PRAGMA foreign_keys = ON")

        conn.execute("BEGIN IMMEDIATE")

        # CHECK 1: Idempotency

        existing = conn.execute("""
            SELECT * FROM refunds
            WHERE idempotency_key = ?
        """, (idempotency_key,)).fetchone()

        if existing:

            conn.rollback()

            if (
                existing["order_id"] != order_id
                or existing["amount"] != approved_amount
            ):

                return {
                    "success": False,
                    "message": "Idempotency key conflict."
                }

            return {
                "success": True,
                "message": "Refund already processed.",
                "refund_id": existing["refund_id"],
                "amount": existing["amount"],
                "duplicate": True
            }

        # CHECK 2: Previous refund for same order

        previous = conn.execute("""
            SELECT refund_id
            FROM refunds
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if previous:

            conn.rollback()

            return {
                "success": False,
                "message": "Order has already been refunded."
            }

        # CHECK 3: Retrieve latest trusted data

        order = conn.execute("""
            SELECT
                orders.*,
                accounts.tier,
                accounts.region

            FROM orders

            JOIN accounts
            ON orders.customer_id = accounts.customer_id

            WHERE orders.order_id = ?

        """, (order_id,)).fetchone()

        if order is None:

            conn.rollback()

            return {
                "success": False,
                "message": "Order not found."
            }

        # CHECK 4: Recalculate eligibility

        eligibility = check_eligibility(dict(order))

        if not eligibility["eligible"]:

            conn.rollback()

            return {
                "success": False,
                "message": eligibility["reason"],
                "citation": eligibility["citation"],
                "escalate": eligibility["escalate"]
            }

        amount = eligibility["refund_amount"]

        # CHECK 5: Verify approved amount

        if amount != approved_amount:

            conn.rollback()

            return {
                "success": False,
                "message": (
                    "Refund amount has changed. "
                    "Fresh human approval is required."
                )
            }

        # ACTION 1: Insert refund record

        cursor = conn.execute("""
            INSERT INTO refunds
            (
                order_id,
                amount,
                status,
                idempotency_key
            )
            VALUES (?, ?, ?, ?)

        """, (
            order_id,
            amount,
            "processed",
            idempotency_key
        ))

        refund_id = cursor.lastrowid

        # ACTION 2: Update order status

        conn.execute("""
            UPDATE orders

            SET status = 'refunded'

            WHERE order_id = ?

        """, (order_id,))

        # Save both changes together

        conn.commit()

        return {
            "success": True,
            "message": "Refund processed successfully!",
            "refund_id": refund_id,
            "order_id": order_id,
            "amount": amount,
            "citation": eligibility["citation"],
            "duplicate": False
        }

    except Exception:

        conn.rollback()

        return {
            "success": False,
            "message": (
                "Refund execution failed. "
                "Uncommitted database changes were rolled back. "
                "Human review is required."
            ),
            "escalate": True
        }

    finally:

        conn.close()