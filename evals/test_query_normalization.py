from rag.query_normalizer import normalize_query
from rag.answer_generator import generate_answer


def test_refund_typo():
    assert normalize_query("refnd") == "refund"


def test_shipping_typo():
    assert normalize_query("shiping") == "shipping"


def test_warranty_typo():
    assert normalize_query("waranty") == "warranty"


def test_order_id_preserved():
    assert normalize_query("Cancel ORD1027") == "Cancel ORD1027"


def test_misspelled_shipping_question(policy_chunks):

    result = generate_answer(
        "What is the standard shiping time?",
        policy_chunks
    )

    assert result["answered"] is True
    assert "Shipping and SLA Policy" in result["answer"]
    assert result["escalate"] is False


def test_misspelled_refund_window(policy_chunks):

    result = generate_answer(
        "What is the refnd window for Premium customers?",
        policy_chunks
    )

    assert result["answered"] is True
    assert "21" in result["answer"]
    assert "Refund Policy Addendum" in result["answer"]


def test_unsupported_location_after_normalization(policy_chunks):

    result = generate_answer(
        "What is the refnd window for customers on Mars?",
        policy_chunks
    )

    assert result["answered"] is False
    assert result["escalate"] is True
    assert result["citations"] == []