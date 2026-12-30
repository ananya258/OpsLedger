from uuid import uuid4

from tools.order_lookup import lookup_order
from tools.eligibility import check_eligibility
from tools.refund_executor import execute_refund


order_id = "ORD1006"

order = lookup_order(order_id)

if order is None:

    print("Order not found.")

else:

    eligibility = check_eligibility(order)

    print("ELIGIBILITY:")
    print(eligibility)

    if eligibility["eligible"]:

        amount = eligibility["refund_amount"]

        key = str(uuid4())

        print("\nTEST 1: WITHOUT APPROVAL")

        result = execute_refund(
            order_id=order_id,
            approved=False,
            approved_amount=amount,
            idempotency_key=key
        )

        print(result)

        print("\nTEST 2: WRONG AMOUNT")

        result = execute_refund(
            order_id=order_id,
            approved=True,
            approved_amount=amount + 1000,
            idempotency_key=key
        )

        print(result)

        print("\nTEST 3: VALID REFUND")

        result = execute_refund(
            order_id=order_id,
            approved=True,
            approved_amount=amount,
            idempotency_key=key
        )

        print(result)

        print("\nTEST 4: DUPLICATE REQUEST")

        result = execute_refund(
            order_id=order_id,
            approved=True,
            approved_amount=amount,
            idempotency_key=key
        )

        print(result)

    else:

        print("Order is not eligible.")