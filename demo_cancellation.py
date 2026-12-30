from uuid import uuid4

from tools.order_lookup import lookup_order

from tools.cancellation import (
    check_cancellation,
    cancel_and_refund
)

from tools.chaos import ChaosSimulator


order_id = "ORD1027"

chaos = ChaosSimulator(enabled=True)

order = lookup_order(order_id)

if order is None:

    print("Order not found.")

else:

    print("BEFORE OPERATION:")

    print("Order status:", order["status"])

    print(
        "Shipment status:",
        order["tracking_status"]
    )

    eligibility = check_cancellation(order)

    print("\nELIGIBILITY:")

    print(eligibility)

    if eligibility["eligible"]:

        decision = input(
            "\nApprove cancellation and refund? (yes/no): "
        ).strip().lower()

        result = cancel_and_refund(
            order_id=order_id,
            approved=(decision == "yes"),
            approved_amount=eligibility["refund_amount"],
            idempotency_key=str(uuid4()),
            chaos=chaos
        )

        print("\nOPERATION RESULT:")

        print(result)

        updated_order = lookup_order(order_id)

        print("\nAFTER OPERATION:")

        print(
            "Order status:",
            updated_order["status"]
        )

        print(
            "Shipment status:",
            updated_order["tracking_status"]
        )

        print("\nEXECUTION TRACE:")

        for event in chaos.events:

            print(event)

    else:

        print("Cancellation is not eligible.")