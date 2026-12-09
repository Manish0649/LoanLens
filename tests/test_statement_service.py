
from decimal import Decimal
from pathlib import Path

import pytest

from backend.services.statement_service import analyze_bank_statement


SAMPLE_FILE = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "sample"
    / "bank_statement.csv"
)


def test_analyze_sample_bank_statement():
    result = analyze_bank_statement(
        SAMPLE_FILE,
        "APP001",
    )

    assert result.applicant_id == "APP001"
    assert result.months_analysed == 3
    assert result.total_transactions == 12

    assert result.average_monthly_inflow == Decimal("80000.00")
    assert result.salary_credit_count == 3
    assert result.salary_regular is True

    assert result.bounced_payment_count == 1

    assert result.average_monthly_balance == Decimal("177125.00")


def test_monthly_summaries_are_generated():
    result = analyze_bank_statement(SAMPLE_FILE, "APP001")

    assert len(result.monthly_summaries) == 3

    assert result.monthly_summaries[0].month == "2026-07"
    assert result.monthly_summaries[0].total_inflow == Decimal("80000.00")


def test_missing_file_raises_error():
    with pytest.raises(FileNotFoundError):
        analyze_bank_statement(
            "data/sample/missing.csv",
            "APP001",
        )


def test_invalid_applicant_id_is_rejected():
    with pytest.raises(ValueError):
        analyze_bank_statement(SAMPLE_FILE, "A")


def test_invalid_csv_structure_is_rejected(tmp_path):
    file_path = tmp_path / "invalid.csv"
    file_path.write_text(
        "transaction_id,date,amount\n"
        "TXN001,2026-07-02,80000\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Missing required columns"):
        analyze_bank_statement(file_path, "APP001")


def test_empty_csv_is_rejected(tmp_path):
    file_path = tmp_path / "empty.csv"
    file_path.write_text(
        "transaction_id,date,description,transaction_type,"
        "amount,balance,status\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="no transactions"):
        analyze_bank_statement(file_path, "APP001")

