from rag.answer_generator import generate_answer


def test_bug001_shipping_retrieval(policy_chunks):

    question = (
        "What is the standard shipping delivery time?"
    )

    result = generate_answer(
        question,
        policy_chunks
    )

    answer = result["answer"].lower()

    assert result["answered"] is True

    assert "5–7" in answer or "5-7" in answer

    assert "business days" in answer

    assert any(
        "Shipping and SLA Policy" in citation
        for citation in result["citations"]
    )

    assert "account tier rules" not in answer

    assert result["escalate"] is False