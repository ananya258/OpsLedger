from datetime import date

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError
)


# Reusable custom types

OrderID = Annotated[
    str,
    StringConstraints(
        pattern=r"^ORD[0-9]+$"
    )
]

PositiveAmount = Annotated[
    float,
    Field(
        gt=0,
        allow_inf_nan=False
    )
]

IdempotencyKey = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=128
    )
]


# Base model for strict validation

class StrictModel(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )


# TOOL 1: Order Lookup

class OrderLookupInput(StrictModel):

    order_id: OrderID


# TOOL 2: Eligibility Engine

class EligibilityInput(StrictModel):

    order_id: OrderID

    request_date: date | None = None


# TOOL 3: Refund Executor

class RefundInput(StrictModel):

    order_id: OrderID

    approved: bool

    approved_amount: PositiveAmount

    idempotency_key: IdempotencyKey


# Cancellation and refund workflow

class CancellationInput(RefundInput):

    pass


# Human approval event

class ApprovalInput(StrictModel):

    approved: bool

    approval_key: IdempotencyKey


# Structured eligibility output

class EligibilityOutput(StrictModel):

    eligible: bool

    order_id: OrderID | None = None

    reason: str | None = None

    refund_amount: float = Field(
        ge=0,
        allow_inf_nan=False
    )

    citation: str

    escalate: bool = False

    allowed_days: int | None = None

    days_since_delivery: int | None = None


# Structured refund output

class RefundOutput(StrictModel):

    success: bool

    message: str

    refund_id: int | None = None

    order_id: OrderID | None = None

    amount: PositiveAmount | None = None

    citation: str | None = None

    duplicate: bool = False

    compensated: bool = False

    escalate: bool = False


# Pending approval stored by the controller

class PendingApproval(StrictModel):

    order_id: OrderID

    amount: PositiveAmount

    operation: Literal[
        "refund",
        "cancel_and_refund"
    ]

    idempotency_key: IdempotencyKey


# Independent validation tests

if __name__ == "__main__":

    print("TEST 1: Valid order lookup")

    valid_order = OrderLookupInput(
        order_id="ORD1026"
    )

    print(valid_order.model_dump())


    print("\nTEST 2: Invalid order ID")

    try:

        OrderLookupInput(
            order_id="ABC123"
        )

    except ValidationError as error:

        print("Rejected successfully.")
        print(error)


    print("\nTEST 3: Negative refund amount")

    try:

        RefundInput(
            order_id="ORD1012",
            approved=True,
            approved_amount=-5000.0,
            idempotency_key="test-key"
        )

    except ValidationError as error:

        print("Rejected successfully.")
        print(error)


    print("\nTEST 4: Incorrect approval type")

    try:

        RefundInput(
            order_id="ORD1012",
            approved="yes",
            approved_amount=25000.0,
            idempotency_key="test-key"
        )

    except ValidationError as error:

        print("Rejected successfully.")
        print(error)


    print("\nTEST 5: Unexpected parameter")

    try:

        RefundInput(
            order_id="ORD1012",
            approved=True,
            approved_amount=25000.0,
            idempotency_key="test-key",
            bypass_policy=True
        )

    except ValidationError as error:

        print("Rejected successfully.")
        print(error)


    print("\nTEST 6: Valid refund input")

    valid_refund = RefundInput(
        order_id="ORD1012",
        approved=True,
        approved_amount=25000.0,
        idempotency_key="test-key"
    )

    print(valid_refund.model_dump())