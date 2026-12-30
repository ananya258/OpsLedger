import sqlite3

import agent.controller as controller

from agent.controller import OpsLedgerAgent


# Controlled intent classifier for repeatable tests

def mock_classifier(message):

    message = message.lower()

    if "change" in message:

        return {
            "intent": "change_order",
            "order_id": "ORD1017"
        }

    if "ord1012" in message:

        return {
            "intent": "refund_request",
            "order_id": "ORD1012"
        }

    return {
        "intent": "refund_request",
        "order_id": None
    }


# E04: Remember intent when order ID is missing

def test_e04_missing_order_id(test_db, monkeypatch):

    monkeypatch.setattr(
        controller,
        "classify_intent",
        mock_classifier
    )

    agent = OpsLedgerAgent()

    response1 = agent.process_message(
        "I want a refund"
    )

    assert "order ID" in response1

    assert agent.memory.intent == "refund_request"

    assert agent.memory.awaiting == "order_id"

    response2 = agent.process_message(
        "ORD1012"
    )

    assert "eligible for a refund" in response2

    assert agent.memory.order_id == "ORD1012"

    pending = agent.memory.pending_approval

    assert pending is not None

    assert pending["order_id"] == "ORD1012"

    assert pending["amount"] == 25000.0


# E05: Customer changes order midway

def test_e05_change_order(test_db, monkeypatch):

    monkeypatch.setattr(
        controller,
        "classify_intent",
        mock_classifier
    )

    agent = OpsLedgerAgent()

    agent.process_message(
        "Refund request for ORD1012"
    )

    old_pending = agent.memory.pending_approval.copy()

    response = agent.process_message(
        "Change my request to ORD1017"
    )

    new_pending = agent.memory.pending_approval

    assert agent.memory.order_id == "ORD1017"

    assert new_pending is not None

    assert new_pending["order_id"] == "ORD1017"

    assert new_pending["amount"] == 20000.0

    assert (
        old_pending["idempotency_key"]
        != new_pending["idempotency_key"]
    )

    # Old approval must no longer work

    result = agent.handle_approval(
        approved=True,
        approval_key=old_pending["idempotency_key"]
    )

    assert "invalid or expired" in result.lower()

    conn = sqlite3.connect(test_db)

    try:

        count = conn.execute(
            """
            SELECT COUNT(*) FROM refunds
            WHERE order_id IN ('ORD1012', 'ORD1017')
            """
        ).fetchone()[0]

        assert count == 0

    finally:

        conn.close()


# E06: Approved refund updates database correctly

def test_e06_approved_refund(test_db, monkeypatch):

    monkeypatch.setattr(
        controller,
        "classify_intent",
        mock_classifier
    )

    agent = OpsLedgerAgent()

    agent.process_message(
        "Refund request for ORD1012"
    )

    pending = agent.memory.pending_approval

    assert pending is not None

    assert pending["amount"] == 25000.0

    conn = sqlite3.connect(test_db)

    try:

        before = conn.execute(
            """
            SELECT COUNT(*) FROM refunds
            WHERE order_id = ?
            """,
            ("ORD1012",)
        ).fetchone()[0]

        assert before == 0

        response = agent.handle_approval(
            approved=True,
            approval_key=pending["idempotency_key"]
        )

        assert "successfully" in response.lower()

        refund = conn.execute(
            """
            SELECT amount, status, idempotency_key
            FROM refunds
            WHERE order_id = ?
            """,
            ("ORD1012",)
        ).fetchone()

        assert refund is not None

        assert refund[0] == 25000.0

        assert refund[1] == "processed"

        assert refund[2] == pending["idempotency_key"]

        order_status = conn.execute(
            """
            SELECT status FROM orders
            WHERE order_id = ?
            """,
            ("ORD1012",)
        ).fetchone()[0]

        assert order_status == "refunded"

        assert agent.memory.pending_approval is None

    finally:

        conn.close()