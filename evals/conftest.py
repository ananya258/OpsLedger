import pytest

import tools.order_lookup as order_lookup
import tools.refund_executor as refund_executor
import tools.cancellation as cancellation

from initialize_demo import initialize_demo

from rag.document_loader import load_documents
from rag.chunker import create_chunks


@pytest.fixture
def test_db(tmp_path, monkeypatch):

    temporary_db = tmp_path / "test_opsledger.db"

    # Initialize a completely fresh database

    initialize_demo(temporary_db)

    # Redirect backend tools to the temporary database

    monkeypatch.setattr(
        order_lookup,
        "DB_PATH",
        temporary_db
    )

    monkeypatch.setattr(
        refund_executor,
        "DB_PATH",
        temporary_db
    )

    monkeypatch.setattr(
        cancellation,
        "DB_PATH",
        temporary_db
    )

    return temporary_db


@pytest.fixture
def policy_chunks():

    documents = load_documents()

    return create_chunks(documents)