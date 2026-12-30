from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

KNOWLEDGE_DIR = BASE_DIR / "knowledge_base"


def load_documents() -> list[dict]:

    documents = []

    for file_path in sorted(KNOWLEDGE_DIR.glob("*.md")):

        content = file_path.read_text(encoding="utf-8")

        document = {
            "filename": file_path.name,
            "content": content
        }

        documents.append(document)

    return documents


if __name__ == "__main__":

    documents = load_documents()

    print("Total documents loaded:", len(documents))

    for doc in documents:
        print("\nFilename:", doc["filename"])
        print("Characters:", len(doc["content"]))