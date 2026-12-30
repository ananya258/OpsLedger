import re


STOP_WORDS = {
    "a", "an", "the", "is", "are",
    "was", "were", "be", "been",
    "to", "of", "in", "on", "at",
    "for", "and", "or", "with",
    "what", "which", "who", "when",
    "where", "why", "how",
    "i", "me", "my", "you", "your",
    "can", "could", "would", "should",
    "do", "does", "did", "it", "this",
    "that", "have", "has", "about"
}


def tokenize(text: str) -> list[str]:

    words = re.findall(
        r"\b\w+\b",
        text.lower()
    )

    return [
        word
        for word in words
        if word not in STOP_WORDS
    ]


def identify_topic(query: str) -> str | None:

    words = set(tokenize(query))

    # Mixed-topic questions should not be
    # restricted to a single document.

    if words.intersection({"refund", "refunds", "return", "returns"}):

        if words.intersection({
            "shipping", "shipment",
            "warranty", "fraud", "defect",
            "damaged"
        }):

            return None

        if words.intersection({
            "payment", "processing",
            "processed", "credited",
            "upi", "bank"
        }):

            return "payment_and_refund_methods.md"

        return None

    if words.intersection({
        "shipping", "shipment",
        "shipments", "dispatch",
        "tracking", "carrier"
    }):

        return "shipping_and_sla.md"

    if words.intersection({
        "warranty", "repair", "repairs"
    }):

        return "warranty_policy.md"

    if words.intersection({
        "fraud", "suspicious"
    }):

        return "fraud_escalation.md"

    if words.intersection({
        "payment", "upi", "credited"
    }):

        return "payment_and_refund_methods.md"

    return None


def retrieve(
    query: str,
    chunks: list[dict],
    top_k: int = 5
) -> list[dict]:

    query_words = set(tokenize(query))

    if not query_words:

        return []

    preferred_file = identify_topic(query)

    results = []

    for chunk in chunks:

        # Restrict retrieval when the topic
        # has been identified confidently.

        if preferred_file is not None:

            if chunk["filename"] != preferred_file:

                continue

        title_words = set(
            tokenize(chunk["document"])
        )

        section_words = set(
            tokenize(chunk["section"])
        )

        content_words = set(
            tokenize(chunk["content"])
        )

        all_words = (
            title_words
            | section_words
            | content_words
        )

        matched_words = query_words & all_words

        # Unique keyword matches for coverage.

        score = len(matched_words)

        if score == 0:

            continue

        # Give more importance to headings.

        title_score = len(
            query_words & title_words
        )

        section_score = len(
            query_words & section_words
        )

        ranking_score = (
            score
            + 2 * title_score
            + 3 * section_score
        )

        results.append({
            **chunk,
            "score": score,
            "ranking_score": ranking_score,
            "matched_words": sorted(matched_words)
        })

    results.sort(
        key=lambda item: (
            item["ranking_score"],
            item["score"]
        ),
        reverse=True
    )

    return results[:top_k]


if __name__ == "__main__":

    from rag.document_loader import load_documents

    from rag.chunker import create_chunks

    documents = load_documents()

    chunks = create_chunks(documents)

    while True:

        query = input("\nSearch query: ").strip()

        if query.lower() == "exit":

            break

        print("\nIdentified topic:")

        print(identify_topic(query))

        results = retrieve(
            query,
            chunks,
            top_k=3
        )

        for result in results:

            print("\nDocument:", result["document"])

            print("Section:", result["section"])

            print("Score:", result["score"])

            print(
                "Ranking score:",
                result["ranking_score"]
            )

            print(
                "Matched words:",
                result["matched_words"]
            )

            print("Content:", result["content"])