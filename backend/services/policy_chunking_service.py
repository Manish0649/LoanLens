
import hashlib
import re

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_policy_pages(
    pages: list[dict],
    document_name: str,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[Document]:
    """
    Split extracted policy pages into smaller LangChain Documents.

    Each chunk retains its source document, page number,
    and a stable chunk ID.
    """

    if not pages:
        raise ValueError("No PDF pages provided.")

    if not document_name or not document_name.strip():
        raise ValueError("Document name cannot be empty.")

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "Chunk overlap must be non-negative and smaller "
            "than chunk size."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )

    documents = []

    for page in pages:
        page_number = page.get("page_number")
        text = page.get("text", "").strip()

        if not isinstance(page_number, int) or page_number < 1:
            raise ValueError("Every page must have a valid page number.")

        if not text:
            raise ValueError(
                f"Page {page_number} contains no text."
            )

        heading_match = re.search(r"(?m)^\s*(\d+\.\s+[^\n]+)", text)
        section = heading_match.group(1).strip() if heading_match else None

        page_document = Document(
            page_content=text,
            metadata={
                "document_name": document_name,
                "page_number": page_number,
                "section": section,
            },
        )

        chunks = splitter.split_documents([page_document])

        for chunk in chunks:
            content_hash = hashlib.sha256(
                (
                    f"{document_name}|"
                    f"{page_number}|"
                    f"{chunk.page_content}"
                ).encode("utf-8")
            ).hexdigest()

            chunk.metadata["chunk_id"] = content_hash

            documents.append(chunk)

    return documents
