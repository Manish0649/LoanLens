"""Ingest the configured lending-policy PDF into Milvus Lite."""
from pathlib import Path

from backend.config import get_settings
from backend.services.pdf_service import extract_pdf_pages
from backend.services.policy_chunking_service import chunk_policy_pages
from backend.services.vector_store_service import (
    create_policy_vector_store,
    get_policy_vector_store,
)


def main() -> None:
    settings = get_settings()
    pdf_path = Path(settings.policy_pdf_path)
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Configured policy PDF not found: {pdf_path}")

    pages = extract_pdf_pages(pdf_path)
    chunks = chunk_policy_pages(
        pages=pages,
        document_name=pdf_path.name,
        chunk_size=settings.policy_chunk_size,
        chunk_overlap=settings.policy_chunk_overlap,
    )

    if Path(settings.milvus_uri).exists():
        try:
            vector_store = get_policy_vector_store()
        except Exception:
            vector_store = create_policy_vector_store(chunks)
        else:
            # Stable chunk IDs make this an upsert, avoiding duplicate IDs on reruns.
            vector_store.upsert(
                ids=[doc.metadata["chunk_id"] for doc in chunks],
                documents=chunks,
            )
    else:
        vector_store = create_policy_vector_store(chunks)

    print(f"Policy pages processed: {len(pages)}")
    print(f"Policy chunks indexed: {len(chunks)}")
    print(f"Milvus collection: {settings.milvus_collection}")
    print(f"Vector database path: {settings.milvus_uri}")


if __name__ == "__main__":
    main()
