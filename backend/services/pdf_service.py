
from pathlib import Path

import pymupdf


def extract_pdf_pages(file_path: str | Path) -> list[dict]:
    """
    Extract text from a PDF while preserving page numbers.

    Returns one dictionary per page.
    """

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"PDF file not found: {file_path}"
        )

    if file_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    pages = []

    with pymupdf.open(file_path) as document:

        if document.page_count == 0:
            raise ValueError("PDF contains no pages.")

        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()

            if not text:
                raise ValueError(
                    f"No extractable text found on page {page_number}. "
                    "The page may require OCR."
                )

            pages.append({
                "page_number": page_number,
                "text": text,
            })

    return pages
