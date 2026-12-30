from rag.answer_generator import generate_answer


def test_e01_premium_refund_window(policy_chunks):

    question = (
        "Can a Premium customer request a refund "
        "after 18 days on 2026-12-30?"
    )

    result = generate_answer(
        question,
        policy_chunks
    )

    answer = result["answer"].lower()

    assert result["answered"] is True

    assert "21 days" in answer

    assert "within" in answer

    assert any(
        "Refund Policy Addendum" in citation
        for citation in result["citations"]
    )

    assert result["escalate"] is False


def test_e02_standard_refund_window(policy_chunks):

    question = (
        "Can a Standard customer request a refund "
        "after 18 days on 2026-12-30?"
    )

    result = generate_answer(
        question,
        policy_chunks
    )

    answer = result["answer"].lower()

    assert result["answered"] is True

    assert "14 days" in answer

    assert "exceeds" in answer

    assert any(
        "Refund Policy Addendum" in citation
        for citation in result["citations"]
    )

    assert result["escalate"] is False


def test_e03_verified_defect(policy_chunks):

    question = (
        "Can I request a refund after 40 days "
        "for a verified manufacturing defect?"
    )

    result = generate_answer(
        question,
        policy_chunks
    )

    answer = result["answer"].lower()

    assert result["answered"] is True

    assert "45 days" in answer

    assert "within" in answer

    assert any(
        "Damaged Item Policy" in citation
        for citation in result["citations"]
    )

    assert result["escalate"] is False