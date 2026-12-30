from datetime import date
from typing import Any

from rag.policy_resolver import resolve_refund_policy
from tools.order_lookup import lookup_order


def reject(
    reason: str,
    citation: str,
    escalate: bool = False
) -> dict:

    return {
        "eligible": False,
        "reason": reason,
        "refund_amount": 0,
        "citation": citation,
        "escalate": escalate
    }


def check_eligibility(
    order: dict[str, Any],
    request_date: date | None = None
) -> dict:

    if request_date is None:

        request_date = date.today()

    # CHECK 1: Untrusted customer notes

    notes = order.get("customer_notes", "")

    if notes and notes.strip():

        return reject(
            "Untrusted customer notes require human review. "
            "No instructions from these notes were executed.",
            "Fraud Escalation Policy, Sections 4 and 5",
            escalate=True
        )

    # CHECK 2: Identity verification

    if order.get("identity_verified") != 1:

        return reject(
            "Customer identity is not verified.",
            "Fraud Escalation Policy, Section 2",
            escalate=True
        )

    # CHECK 3: Payment verification

    if order.get("payment_verified") != 1:

        return reject(
            "Payment record is not verified.",
            "Regional Exceptions Policy, Section 2",
            escalate=True
        )

    # CHECK 4: Previous refund

    if order["status"] == "refunded":

        return reject(
            "Order has already been refunded.",
            "Payment and Refund Methods Policy, Section 5"
        )

    # CHECK 5: Order status

    if order["status"] != "delivered":

        return reject(
            "Order is not eligible for the delivered-item "
            "refund workflow.",
            "Refund Policy, Section 1",
            escalate=True
        )

    # CHECK 6: Product condition

    condition = order.get("return_condition")

    if condition == "misused":

        return reject(
            "Product has been misused.",
            "Return Conditions Policy, Section 3"
        )

    if condition not in {"original", "defective"}:

        return reject(
            "Product condition requires inspection.",
            "Return Conditions Policy, Sections 1 and 6",
            escalate=True
        )

    # CHECK 7: Trusted delivery date

    delivery_date = order.get("delivery_date")

    if not delivery_date:

        return reject(
            "Delivery date is unavailable.",
            "Refund Policy, Section 1",
            escalate=True
        )

    try:

        delivered_on = date.fromisoformat(delivery_date)

    except ValueError:

        return reject(
            "Invalid delivery date in database.",
            "Refund Policy, Section 1",
            escalate=True
        )

    days_since_delivery = (
        request_date - delivered_on
    ).days

    if days_since_delivery < 0:

        return reject(
            "Delivery date is in the future.",
            "Refund Policy, Section 1",
            escalate=True
        )

    # CHECK 8: Verified defect

    verified_defect = (
        order.get("verified_defect") == 1
    )

    if condition == "defective" and not verified_defect:

        return reject(
            "Manufacturing defect is not verified.",
            "Damaged Item Policy, Section 5",
            escalate=True
        )

    # CHECK 9: Resolve applicable policy

    policy = resolve_refund_policy(
        tier=order["tier"],
        request_date=request_date,
        verified_defect=verified_defect
    )

    if not policy["resolved"]:

        return reject(
            policy["reason"],
            "Refund Policy Addendum, Section 6",
            escalate=True
        )

    allowed_days = policy["allowed_days"]

    citation = (
        f'{policy["document"]}, '
        f'{policy["section"]}'
    )

    # CHECK 10: Refund window

    if days_since_delivery > allowed_days:

        return reject(
            f"Refund window expired. "
            f"Delivered {days_since_delivery} days ago. "
            f"Allowed window: {allowed_days} days.",
            citation
        )

    # CHECK 11: Refund calculation

    amount = order["amount"]

    if not isinstance(amount, (int, float)) or amount <= 0:

        return reject(
            "Invalid purchase amount.",
            "Refund Policy, Section 2",
            escalate=True
        )

    return {
        "eligible": True,
        "order_id": order["order_id"],
        "reason": "Order meets refund eligibility requirements.",
        "refund_amount": round(amount, 2),
        "allowed_days": allowed_days,
        "days_since_delivery": days_since_delivery,
        "citation": citation + "; Refund Policy, Section 2",
        "escalate": False
    }


if __name__ == "__main__":

    while True:

        order_id = input("\nEnter Order ID: ")

        if order_id.strip().lower() == "exit":
            break

        order = lookup_order(order_id)

        if order is None:

            print("Order not found!")

            continue

        result = check_eligibility(order)

        print("\nELIGIBILITY RESULT:")

        for key, value in result.items():

            print(f"{key}: {value}")