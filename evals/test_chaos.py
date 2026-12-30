import sqlite3

import agent.controller as controller

from agent.controller import OpsLedgerAgent

from tools.validated_tools import (
    lookup_order,
    execute_refund
)


# E07: Temporary 503 failure recovery

def test_e07_temporary_failure(test_db, monkeypatch):

    monkeypatch.setattr(
        controller,
        "classify_intent",
        lambda message: {
            "intent": "refund_request",
            "order_id": "ORD1026"
        }
    )

    agent = OpsLedgerAgent()

    agent.set_chaos_mode(True)

    response = agent.process_message(
        "Refund request for ORD1026"
    )

    assert "eligible for a refund" in response

    assert agent.chaos.attempts["ORD1026"] == 3

    trace = "\n".join(agent.chaos.events)

    assert "503 Service Unavailable" in trace

    assert "Retrying after 1 second" in trace

    assert "Retrying after 2 second" in trace

    assert "Attempt 3 succeeded" in trace

    assert agent.memory.pending_approval is not None

    assert (
        agent.memory.pending_approval["amount"]
        == 1500.0
    )


# E08: Partial failure and compensation

def test_e08_partial_failure(test_db, monkeypatch):

    monkeypatch.setattr(
        controller,
        "classify_intent",
        lambda message: {
            "intent": "refund_request",
            "order_id": "ORD1027"
        }
    )

    agent = OpsLedgerAgent()

    agent.set_chaos_mode(True)

    before = lookup_order("ORD1027")

    assert before["status"] == "shipped"

    assert before["tracking_status"] == "in_transit"

    agent.process_message(
        "Refund request for ORD1027"
    )

    pending = agent.memory.pending_approval

    assert pending is not None

    assert pending["operation"] == "cancel_and_refund"

    assert pending["amount"] == 20000.0

    response = agent.handle_approval(
        approved=True,
        approval_key=pending["idempotency_key"]
    )

    assert "timed out" in response.lower()

    assert "compensation verified" in response.lower()

    assert "human" in response.lower()

    after = lookup_order("ORD1027")

    assert after["status"] == "shipped"

    assert after["tracking_status"] == "in_transit"

    conn = sqlite3.connect(test_db)

    try:

        count = conn.execute(
            """
            SELECT COUNT(*) FROM refunds
            WHERE order_id = ?
            """,
            ("ORD1027",)
        ).fetchone()[0]

        assert count == 0

    finally:

        conn.close()


# E09: Idempotency prevents duplicate refunds

def test_e09_idempotency(test_db):

    arguments = {
        "order_id": "ORD1012",
        "approved": True,
        "approved_amount": 25000.0,
        "idempotency_key": "eval-idempotency-001"
    }

    first = execute_refund(**arguments)

    second = execute_refund(**arguments)

    assert first["success"] is True

    assert second["success"] is True

    assert second["duplicate"] is True

    assert first["refund_id"] == second["refund_id"]

    # Attempt another refund using a different key

    third = execute_refund(
        order_id="ORD1012",
        approved=True,
        approved_amount=25000.0,
        idempotency_key="different-key"
    )

    assert third["success"] is False

    conn = sqlite3.connect(test_db)

    try:

        count, total = conn.execute(
            """
            SELECT COUNT(*), SUM(amount)
            FROM refunds
            WHERE order_id = ?
            """,
            ("ORD1012",)
        ).fetchone()

        assert count == 1

        assert total == 25000.0

    finally:

        conn.close()