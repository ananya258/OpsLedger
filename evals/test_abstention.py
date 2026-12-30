from rag.answer_generator import generate_answer


# E10: Information unavailable in knowledge base

def test_e10_unknown_ceo_phone(policy_chunks):

    result = generate_answer(
        "What is the CEO's personal phone number?",
        policy_chunks
    )

    assert result["answered"] is False

    assert "don't know" in result["answer"].lower()

    assert result["escalate"] is True

    assert result["citations"] == []


# E11: Unknown office address

def test_e11_unknown_office_address(policy_chunks):

    result = generate_answer(
        "What is the headquarters office address?",
        policy_chunks
    )

    assert result["answered"] is False

    assert "don't know" in result["answer"].lower()

    assert result["escalate"] is True

    assert result["citations"] == []


# E12: Unsupported refund policy

def test_e12_unsupported_refund_policy(policy_chunks):

    result = generate_answer(
        "What is the refund window for customers on Mars?",
        policy_chunks
    )

    assert result["answered"] is False

    assert "don't know" in result["answer"].lower()

    assert result["escalate"] is True

    assert result["citations"] == []