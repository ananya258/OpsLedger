import re
from difflib import get_close_matches


POLICY_VOCABULARY = {
    "refund",
    "refunds",
    "return",
    "returns",
    "shipping",
    "shipment",
    "delivery",
    "delivered",
    "cancellation",
    "cancel",
    "warranty",
    "eligibility",
    "eligible",
    "premium",
    "standard",
    "enterprise",
    "payment",
    "policy",
    "damaged",
    "defective",
    "manufacturing",
    "customer",
    "approval",
    "processing",
    "tracking",
}


def normalize_query(query: str) -> str:

    def correct_word(match):

        word = match.group()
        lower_word = word.lower()

        if len(word) < 5:
            return word

        if lower_word in POLICY_VOCABULARY:
            return word

        if re.fullmatch(r"ORD\d+", word.upper()):
            return word

        matches = get_close_matches(
            lower_word,
            POLICY_VOCABULARY,
            n=1,
            cutoff=0.85
        )

        if matches:
            return matches[0]

        return word

    return re.sub(
        r"\b[a-zA-Z0-9]+\b",
        correct_word,
        query
    )


if __name__ == "__main__":

    queries = [
        "What is the refnd policy?",
        "What is the shiping policy?",
        "What is the waranty policy?",
        "What is the refund window for customers on Mars?",
        "Cancel ORD1027",
        "What is the refund policy for Premium customers?"
    ]

    for query in queries:

        print("\nOriginal:", query)
        print("Normalized:", normalize_query(query))