def request_approval(
    order_id: str,
    amount: float
) -> dict:

    print("\n--- REFUND APPROVAL REQUEST ---")
    print("Order ID:", order_id)
    print("Refund Amount: ₹", amount)

    decision = input(
        "Approve this refund? (yes/no): "
    ).strip().lower()

    if decision == "yes":
        return {
            "approved": True,
            "message": "Refund approved by human."
        }

    return {
        "approved": False,
        "message": "Refund rejected by human."
    }

if __name__ == "__main__":

    result = request_approval(
        order_id="ORD1001",
        amount=50000
    )

    print(result)