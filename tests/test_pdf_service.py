
import pymupdf
import pytest

from backend.services.pdf_service import extract_pdf_pages


def create_test_pdf(file_path, page_texts):
    document = pymupdf.open()

    for text in page_texts:
        page = document.new_page()
        page.insert_text((72, 72), text)

    document.save(file_path)
    document.close()


def test_extracts_text_with_page_numbers(tmp_path):
    pdf_path = tmp_path / "sample.pdf"

    create_test_pdf(
        pdf_path,
        [
            "Minimum applicant age is 21.",
            "Maximum OTI is 50 percent.",
        ],
    )

    result = extract_pdf_pages(pdf_path)

    assert len(result) == 2
    assert result[0]["page_number"] == 1
    assert "Minimum applicant age" in result[0]["text"]
    assert result[1]["page_number"] == 2
    assert "Maximum OTI" in result[1]["text"]


def test_missing_pdf_raises_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_pdf_pages(tmp_path / "missing.pdf")


def test_non_pdf_file_is_rejected(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Not a PDF")

    with pytest.raises(ValueError, match="Only PDF"):
        extract_pdf_pages(file_path)


def test_empty_page_raises_error(tmp_path):
    pdf_path = tmp_path / "empty_page.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(pdf_path)
    document.close()

    with pytest.raises(ValueError, match="page 1"):
        extract_pdf_pages(pdf_path)
