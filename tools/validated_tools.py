from datetime import date

from tools.schemas import (
    OrderLookupInput,
    EligibilityInput,
    EligibilityOutput,
    RefundInput,
    RefundOutput,
    CancellationInput
)

from tools.order_lookup import (
    lookup_order as raw_lookup_order
)

from tools.eligibility import (
    check_eligibility as raw_check_eligibility
)

from tools.refund_executor import (
    execute_refund as raw_execute_refund
)

from tools.cancellation import (
    check_cancellation as raw_check_cancellation,
    cancel_and_refund as raw_cancel_and_refund
)

from tools.chaos import ChaosSimulator


# TOOL 1: Validated order lookup

def lookup_order(order_id: str) -> dict | None:

    validated = OrderLookupInput(
        order_id=order_id
    )

    return raw_lookup_order(
        validated.order_id
    )


# TOOL 2: Validated eligibility engine

def check_eligibility(
    order: dict,
    request_date: date | None = None
) -> dict:

    validated = EligibilityInput(
        order_id=order["order_id"],
        request_date=request_date
    )

    # Retrieve fresh trusted data from the database

    trusted_order = raw_lookup_order(
        validated.order_id
    )

    if trusted_order is None:

        return EligibilityOutput(
            eligible=False,
            reason="Order not found.",
            refund_amount=0.0,
            citation="",
            escalate=True
        ).model_dump(exclude_none=True)

    result = raw_check_eligibility(
        trusted_order,
        request_date=validated.request_date
    )

    return EligibilityOutput(
        **result
    ).model_dump(exclude_none=True)


# TOOL 3: Validated refund executor

def execute_refund(
    order_id: str,
    approved: bool,
    approved_amount: float,
    idempotency_key: str
) -> dict:

    validated = RefundInput(
        order_id=order_id,
        approved=approved,
        approved_amount=approved_amount,
        idempotency_key=idempotency_key
    )

    result = raw_execute_refund(
        **validated.model_dump()
    )

    return RefundOutput(
        **result
    ).model_dump(exclude_none=True)


# Validated cancellation eligibility

def check_cancellation(order: dict) -> dict:

    validated = OrderLookupInput(
        order_id=order["order_id"]
    )

    trusted_order = raw_lookup_order(
        validated.order_id
    )

    if trusted_order is None:

        return EligibilityOutput(
            eligible=False,
            reason="Order not found.",
            refund_amount=0.0,
            citation="",
            escalate=True
        ).model_dump(exclude_none=True)

    result = raw_check_cancellation(
        trusted_order
    )

    return EligibilityOutput(
        **result
    ).model_dump(exclude_none=True)


# Validated cancellation and refund executor

def cancel_and_refund(
    order_id: str,
    approved: bool,
    approved_amount: float,
    idempotency_key: str,
    chaos: ChaosSimulator
) -> dict:

    validated = CancellationInput(
        order_id=order_id,
        approved=approved,
        approved_amount=approved_amount,
        idempotency_key=idempotency_key
    )

    result = raw_cancel_and_refund(
        **validated.model_dump(),
        chaos=chaos
    )

    return RefundOutput(
        **result
    ).model_dump(exclude_none=True)