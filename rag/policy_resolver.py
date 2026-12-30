from datetime import date


ADDENDUM_DATE = date(2026, 10, 1)

REFUND_WINDOWS = {
    "Standard": 14,
    "Premium": 21,
    "Enterprise": 30
}


def resolve_refund_policy(
    tier: str,
    request_date: date,
    verified_defect: bool = False
) -> dict:

    tier = tier.strip().title()

    if tier not in REFUND_WINDOWS:

        return {
            "resolved": False,
            "reason": "Unknown account tier.",
            "escalate": True
        }

    if verified_defect:

        return {
            "resolved": True,
            "allowed_days": 45,
            "document": "Damaged Item Policy",
            "section": "Sections 1 and 5",
            "reason": "Verified defect exception applies."
        }

    if request_date < ADDENDUM_DATE:

        if tier == "Standard":

            return {
                "resolved": True,
                "allowed_days": 14,
                "document": "Refund Policy",
                "section": "Section 1",
                "reason": "Original refund window applies."
            }

        return {
            "resolved": False,
            "reason": "Historical policy conflict requires review.",
            "escalate": True
        }

    return {
        "resolved": True,
        "allowed_days": REFUND_WINDOWS[tier],
        "document": "Refund Policy Addendum",
        "section": "Sections 2 and 3",
        "reason": "Revised account tier rules apply."
    }


if __name__ == "__main__":

    tier = input("Enter account tier: ")

    request_date = date.fromisoformat(
        input("Enter request date (YYYY-MM-DD): ")
    )

    defect = input(
        "Verified manufacturing defect? (yes/no): "
    ).strip().lower() == "yes"

    result = resolve_refund_policy(
        tier,
        request_date,
        defect
    )

    print("\nPOLICY RESOLUTION RESULT:")

    for key, value in result.items():
        print(f"{key}: {value}")