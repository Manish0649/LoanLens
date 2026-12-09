
import pytest
from pydantic import ValidationError

from backend.schemas.statement import (
    StatementMetrics,
    MonthlyStatementSummary,
)


def get_valid_statement():
    return {
        "applicant_id": "LN-1001",
        "months_analysed": 6,
        "total_transactions": 145,
        "average_monthly_inflow": "72000",
        "average_monthly_balance": "35000",
        "salary_credit_count": 6,
        "bounced_payment_count": 1,
        "salary_regular": True,
        "monthly_summaries": [
            {
                "month": "2026-01",
                "total_inflow": "70000",
                "average_balance": "32000",
                "salary_credited": True,
            }
        ],
        "observations": [
            "Salary credited regularly",
            "One bounced payment detected",
        ],
    }


def test_valid_statement_metrics():
    result = StatementMetrics(**get_valid_statement())
    assert result.months_analysed == 6


def test_invalid_month_count():
    data = get_valid_statement()
    data["months_analysed"] = 7

    with pytest.raises(ValidationError):
        StatementMetrics(**data)


def test_negative_inflow():
    data = get_valid_statement()
    data["average_monthly_inflow"] = "-5000"

    with pytest.raises(ValidationError):
        StatementMetrics(**data)


def test_negative_bounced_payment_count():
    data = get_valid_statement()
    data["bounced_payment_count"] = -1

    with pytest.raises(ValidationError):
        StatementMetrics(**data)


def test_invalid_monthly_summary():
    with pytest.raises(ValidationError):
        MonthlyStatementSummary(
            month="2026-01",
            total_inflow="-1000",
            average_balance="25000",
            salary_credited=True,
        )


def test_unexpected_field():
    data = get_valid_statement()
    data["account_number"] = "1234567890"

    with pytest.raises(ValidationError):
        StatementMetrics(**data)
