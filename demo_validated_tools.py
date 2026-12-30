from pydantic import ValidationError

from tools.validated_tools import (
    lookup_order,
    check_eligibility,
    execute_refund
)


print("TEST 1: Valid order lookup")

order = lookup_order("ORD1012")

print(order)


print("\nTEST 2: Invalid order ID")

try:

    lookup_order("ABC123")

except ValidationError:

    print("PASS: Invalid order ID rejected.")


print("\nTEST 3: Manipulated order data")

fake_order = {
    "order_id": "ORD1005",
    "tier": "Enterprise",
    "amount": 100000.0,
    "verified_defect": 1
}

result = check_eligibility(fake_order)

print(result)


print("\nTEST 4: Invalid approval type")

try:

    execute_refund(
        order_id="ORD1012",
        approved="yes",
        approved_amount=25000.0,
        idempotency_key="test-key"
    )

except ValidationError:

    print("PASS: Invalid approval type rejected.")


print("\nTEST 5: Negative refund amount")

try:

    execute_refund(
        order_id="ORD1012",
        approved=True,
        approved_amount=-5000.0,
        idempotency_key="test-key"
    )

except ValidationError:

    print("PASS: Negative refund amount rejected.")


print("\nTEST 6: Valid input but no approval")

result = execute_refund(
    order_id="ORD1012",
    approved=False,
    approved_amount=25000.0,
    idempotency_key="test-key"
)

print(result)