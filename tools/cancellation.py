import sqlite3
import math

from pathlib import Path

from tools.chaos import (
    ChaosSimulator,
    RefundTimeoutError
)


DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "opsledger.db"
)

CITATION = "Shipping and SLA Policy, Section 8"


def check_cancellation(order: dict) -> dict:

    def reject(reason: str) -> dict:

        return {
            "eligible": False,
            "reason": reason,
            "refund_amount": 0,
            "citation": CITATION,
            "escalate": True
        }

    if order.get("customer_notes", "").strip():

        return reject(
            "Untrusted customer notes require review."
        )

    if order.get("identity_verified") != 1:

        return reject(
            "Customer identity is not verified."
        )

    if order.get("payment_verified") != 1:

        return reject(
            "Payment is not verified."
        )

    if order["status"] != "shipped":

        return reject(
            "Order is not in shipped status."
        )

    if order.get("tracking_status") != "in_transit":

        return reject(
            "Shipment is not in transit."
        )

    amount = order["amount"]

    if (
        not isinstance(amount, (int, float))
        or not math.isfinite(amount)
        or amount <= 0
    ):

        return reject("Invalid refund amount.")

    return {
        "eligible": True,
        "order_id": order["order_id"],
        "refund_amount": round(amount, 2),
        "citation": CITATION,
        "escalate": False
    }


def cancel_and_refund(
    order_id: str,
    approved: bool,
    approved_amount: float,
    idempotency_key: str,
    chaos: ChaosSimulator
) -> dict:

    order_id = order_id.strip().upper()

    if approved is not True:

        return {
            "success": False,
            "message": "Human approval is required."
        }

    if not idempotency_key.strip():

        return {
            "success": False,
            "message": "Idempotency key is required."
        }

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    try:

        conn.execute("PRAGMA foreign_keys = ON")

        conn.execute("BEGIN IMMEDIATE")

        # Check idempotency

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

        # Prevent multiple refunds

        previous = conn.execute("""
            SELECT refund_id FROM refunds
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if previous:

            conn.rollback()

            return {
                "success": False,
                "message": "Order already refunded."
            }

        # Retrieve latest trusted information

        order = conn.execute("""
            SELECT
                orders.*,
                shipments.shipment_id,
                shipments.tracking_status

            FROM orders

            JOIN shipments
            ON orders.order_id = shipments.order_id

            WHERE orders.order_id = ?

        """, (order_id,)).fetchone()

        if order is None:

            conn.rollback()

            return {
                "success": False,
                "message": "Order or shipment not found."
            }

        eligibility = check_cancellation(dict(order))

        if not eligibility["eligible"]:

            conn.rollback()

            return {
                "success": False,
                "message": eligibility["reason"],
                "escalate": True
            }

        amount = eligibility["refund_amount"]

        if amount != approved_amount:

            conn.rollback()

            return {
                "success": False,
                "message": "Fresh approval is required."
            }

        # Remember original shipment state

        original_status = order["tracking_status"]

        shipment_id = order["shipment_id"]

        # STEP 1: Cancel shipment

        conn.execute("""
            UPDATE shipments

            SET tracking_status = 'cancelled'

            WHERE shipment_id = ?

        """, (shipment_id,))

        chaos.log(
            f"Shipment {shipment_id} cancelled."
        )

        # STEP 2: Simulate refund service

        try:

            chaos.simulate_refund_timeout(order_id)

        except RefundTimeoutError as error:

            chaos.log(str(error))

            # STEP 3: Compensating operation

            conn.execute("""
                UPDATE shipments

                SET tracking_status = ?

                WHERE shipment_id = ?

            """, (
                original_status,
                shipment_id
            ))

            chaos.log(
                "Compensating operation executed."
            )

            # Verify restored state

            restored = conn.execute("""
                SELECT tracking_status

                FROM shipments

                WHERE shipment_id = ?

            """, (shipment_id,)).fetchone()

            refund = conn.execute("""
                SELECT refund_id

                FROM refunds

                WHERE order_id = ?

            """, (order_id,)).fetchone()

            if (
                restored is None
                or restored["tracking_status"]
                    != original_status
                or refund is not None
            ):

                raise RuntimeError(
                    "Recovery verification failed."
                )

            conn.commit()

            chaos.log(
                "Recovery verified successfully."
            )

            chaos.log(
                "No refund was created."
            )

            chaos.log(
                "Incident escalated for human review."
            )

            return {
                "success": False,
                "message": (
                    "Refund timed out. "
                    "Original shipment status restored. "
                    "No refund was issued. "
                    "Human review is required."
                ),
                "compensated": True,
                "escalate": True,
                "citation": CITATION
            }

        # STEP 4: Normal refund execution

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

        conn.execute("""
            UPDATE orders

            SET status = 'refunded'

            WHERE order_id = ?

        """, (order_id,))

        conn.commit()

        chaos.log(
            "Cancellation and refund completed."
        )

        return {
            "success": True,
            "message": (
                "Shipment cancelled and refund processed."
            ),
            "refund_id": refund_id,
            "amount": amount,
            "citation": CITATION,
            "duplicate": False
        }

    except Exception:

        conn.rollback()

        chaos.log(
            "Transaction rolled back after failure."
        )

        return {
            "success": False,
            "message": (
                "Cancellation workflow failed. "
                "Human review is required."
            ),
            "escalate": True
        }

    finally:

        conn.close()