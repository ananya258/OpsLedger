import re

from rag.document_loader import load_documents


def create_chunks(documents: list[dict]) -> list[dict]:

    chunks = []

    for doc in documents:

        content = doc["content"]

        title = content.splitlines()[0].lstrip("#").strip()

        sections = re.split(r"(?m)^## ", content)

        for section in sections[1:]:

            lines = section.strip().split("\n")

            heading = lines[0].strip()

            body = "\n".join(lines[1:]).strip()

            if "Source Reference" in heading:
                continue

            if not body:
                continue

            chunk = {
                "chunk_id": len(chunks) + 1,
                "filename": doc["filename"],
                "document": title,
                "section": heading,
                "content": body
            }

            chunks.append(chunk)

    return chunks


if __name__ == "__main__":

    documents = load_documents()

    chunks = create_chunks(documents)

    print("Total documents:", len(documents))
    print("Total chunks:", len(chunks))

    print("\nFirst chunk:")

    for key, value in chunks[0].items():
        print(f"{key}: {value}")